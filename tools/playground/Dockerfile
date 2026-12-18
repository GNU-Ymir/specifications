# The compile service of the playground: the brokkr release TAG, its midgard of wasm32-wasip1 and the wasi-sdk,
# with Python to serve them and socat to front them (compose.yml).
FROM ubuntu:26.04 AS toolchain
ARG TAG
ARG WASI_SDK_VERSION=35
RUN apt-get update && apt-get install -y --no-install-recommends ca-certificates curl python3 \
        libgmp10 libmpfr6 libllvm21 libdwarf1 \
    && rm -rf /var/lib/apt/lists/*
COPY fetch-brokkr.sh /usr/local/bin/
RUN test -n "$TAG" && fetch-brokkr.sh /toolchain "$WASI_SDK_VERSION" "$TAG" \
    && mv "/toolchain/brokkr-$TAG" /toolchain/brokkr && mv "/toolchain/wasi-sdk-$WASI_SDK_VERSION" /toolchain/wasi-sdk

FROM ubuntu:26.04
RUN apt-get update && apt-get install -y --no-install-recommends python3 socat \
        libgmp10 libmpfr6 libllvm21 libdwarf1 \
    && rm -rf /var/lib/apt/lists/*
COPY --from=toolchain /toolchain /opt/ymir-play/toolchain
COPY server.py compiler.py /opt/ymir-play/
RUN install -d -o nobody -g nogroup -m 700 /cache /run/ymir-play
ENV HOME=/tmp PYTHONDONTWRITEBYTECODE=1
USER nobody
