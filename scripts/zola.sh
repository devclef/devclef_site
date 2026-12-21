#!/usr/bin/env bash
# Runs the Zola version this site is built with (the same one the Dockerfile
# pins). Uses `zola` from PATH when it is that version; otherwise downloads the
# official release once, checks its SHA-256 and keeps it in a cache folder.
# Owner-only: agents call it (`bash scripts/zola.sh build`) but must not edit it.
#
#   bash scripts/zola.sh build
#   bash scripts/zola.sh --config config.next.toml serve
set -euo pipefail

ZOLA_VERSION="0.21.0"
RELEASES="https://github.com/getzola/zola/releases/download"

if command -v zola >/dev/null 2>&1 && [ "$(zola --version 2>/dev/null)" = "zola ${ZOLA_VERSION}" ]; then
  exec zola "$@"
fi

case "$(uname -s)-$(uname -m)" in
  Linux-x86_64)
    asset="zola-v${ZOLA_VERSION}-x86_64-unknown-linux-musl.tar.gz"
    sha="78131fce9acf5d7eac4c5bb968a42eab98a47470bea5d9d959b127002750cb40" ;;
  Linux-aarch64 | Linux-arm64)
    asset="zola-v${ZOLA_VERSION}-aarch64-unknown-linux-gnu.tar.gz"
    sha="da7e9def7b9acf0c9b78fb99ce72624504cfee1066ab7a161f09a4126dd7ffe6" ;;
  *)
    echo "scripts/zola.sh: no pinned Zola ${ZOLA_VERSION} download for $(uname -s)-$(uname -m)." >&2
    echo "Install Zola ${ZOLA_VERSION} and put it on PATH." >&2
    exit 1 ;;
esac

root="$(cd "$(dirname "$0")/.." && pwd)"
cache="${ZOLA_CACHE_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/devclef_site}"
if ! mkdir -p "$cache" 2>/dev/null || [ ! -w "$cache" ]; then
  cache="$root/.cache"
  mkdir -p "$cache"
fi
dir="$cache/zola-${ZOLA_VERSION}"
bin="$dir/zola"

if [ ! -x "$bin" ]; then
  tmp="$(mktemp -d "$cache/zola-download.XXXXXX")"
  trap 'rm -rf "$tmp"' EXIT
  echo "scripts/zola.sh: fetching Zola ${ZOLA_VERSION} (${asset})" >&2
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL --retry 3 -o "$tmp/$asset" "$RELEASES/v${ZOLA_VERSION}/$asset"
  else
    python3 -c 'import sys, urllib.request; urllib.request.urlretrieve(sys.argv[1], sys.argv[2])' \
      "$RELEASES/v${ZOLA_VERSION}/$asset" "$tmp/$asset"
  fi
  if command -v sha256sum >/dev/null 2>&1; then
    got="$(sha256sum "$tmp/$asset" | cut -d' ' -f1)"
  else
    got="$(python3 -c 'import hashlib, sys; print(hashlib.sha256(open(sys.argv[1], "rb").read()).hexdigest())' "$tmp/$asset")"
  fi
  if [ "$got" != "$sha" ]; then
    echo "scripts/zola.sh: checksum mismatch for $asset" >&2
    echo "  expected $sha" >&2
    echo "  got      $got" >&2
    exit 1
  fi
  tar -xzf "$tmp/$asset" -C "$tmp"
  chmod +x "$tmp/zola"
  mkdir -p "$dir"
  mv -f "$tmp/zola" "$bin"
  rm -rf "$tmp"
  trap - EXIT
fi

exec "$bin" "$@"
