// The AWS resources of the app host (infra/app/README.md): one Graviton instance in its own VPC, reachable only on
// HTTP and HTTPS, managed through SSM, with an Elastic IP and the DNS records of its hostname.
// The image registry (ECR suva-api, suva-web) and the data bucket (suva-app-<account>) are shared and referenced
// by name, so a new host can replace an old one without moving images or data.
//
// Context: host (hostname), zone (Route 53 zone), name (the Name tag that `make deploy` looks for; default suva-app).
//   npx cdk deploy -c host=app.example.com -c zone=example.com

import { readFileSync } from "node:fs";
import { App, CfnOutput, Stack, Tags, type StackProps } from "aws-cdk-lib";
import * as ec2 from "aws-cdk-lib/aws-ec2";
import * as iam from "aws-cdk-lib/aws-iam";
import * as route53 from "aws-cdk-lib/aws-route53";
import type { Construct } from "constructs";

interface HostProps extends StackProps {
  host: string;
  zone: string;
  name: string;
}

class AppHostStack extends Stack {
  constructor(scope: Construct, id: string, props: HostProps) {
    super(scope, id, props);
    const { host, zone, name } = props;

    const vpc = new ec2.Vpc(this, "Vpc", {
      ipAddresses: ec2.IpAddresses.cidr("10.44.0.0/24"),
      maxAzs: 1,
      natGateways: 0,
      subnetConfiguration: [{ name: "public", subnetType: ec2.SubnetType.PUBLIC, cidrMask: 24 }],
    });

    const group = new ec2.SecurityGroup(this, "Web", { vpc, description: "App host: HTTP and HTTPS", allowAllOutbound: true });
    group.addIngressRule(ec2.Peer.anyIpv4(), ec2.Port.tcp(80), "HTTP (redirects to HTTPS)");
    group.addIngressRule(ec2.Peer.anyIpv4(), ec2.Port.tcp(443), "HTTPS");

    const role = new iam.Role(this, "Role", {
      assumedBy: new iam.ServicePrincipal("ec2.amazonaws.com"),
      managedPolicies: [
        iam.ManagedPolicy.fromAwsManagedPolicyName("AmazonSSMManagedInstanceCore"),
        iam.ManagedPolicy.fromAwsManagedPolicyName("AmazonEC2ContainerRegistryReadOnly"),
      ],
    });
    const bucket = `arn:aws:s3:::suva-app-${this.account}`;
    role.addToPolicy(new iam.PolicyStatement({ actions: ["s3:GetObject", "s3:ListBucket"], resources: [bucket, `${bucket}/*`] }));
    role.addToPolicy(
      new iam.PolicyStatement({
        actions: ["ssm:GetParametersByPath"],
        resources: [`arn:aws:ssm:${this.region}:${this.account}:parameter/suva-app`],
      }),
    );

    const instance = new ec2.Instance(this, "Host", {
      vpc,
      vpcSubnets: { subnetType: ec2.SubnetType.PUBLIC },
      securityGroup: group,
      role,
      instanceType: new ec2.InstanceType("t4g.medium"),
      machineImage: ec2.MachineImage.latestAmazonLinux2023({ cpuType: ec2.AmazonLinuxCpuType.ARM_64 }),
      requireImdsv2: true,
      blockDevices: [
        { deviceName: "/dev/xvda", volume: ec2.BlockDeviceVolume.ebs(40, { volumeType: ec2.EbsDeviceVolumeType.GP3, encrypted: true }) },
      ],
      userData: ec2.UserData.custom(readFileSync(new URL("../../host-init.sh", import.meta.url), "utf-8")),
    });
    Tags.of(instance).add("Name", name);

    const address = new ec2.CfnEIP(this, "Address", { domain: "vpc", tags: [{ key: "Name", value: name }] });
    new ec2.CfnEIPAssociation(this, "AddressAssociation", { allocationId: address.attrAllocationId, instanceId: instance.instanceId });

    // Caddy gets the TLS certificate from Let's Encrypt: the CAA record allows it for this hostname only.
    const hostedZone = route53.HostedZone.fromLookup(this, "Zone", { domainName: zone });
    new route53.ARecord(this, "A", { zone: hostedZone, recordName: host, target: route53.RecordTarget.fromIpAddresses(address.ref) });
    new route53.CaaRecord(this, "Caa", {
      zone: hostedZone,
      recordName: host,
      values: [{ flag: 0, tag: route53.CaaTag.ISSUE, value: "letsencrypt.org" }],
    });

    new CfnOutput(this, "InstanceId", { value: instance.instanceId });
    new CfnOutput(this, "PublicIp", { value: address.ref });
  }
}

const app = new App();
const context = (key: string, fallback?: string): string => {
  const value = app.node.tryGetContext(key) ?? fallback;
  if (typeof value !== "string" || !value) throw new Error(`Set the context value "${key}" (-c ${key}=…)`);
  return value;
};
const name = context("name", "suva-app");
const stack = new AppHostStack(app, name === "suva-app" ? "SuvaAppHost" : `SuvaAppHost-${name}`, {
  env: { account: process.env.CDK_DEFAULT_ACCOUNT, region: process.env.CDK_DEFAULT_REGION ?? "eu-central-1" },
  host: context("host"),
  zone: context("zone"),
  name,
});
Tags.of(stack).add("Project", "suva-app");
