#!/bin/sh
#
# Deploys the brokkr release TAG to the compile service of the playground, which setup-service.sh set up in the
# directory of this script: fetches the release and the wasi-sdk next to it, points the unit ymir-play at them
# and restarts it.
#
#   usage: install-service.sh TAG WASI_SDK_VERSION
set -eu

USAGE="usage: install-service.sh TAG WASI_SDK_VERSION"
TAG=${1:?$USAGE}
SDK_VERSION=${2:?$USAGE}
HERE=$(cd "$(dirname "$0")" && pwd)

test -f /etc/systemd/system/ymir-play.service \
    || { echo "install-service: the unit ymir-play is not set up: run make play-setup once" >&2; exit 1; }

BROKKR=$("$HERE/fetch-brokkr.sh" "$HERE/toolchain" "$SDK_VERSION" "$TAG")
chmod -R a+rX "$(dirname "$BROKKR")" "$HERE/toolchain/wasi-sdk-$SDK_VERSION"

link() {
    ln -sfn "$1" "$2.new"
    mv -T "$2.new" "$2"
}
link "$(basename "$(dirname "$BROKKR")")" "$HERE/toolchain/brokkr"
link "wasi-sdk-$SDK_VERSION" "$HERE/toolchain/wasi-sdk"

sudo -n /usr/bin/systemctl restart ymir-play.service

fail() {
    echo "install-service: $1" >&2
    journalctl -u ymir-play.service -n 20 --no-pager >&2 || true
    exit 1
}
sleep 2
systemctl is-active --quiet ymir-play.service || fail "the unit ymir-play does not start"
echo "install-service: the unit ymir-play runs brokkr $TAG"
