#!/bin/sh
#
# Deploys the brokkr release TAG to the compile service of the playground, from the directory of this script:
# builds the image ymir-play:TAG (Dockerfile) and starts its containers (compose.yml) on BIND:PORT, taking
# connections from the reverse proxy at PROXY alone. Their volumes are made anew, as the image lays them out; the
# images of other releases are then removed.
#
#   usage: install-service.sh TAG WASI_SDK_VERSION BIND PORT PROXY
set -eu

USAGE="usage: install-service.sh TAG WASI_SDK_VERSION BIND PORT PROXY"
TAG=${1:?$USAGE}
SDK_VERSION=${2:?$USAGE}
BIND=${3:?$USAGE}
PORT=${4:?$USAGE}
PROXY=${5:?$USAGE}
HERE=$(cd "$(dirname "$0")" && pwd)

docker build -q --build-arg TAG="$TAG" --build-arg WASI_SDK_VERSION="$SDK_VERSION" -t "ymir-play:$TAG" "$HERE" \
    > /dev/null
export TAG BIND PORT PROXY
docker compose -f "$HERE/compose.yml" down --volumes
docker compose -f "$HERE/compose.yml" up -d --remove-orphans --wait --wait-timeout 60

docker image ls ymir-play --format '{{.Tag}}' | grep -vxF "$TAG" | while read -r old; do
    docker image rm "ymir-play:$old" > /dev/null || true
done
echo "install-service: the containers of ymir-play run brokkr $TAG on $BIND:$PORT"
