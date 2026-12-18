#!/bin/sh
#
# Checks, from the reverse proxy, that the compile service of the playground answers on BIND:PORT and compiles a
# program.
#
#   usage: check-service.sh BIND PORT
set -eu

URL="http://${1:?usage: check-service.sh BIND PORT}:${2:?usage: check-service.sh BIND PORT}"
i=0
until curl -fs -o /dev/null "$URL/health"; do
    i=$((i + 1))
    test $i -lt 20 || { echo "check-service: $URL does not answer" >&2; exit 1; }
    sleep 0.5
done
printf 'use std::io;\n\nfn main () {\n    println ("check-service");\n}\n' \
    | curl -fs -o /dev/null -H "Content-Type: text/plain" --data-binary @- "$URL/compile" \
    || { echo "check-service: $URL does not compile a program" >&2; exit 1; }
