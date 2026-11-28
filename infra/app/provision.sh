#!/usr/bin/env bash
# Create the AWS resources of the app host once (App 12). A CDK stack replaces this script (App 13).
# Usage: AWS_PROFILE=<profile> SUVA_HOST=<hostname> SUVA_ZONE=<zone> infra/app/provision.sh
set -euo pipefail

export AWS_REGION="${AWS_REGION:-eu-central-1}"
host="${SUVA_HOST:?Set SUVA_HOST to the hostname of the app}"
zone_name="${SUVA_ZONE:?Set SUVA_ZONE to the Route 53 zone of the hostname, for example example.com}"
name=suva-app
tags="ResourceType=%s,Tags=[{Key=Name,Value=$name},{Key=Project,Value=suva-app}]"
account=$(aws sts get-caller-identity --query Account --output text)

vpc=$(aws ec2 create-vpc --cidr-block 10.43.0.0/24 --tag-specifications "$(printf "$tags" vpc)" --query Vpc.VpcId --output text)
aws ec2 modify-vpc-attribute --vpc-id "$vpc" --enable-dns-hostnames
gateway=$(aws ec2 create-internet-gateway --tag-specifications "$(printf "$tags" internet-gateway)" --query InternetGateway.InternetGatewayId --output text)
aws ec2 attach-internet-gateway --vpc-id "$vpc" --internet-gateway-id "$gateway"
subnet=$(aws ec2 create-subnet --vpc-id "$vpc" --cidr-block 10.43.0.0/24 --availability-zone "${AWS_REGION}a" \
  --tag-specifications "$(printf "$tags" subnet)" --query Subnet.SubnetId --output text)
routes=$(aws ec2 create-route-table --vpc-id "$vpc" --tag-specifications "$(printf "$tags" route-table)" --query RouteTable.RouteTableId --output text)
aws ec2 create-route --route-table-id "$routes" --destination-cidr-block 0.0.0.0/0 --gateway-id "$gateway" >/dev/null
aws ec2 associate-route-table --route-table-id "$routes" --subnet-id "$subnet" >/dev/null

group=$(aws ec2 create-security-group --group-name "$name" --description "Suva app: HTTP and HTTPS" --vpc-id "$vpc" \
  --tag-specifications "$(printf "$tags" security-group)" --query GroupId --output text)
for port in 80 443; do
  aws ec2 authorize-security-group-ingress --group-id "$group" --protocol tcp --port "$port" --cidr 0.0.0.0/0 >/dev/null
done

bucket="$name-$account"
aws s3api create-bucket --bucket "$bucket" --create-bucket-configuration "LocationConstraint=$AWS_REGION" >/dev/null
aws s3api put-public-access-block --bucket "$bucket" --public-access-block-configuration \
  BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
for repository in suva-api suva-web; do
  aws ecr create-repository --repository-name "$repository" --tags Key=Project,Value=suva-app >/dev/null
done

aws iam create-role --role-name "$name" --tags Key=Project,Value=suva-app --assume-role-policy-document \
  '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"ec2.amazonaws.com"},"Action":"sts:AssumeRole"}]}' >/dev/null
aws iam attach-role-policy --role-name "$name" --policy-arn arn:aws:iam::aws:policy/AmazonSSMManagedInstanceCore
aws iam attach-role-policy --role-name "$name" --policy-arn arn:aws:iam::aws:policy/AmazonEC2ContainerRegistryReadOnly
aws iam put-role-policy --role-name "$name" --policy-name app --policy-document "$(cat <<JSON
{"Version":"2012-10-17","Statement":[
  {"Effect":"Allow","Action":["s3:GetObject","s3:ListBucket"],"Resource":["arn:aws:s3:::$bucket","arn:aws:s3:::$bucket/*"]},
  {"Effect":"Allow","Action":"ssm:GetParametersByPath","Resource":"arn:aws:ssm:$AWS_REGION:$account:parameter/suva-app"}
]}
JSON
)"
aws iam create-instance-profile --instance-profile-name "$name" >/dev/null
aws iam add-role-to-instance-profile --instance-profile-name "$name" --role-name "$name"
sleep 10  # the new instance profile needs a moment before EC2 accepts it

image=$(aws ssm get-parameter --name /aws/service/ami-amazon-linux-latest/al2023-ami-kernel-default-arm64 --query Parameter.Value --output text)
instance=$(aws ec2 run-instances --image-id "$image" --instance-type t4g.medium --subnet-id "$subnet" \
  --security-group-ids "$group" --associate-public-ip-address --iam-instance-profile "Name=$name" \
  --metadata-options HttpTokens=required \
  --block-device-mappings 'DeviceName=/dev/xvda,Ebs={VolumeSize=40,VolumeType=gp3,Encrypted=true}' \
  --user-data file://"$(dirname "$0")/host-init.sh" \
  --tag-specifications "$(printf "$tags" instance)" "$(printf "$tags" volume)" \
  --query 'Instances[0].InstanceId' --output text)
aws ec2 wait instance-running --instance-ids "$instance"
address=$(aws ec2 allocate-address --domain vpc --tag-specifications "$(printf "$tags" elastic-ip)" --query AllocationId --output text)
aws ec2 associate-address --instance-id "$instance" --allocation-id "$address" >/dev/null
ip=$(aws ec2 describe-addresses --allocation-ids "$address" --query 'Addresses[0].PublicIp' --output text)

# Caddy gets the TLS certificate from Let's Encrypt: the CAA record allows it for this hostname only.
zone=$(aws route53 list-hosted-zones-by-name --dns-name "$zone_name" \
  --query "HostedZones[?Name=='$zone_name.' && Config.PrivateZone==\`false\`].Id | [0]" --output text)
[ "$zone" != None ] || { echo "No public zone $zone_name" >&2; exit 1; }
aws route53 change-resource-record-sets --hosted-zone-id "$zone" --change-batch "$(cat <<JSON
{"Changes":[
  {"Action":"UPSERT","ResourceRecordSet":{"Name":"$host","Type":"A","TTL":300,"ResourceRecords":[{"Value":"$ip"}]}},
  {"Action":"UPSERT","ResourceRecordSet":{"Name":"$host","Type":"CAA","TTL":300,"ResourceRecords":[{"Value":"0 issue \\"letsencrypt.org\\""}]}}
]}
JSON
)" >/dev/null
echo "instance $instance, address $ip, hostname $host"
