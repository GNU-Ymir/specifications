#!/bin/sh
#
# Sets up, once and with sudo, the compile service of the playground as the system unit ymir-play: run by a user
# of its own, it reads DIR and writes its cache, and sees nothing else of the machine. DIR belongs to the user
# running this script, who deploys into it and restarts the unit without a password (install-service.sh).
#
#   usage: setup-service.sh DIR BIND PORT PROXY
set -eu

USAGE="usage: setup-service.sh DIR BIND PORT PROXY"
DIR=${1:?$USAGE}
BIND=${2:?$USAGE}
PORT=${3:?$USAGE}
PROXY=${4:?$USAGE}
case $DIR in
    /home/* | /root/*) echo "setup-service: the unit cannot read a home, give a directory such as /opt/ymir-play" >&2; exit 1 ;;
    /?*) ;;
    *) echo "setup-service: DIR must be an absolute path" >&2; exit 1 ;;
esac
ME=$(id -un)
SYSTEMCTL=/usr/bin/systemctl

UNIT=$(mktemp)
SUDOERS=$(mktemp)
trap 'rm -f -- "$UNIT" "$SUDOERS"' EXIT

cat > "$UNIT" <<EOF
[Unit]
Description=Compile service of the Ymir playground
After=network-online.target wg-quick@wg0.service
Wants=network-online.target
StartLimitIntervalSec=0

[Service]
ExecStart=/usr/bin/python3 $DIR/server.py --brokkr $DIR/toolchain/brokkr/brokkr --wasi-sdk $DIR/toolchain/wasi-sdk --cache /var/cache/ymir-play --bind $BIND --port $PORT --trust-proxy $PROXY
Environment=HOME=/tmp PYTHONDONTWRITEBYTECODE=1
Restart=always
RestartSec=5

DynamicUser=yes
CacheDirectory=ymir-play
UMask=0077
ProtectSystem=strict
ProtectHome=yes
PrivateTmp=yes
PrivateDevices=yes
PrivateIPC=yes
ProtectProc=invisible
InaccessiblePaths=-/run/docker.sock -/run/docker -/run/containerd -/run/user
ProtectKernelTunables=yes
ProtectKernelModules=yes
ProtectKernelLogs=yes
ProtectControlGroups=yes
ProtectClock=yes
ProtectHostname=yes
RestrictNamespaces=yes
RestrictRealtime=yes
LockPersonality=yes
CapabilityBoundingSet=
SystemCallArchitectures=native
SystemCallFilter=@system-service
SystemCallErrorNumber=EPERM
RestrictAddressFamilies=AF_INET AF_UNIX
IPAddressDeny=any
IPAddressAllow=$PROXY

CPUQuota=200%
MemoryMax=3G
TasksMax=256

[Install]
WantedBy=multi-user.target
EOF

echo "$ME ALL=(root) NOPASSWD: $SYSTEMCTL restart ymir-play.service" > "$SUDOERS"

sudo visudo -cqf "$SUDOERS"
sudo install -d -o "$ME" -g "$(id -gn)" -m 755 "$DIR"
sudo install -m 440 -o root -g root "$SUDOERS" /etc/sudoers.d/ymir-play
sudo install -m 644 -o root -g root "$UNIT" /etc/systemd/system/ymir-play.service
sudo "$SYSTEMCTL" daemon-reload
sudo "$SYSTEMCTL" enable ymir-play.service

if [ -f "$HOME/.config/systemd/user/ymir-play.service" ]; then
    systemctl --user disable --now ymir-play.service || true
    rm -f -- "$HOME/.config/systemd/user/ymir-play.service"
    systemctl --user daemon-reload
    echo "setup-service: the user unit ymir-play is removed"
fi

if [ -e "$DIR/toolchain/brokkr" ]; then
    sudo "$SYSTEMCTL" restart ymir-play.service
fi
echo "setup-service: the unit ymir-play runs $DIR/server.py on $BIND:$PORT; deploy a release with install-service.sh"
