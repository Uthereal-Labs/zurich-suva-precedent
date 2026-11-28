#!/usr/bin/env bash
# First boot of the app host (Amazon Linux 2023, arm64): Docker with the Compose plugin.
set -euo pipefail
dnf install -y docker
mkdir -p /usr/libexec/docker/cli-plugins /opt/suva
curl -fsSL -o /usr/libexec/docker/cli-plugins/docker-compose \
  https://github.com/docker/compose/releases/download/v2.39.1/docker-compose-linux-aarch64
chmod +x /usr/libexec/docker/cli-plugins/docker-compose
systemctl enable --now docker
