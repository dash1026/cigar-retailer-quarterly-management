#!/usr/bin/env bash
set -Eeuo pipefail

if [[ "${EUID}" -ne 0 ]]; then
  echo "This script must run as root. Use sudo, or run it from a root shell." >&2
  exit 1
fi

if ! command -v apt-get >/dev/null 2>&1; then
  echo "apt-get is required. This script supports Ubuntu/Debian hosts." >&2
  exit 1
fi

. /etc/os-release
if [[ "${ID}" != "ubuntu" && "${ID_LIKE:-}" != *"debian"* ]]; then
  echo "Unsupported OS: ${PRETTY_NAME:-unknown}. Ubuntu 22.04+ is expected." >&2
  exit 1
fi

export DEBIAN_FRONTEND=noninteractive

apt-get update
apt-get install -y ca-certificates curl gnupg lsb-release

install -m 0755 -d /etc/apt/keyrings
if [[ ! -f /etc/apt/keyrings/docker.gpg ]]; then
  curl -fsSL https://download.docker.com/linux/ubuntu/gpg | gpg --dearmor -o /etc/apt/keyrings/docker.gpg
  chmod a+r /etc/apt/keyrings/docker.gpg
fi

ARCH="$(dpkg --print-architecture)"
CODENAME="${VERSION_CODENAME:-$(lsb_release -cs)}"
cat >/etc/apt/sources.list.d/docker.list <<EOF
deb [arch=${ARCH} signed-by=/etc/apt/keyrings/docker.gpg] https://download.docker.com/linux/ubuntu ${CODENAME} stable
EOF

apt-get update
apt-get install -y \
  docker-ce \
  docker-ce-cli \
  containerd.io \
  docker-buildx-plugin \
  docker-compose-plugin \
  postgresql \
  postgresql-contrib \
  postgresql-client

if command -v systemctl >/dev/null 2>&1; then
  systemctl enable --now docker || true
  systemctl enable --now postgresql || true
fi

if id leon >/dev/null 2>&1; then
  usermod -aG docker leon
fi

docker --version || true
docker compose version || true
psql --version || true
pg_isready || true

cat <<'EOF'

Installation finished.

If this is WSL and systemd is not enabled, start services manually after enabling systemd:
  sudo tee /etc/wsl.conf >/dev/null <<'WSL'
  [boot]
  systemd=true
  WSL
  wsl.exe --shutdown

After adding the user to the docker group, log out and back in before running docker as a non-root user.
EOF
