#!/bin/sh
set -eu

TEST_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
ROOT=$(CDPATH= cd -- "$TEST_DIR/../.." && pwd)
PORT=${1:-18080}
ENGINE=${CONTAINER_ENGINE:-$(command -v podman || command -v docker || true)}
IMAGE=hal9k-nginx-routing-test
CONTAINER=hal9k-nginx-routing-test-$$

if [ -z "$ENGINE" ]; then
    echo "Install Podman or Docker to run the standalone Nginx test." >&2
    exit 1
fi

cleanup() {
    "$ENGINE" rm -f "$CONTAINER" >/dev/null 2>&1 || true
    "$ENGINE" image rm -f "$IMAGE" >/dev/null 2>&1 || true
}
trap cleanup EXIT

"$ENGINE" build --tag "$IMAGE" --file "$TEST_DIR/Dockerfile" "$TEST_DIR"
set -- \
    --volume "$ROOT/nginx.conf:/etc/nginx/nginx.conf:ro,Z" \
    --volume "$TEST_DIR/www:/data/site/current:ro,Z"
if [ -f "$ROOT/language.js" ]; then
    set -- "$@" --volume "$ROOT/language.js:/etc/nginx/language.js:ro,Z"
fi

"$ENGINE" run --detach --name "$CONTAINER" \
    --publish "127.0.0.1:$PORT:80" \
    "$@" "$IMAGE"

"$ENGINE" exec "$CONTAINER" nginx -t
python3 "$TEST_DIR/test_redirect.py" "$PORT"
