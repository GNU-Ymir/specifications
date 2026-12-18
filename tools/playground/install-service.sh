#!/bin/sh
#
# Installs the compile service of the Try buttons on the machine that runs it, as the systemd unit ymir-play of
# the user: fetches the brokkr release TAG and the wasi-sdk next to this script, (re)starts the service on
# BIND:PORT behind the reverse proxy at PROXY, for the pages of the ORIGINs, and checks that it compiles a program.
#
#   usage: install-service.sh TAG WASI_SDK_VERSION BIND PORT PROXY ORIGIN...
set -eu

USAGE="usage: install-service.sh TAG WASI_SDK_VERSION BIND PORT PROXY ORIGIN..."
TAG=${1:?$USAGE}
SDK_VERSION=${2:?$USAGE}
BIND=${3:?$USAGE}
PORT=${4:?$USAGE}
PROXY=${5:?$USAGE}
shift 5
HERE=$(cd "$(dirname "$0")" && pwd)

BROKKR=$("$HERE/fetch-brokkr.sh" "$HERE/toolchain" "$SDK_VERSION" "$TAG")
ORIGINS=""
for o in "$@"; do ORIGINS="$ORIGINS --origin $o"; done

UNIT="$HOME/.config/systemd/user/ymir-play.service"
mkdir -p "$(dirname "$UNIT")" "$HERE/cache"
cat > "$UNIT" <<EOF
[Unit]
Description=Compile service of the Try buttons of the Ymir book (brokkr $TAG)

[Service]
ExecStart=/usr/bin/python3 $HERE/server.py --brokkr $BROKKR --wasi-sdk $HERE/toolchain/wasi-sdk-$SDK_VERSION --cache $HERE/cache --bind $BIND --port $PORT --trust-proxy $PROXY$ORIGINS
NoNewPrivileges=yes
CPUQuota=200%
MemoryMax=3G
TasksMax=256
Restart=on-failure

[Install]
WantedBy=default.target
EOF

systemctl --user daemon-reload
systemctl --user enable ymir-play.service 2>/dev/null
systemctl --user restart ymir-play.service

fail() {
    echo "install-service: $1" >&2
    journalctl --user -u ymir-play.service -n 20 --no-pager >&2 || true
    exit 1
}
i=0
until curl -fs -o /dev/null "http://$BIND:$PORT/health"; do
    i=$((i + 1))
    test $i -lt 40 || fail "the service does not answer on $BIND:$PORT"
    sleep 0.25
done
printf 'use std::io;\n\nfn main () {\n    println ("install-service");\n}\n' \
    | curl -fs -o /dev/null -H "Content-Type: text/plain" --data-binary @- "http://$BIND:$PORT/compile" \
    || fail "the service does not compile a program"

if [ "$(loginctl show-user "$(id -un)" -p Linger --value 2>/dev/null)" != yes ]; then
    echo "install-service: WARNING: without lingering the service stops at logout and is not started at boot;" \
         "run once: sudo loginctl enable-linger $(id -un)" >&2
fi
echo "install-service: brokkr $TAG compiles on $BIND:$PORT"
