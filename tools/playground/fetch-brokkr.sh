#!/bin/sh
#
# Downloads the brokkr release TAG (the latest by default), its midgard of wasm32-wasip1 and the wasi-sdk into
# DIR, checks that the release compiles for wasm32-wasip1, and prints the brokkr to give the exporter: a driver
# running it on the midgard of the release. They stay in DIR, downloaded again only for another release or
# another wasi-sdk.
#
#   usage: tools/playground/fetch-brokkr.sh DIR [WASI_SDK_VERSION] [TAG]
set -eu

DIR=${1:?usage: tools/playground/fetch-brokkr.sh DIR [WASI_SDK_VERSION] [TAG]}
SDK_VERSION=${2:-35}
TAG=${3:-}
REPO=${BROKKR_REPO:-https://github.com/GNU-Ymir/bootstrap}
mkdir -p "$DIR"
DIR=$(cd "$DIR" && pwd)

if [ -z "$TAG" ]; then
    TAG=$(curl -fsSLI -o /dev/null -w '%{url_effective}' "$REPO/releases/latest")
    TAG=${TAG##*/}
    test -n "$TAG" || { echo "fetch-brokkr: no latest release of $REPO" >&2; exit 1; }
fi

WORK=$(mktemp -d "$DIR/.fetch.XXXXXX")
trap 'rm -rf -- "${WORK:?}"' EXIT

BROKKR="$DIR/brokkr-$TAG"
if [ ! -x "$BROKKR/brokkr" ]; then
    curl -fsSL -o "$WORK/brokkr.deb" "$REPO/releases/download/$TAG/brokkr_${TAG}_amd64.deb"
    dpkg-deb -x "$WORK/brokkr.deb" "$WORK/brokkr"
    chmod 755 "$WORK/brokkr"
    cat > "$WORK/brokkr/brokkr" <<'EOF'
#!/bin/sh
here=$(dirname "$(readlink -f "$0")")
exec "$here/usr/bin/brokkr" -iprefix "$here/usr" "$@"
EOF
    chmod +x "$WORK/brokkr/brokkr"
    mv -T "$WORK/brokkr" "$BROKKR"
fi

if [ ! -d "$BROKKR/usr/lib/wasm32-wasip1" ]; then
    curl -fsSL -o "$WORK/midgard.zip" "$REPO/releases/download/$TAG/midgard-wasm32-wasip1_$TAG.zip" || {
        echo "fetch-brokkr: brokkr $TAG has no midgard-wasm32-wasip1_$TAG.zip" >&2; exit 1; }
    python3 -m zipfile -e "$WORK/midgard.zip" "$WORK/midgard"
    mkdir -p "$BROKKR/usr/lib"
    mv -T "$WORK/midgard/lib/wasm32-wasip1" "$BROKKR/usr/lib/wasm32-wasip1"
fi

SDK="$DIR/wasi-sdk-$SDK_VERSION"
if [ ! -x "$SDK/bin/clang" ]; then
    mkdir "$WORK/sdk"
    curl -fsSL "https://github.com/WebAssembly/wasi-sdk/releases/download/wasi-sdk-$SDK_VERSION/wasi-sdk-$SDK_VERSION.0-x86_64-linux.tar.gz" \
        | tar -xz -C "$WORK/sdk" --strip-components=1
    mv -T "$WORK/sdk" "$SDK"
fi

printf 'use std::io;\n\nfn main () {\n    println ("ok");\n}\n' > "$WORK/main.yr"
if ! (cd "$WORK" && WASI_SDK_PATH="$SDK" "$BROKKR/brokkr" --target wasm32-wasip1 main.yr -o main.wasm) > "$WORK/log" 2>&1; then
    echo "fetch-brokkr: brokkr $TAG does not compile for wasm32-wasip1:" >&2
    sed -e 's/\x1b\[[0-9;]*m//g' "$WORK/log" | head -5 >&2
    exit 1
fi
echo "$BROKKR/brokkr"
