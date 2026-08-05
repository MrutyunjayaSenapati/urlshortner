#!/usr/bin/env bash
set -euo pipefail

# One-time server bootstrap for Amazon Linux 2023 EC2.
#
# Usage:  sudo bash scripts/server_bootstrap.sh [BASE64_ENV]
#   BASE64_ENV  optional base64-encoded .env contents (the SERVER_ENV_FILE GitHub secret value)
#
# Idempotent: safe to run more than once.

REPO_URL="https://github.com/MrutyunjayaSenapati/urlshortner.git"
APP_DIR="/opt/urlshort"
ENV_B64="${1:-${SERVER_ENV_FILE:-}}"

echo "==> Installing Docker and git"
sudo dnf install -y docker git
sudo systemctl enable --now docker

echo "==> Installing Docker Compose plugin"
if ! docker compose version >/dev/null 2>&1; then
    sudo mkdir -p /usr/local/lib/docker/cli-plugins
    sudo curl -sSL "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-$(uname -m)" \
        -o /usr/local/lib/docker/cli-plugins/docker-compose
    sudo chmod +x /usr/local/lib/docker/cli-plugins/docker-compose
fi

echo "==> Adding ec2-user to docker group"
sudo usermod -aG docker ec2-user

echo "==> Cloning repository"
if [ ! -d "$APP_DIR/.git" ]; then
    sudo mkdir -p "$APP_DIR"
    sudo chown ec2-user:ec2-user "$APP_DIR"
    git clone --branch main "$REPO_URL" "$APP_DIR"
else
    echo "Repo already present, pulling latest"
    sudo -u ec2-user git -C "$APP_DIR" pull --ff-only origin main
fi

echo "==> Writing .env"
if [ -f "$APP_DIR/.env" ]; then
    echo ".env already exists, leaving it untouched"
elif [ -n "$ENV_B64" ]; then
    printf '%s' "$ENV_B64" | base64 -d | sudo tee "$APP_DIR/.env" >/dev/null
    sudo chown ec2-user:ec2-user "$APP_DIR/.env"
    sudo chmod 600 "$APP_DIR/.env"
    echo ".env written from base64 input"
else
    echo "WARNING: no .env present and no base64 provided."
    echo "Create $APP_DIR/.env manually before starting the stack."
fi

echo "==> Starting the stack"
if [ -f "$APP_DIR/.env" ]; then
    cd "$APP_DIR"
    docker compose -f docker/docker-compose.yml up -d --build --pull always
    echo ""
    echo "Done. Verify with:"
    echo "  curl http://localhost/ready"
    echo "  docker compose -f $APP_DIR/docker/docker-compose.yml ps"
else
    echo "Skipping stack start: no .env present."
    echo "After creating $APP_DIR/.env, start with:"
    echo "  cd $APP_DIR && docker compose -f docker/docker-compose.yml up -d --build --pull always"
fi
