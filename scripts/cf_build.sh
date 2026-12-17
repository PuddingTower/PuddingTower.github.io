#!/usr/bin/env bash
set -euo pipefail

REQUIRED_HUGO_VERSION="${HUGO_VERSION:-0.172.3}"
HUGO_BIN="hugo"

need_install=0
if ! command -v hugo >/dev/null 2>&1; then
  need_install=1
else
  current_ver="$(hugo version | grep -Eo '[0-9]+\.[0-9]+\.[0-9]+' | head -n 1 || echo '0.0.0')"
  if ! printf '%s\n%s\n' "0.158.0" "$current_ver" | sort -V -C; then
    need_install=1
  fi
  if ! hugo version | grep -qi "extended"; then
    need_install=1
  fi
fi

if [ "$need_install" -eq 1 ]; then
  echo "[cf_build] Installing Hugo Extended v${REQUIRED_HUGO_VERSION}..."
  mkdir -p /tmp/hugo-bin
  tarball="hugo_extended_${REQUIRED_HUGO_VERSION}_linux-amd64.tar.gz"
  url="https://github.com/gohugoio/hugo/releases/download/v${REQUIRED_HUGO_VERSION}/${tarball}"
  curl -fsSL "$url" -o "/tmp/${tarball}"
  tar -xzf "/tmp/${tarball}" -C /tmp/hugo-bin hugo
  HUGO_BIN="/tmp/hugo-bin/hugo"
fi

"$HUGO_BIN" version

BASE_URL="https://puddingtower.github.io/"
if [ -n "${CF_PAGES_URL:-}" ]; then
  BASE_URL="${CF_PAGES_URL%/}/"
fi

echo "[cf_build] Building site with baseURL=${BASE_URL}"
"$HUGO_BIN" --gc --minify --baseURL "$BASE_URL"
