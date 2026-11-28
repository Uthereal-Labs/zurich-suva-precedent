#!/usr/bin/env bash
# Deploy the app to its host from a developer machine: no CI, only AWS credentials and Docker.
#   infra/app/deploy.sh app    build the images of the checked-out commit, push them to ECR, start them on the host
#   infra/app/deploy.sh data   copy the pipeline files of data/ to the host and load them into the database
# The host, the bucket and the registry come from the AWS account (provision.sh); the settings of the app
# (model endpoint, database password, basic auth, hostname) from SSM Parameter Store under /suva-app.
set -euo pipefail

export AWS_REGION="${AWS_REGION:-eu-central-1}"
cd "$(git rev-parse --show-toplevel)"
account=$(aws sts get-caller-identity --query Account --output text)
registry="$account.dkr.ecr.$AWS_REGION.amazonaws.com"
bucket="s3://suva-app-$account"
host_tag="${SUVA_HOST_TAG:-suva-app}"  # the Name tag of the host (a replacement host gets another one)
instance=$(aws ec2 describe-instances --filters "Name=tag:Name,Values=$host_tag" Name=instance-state-name,Values=running \
  --query 'Reservations[0].Instances[0].InstanceId' --output text)
[ "$instance" != None ] || { echo "No running host with the Name tag $host_tag" >&2; exit 1; }

# Run a shell script on the host through SSM and print its output.
on_host() {
  local command status
  command=$(jq -n --arg script "$1" '{commands: [$script], executionTimeout: ["1800"]}' |
    aws ssm send-command --instance-ids "$instance" --document-name AWS-RunShellScript --parameters file:///dev/stdin \
      --query Command.CommandId --output text)
  while status=$(aws ssm get-command-invocation --command-id "$command" --instance-id "$instance" \
    --query Status --output text 2>/dev/null) && [[ $status =~ ^(Pending|InProgress|Delayed)$ ]] || [ -z "$status" ]; do
    sleep 5
  done
  aws ssm get-command-invocation --command-id "$command" --instance-id "$instance" \
    --query '[StandardOutputContent, StandardErrorContent]' --output text
  [ "$status" = Success ] || { echo "Host command: $status" >&2; exit 1; }
}

compose="docker compose -f compose.yaml -f compose.prod.yaml"

case "${1:-}" in
  app)
    tag=$(git rev-parse --short HEAD)$(git diff --quiet HEAD || echo -dirty)
    aws ecr get-login-password | docker login --username AWS --password-stdin "$registry"
    docker buildx build --platform linux/arm64 --build-arg "FX_REVISION=$(make -s fx-revision)" -f infra/app/api.Dockerfile -t "$registry/suva-api:$tag" --push .
    docker buildx build --platform linux/arm64 -f infra/app/web.Dockerfile -t "$registry/suva-web:$tag" --push .
    aws s3 cp compose.yaml "$bucket/deploy/compose.yaml"
    aws s3 cp compose.prod.yaml "$bucket/deploy/compose.prod.yaml"
    on_host "set -euo pipefail
export AWS_REGION=$AWS_REGION
mkdir -p /opt/suva/data && cd /opt/suva
aws s3 cp $bucket/deploy/compose.yaml compose.yaml --quiet
aws s3 cp $bucket/deploy/compose.prod.yaml compose.prod.yaml --quiet
# Single quotes keep the values literal for Compose (a bcrypt hash has \$ signs).
aws ssm get-parameters-by-path --path /suva-app --with-decryption --query 'Parameters[].[Name,Value]' --output text |
  awk -F '\t' '{ n = split(\$1, p, \"/\"); printf \"%s=\\047%s\\047\\n\", p[n], \$2 }' > .env.new
printf 'SUVA_REGISTRY=%s\nSUVA_TAG=%s\n' $registry $tag >> .env.new
chmod 600 .env.new && mv .env.new .env
aws ecr get-login-password | docker login --username AWS --password-stdin $registry >/dev/null
$compose pull --quiet api web
$compose up -d --wait --remove-orphans
docker image prune -af --filter until=168h >/dev/null
$compose ps --format '{{.Service}} {{.Image}} {{.Status}}'"
    ;;
  data)
    aws s3 sync data "$bucket/data" --delete --exclude '*' --include 'rulings/rulings.jsonl' \
      --include 'knowledge/extractions.jsonl' --include 'shortlist/*' --include 'triage/*' \
      --include 'graph/*' --include 'bger/lists/*' --include 'summaries/*' --include 'gists/*' --include 'whys/*' --include 'terminology/*'
    on_host "set -euo pipefail
export AWS_REGION=$AWS_REGION
cd /opt/suva
aws s3 sync $bucket/data data --delete --only-show-errors
$compose exec -T api python -m suva.db.load data"
    ;;
  *)
    echo "Usage: $0 app|data" >&2
    exit 2
    ;;
esac
