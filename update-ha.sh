#!/bin/sh
# Home Assistant updater, run by shell_command.magguu_dashboard_update as
# `sh /config/magguu-dashboard-update.sh` (installed copy of this file).
# Security: any HA user can call that service, so this script takes no
# arguments and reads no environment overrides. Config dir and source
# archive are fixed below; tests rewrite these lines on a copy.
# Concurrency: only one run at a time. flock (kernel lock, released when the
# process dies) if available, otherwise an mkdir lock; an mkdir lock older
# than LOCK_STALE_SECONDS (10 min) is treated as stale and taken over.
# A second concurrent run logs one line and exits 0 without changing anything.
# Release pin: the archive below is installed only if its SHA-256 matches.
# tools/release-pin.sh writes RELEASE_TAG, ARCHIVE_URL and ARCHIVE_SHA256.
# The running updater is put back after the install, because a release archive
# carries the updater of the previous pin.
# Newer release: before that, the latest GitHub release (API, not main) is
# read. If its tag is a higher vX.Y.Z, the updater asset of THAT release is
# downloaded, checked against the sha256 digest GitHub publishes for the
# asset, and only then replaces this script and restarts it. A downgrade, a
# missing digest or any other URL is ignored and this pin is installed.
# Version marker: the commit SHA of the downloaded archive (GitHub writes it
# into the tar pax header) is stamped next to VERSION into the installed
# package, so the dashboard can show version + commit. Never read from outside.
set -eu

CONFIG_DIR=/config
RELEASE_TAG=v6.14.10
ARCHIVE_URL=https://github.com/Derpsen/Magguu-Dashboard/releases/download/v6.14.10/magguu-dashboard-6.14.10.tar.gz
ARCHIVE_SHA256=b5d8397c57eb101afabca3f67630059c0291743e626a8a20eeced3e321585e2d
LATEST_URL=https://api.github.com/repos/Derpsen/Magguu-Dashboard/releases/latest
UPDATER_ASSET=magguu-dashboard-update.sh
CURL_PROTO='=https'
LOCK_MODE=auto
LOCK_STALE_SECONDS=600
LOCK_FILE="$CONFIG_DIR/.magguu-dashboard-update.lock"
LOCK_DIR="$CONFIG_DIR/.magguu-dashboard-update.lockdir"
LOCK_HELD=""
WORK_DIR=""
MAGGUU_COMMIT_SHA=""
UPDATER_PATH="$CONFIG_DIR/magguu-dashboard-update.sh"

# shellcheck disable=SC2317,SC2329 # invoked via trap (false positive with exiting functions)
cleanup() {
  if [ -n "$WORK_DIR" ] && [ -d "$WORK_DIR" ]; then
    rm -rf "$WORK_DIR"
  fi
  if [ "$LOCK_HELD" = mkdir ]; then
    rm -rf "$LOCK_DIR"
  fi
}

trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM

skip_running() {
  echo "Magguu-Dashboard-Update läuft bereits – dieser Aufruf wird übersprungen."
  exit 0
}

lock_is_stale() {
  lock_now=$(date +%s)
  if lock_mtime=$(stat -c %Y "$LOCK_DIR" 2>/dev/null); then
    [ $((lock_now - lock_mtime)) -ge "$LOCK_STALE_SECONDS" ]
    return
  fi
  [ -d "$LOCK_DIR" ] || return 0
  [ -n "$(find "$LOCK_DIR" -prune -mmin +$((LOCK_STALE_SECONDS / 60)) 2>/dev/null)" ]
}

acquire_mkdir_lock() {
  if mkdir "$LOCK_DIR" 2>/dev/null; then
    LOCK_HELD="mkdir"
    return 0
  fi
  if ! lock_is_stale; then
    skip_running
  fi
  echo "Veraltete Update-Sperre (älter als 10 min) wird übernommen."
  rm -rf "$LOCK_DIR"
  if mkdir "$LOCK_DIR" 2>/dev/null; then
    LOCK_HELD="mkdir"
    return 0
  fi
  skip_running
}

acquire_flock() {
  exec 9>"$LOCK_FILE"
  if ! flock -n 9; then
    skip_running
  fi
  LOCK_HELD="flock"
}

# Print the three components of a vX.Y.Z tag as "major minor patch".
tag_parts() {
  _tag_body=${_tag_input#v}
  _tag_major=${_tag_body%%.*}
  _tag_rest=${_tag_body#*.}
  _tag_minor=${_tag_rest%%.*}
  _tag_patch=${_tag_body##*.}
  printf '%s %s %s\n' "$_tag_major" "$_tag_minor" "$_tag_patch"
}

# A newer vX.Y.Z release hands off to that release's own updater asset.
# Anything else (same tag, downgrade, no digest, other URL) keeps this pin.
take_newer_updater() {
  case $ARCHIVE_URL in
    https://github.com/Derpsen/Magguu-Dashboard/releases/download/*) ;;
    *) return 0 ;;
  esac
  LATEST_JSON="$WORK_DIR/latest.json"
  if ! curl -fsSL --proto "$CURL_PROTO" --proto-redir "$CURL_PROTO" --retry 0 \
      --connect-timeout 5 --max-time 5 "$LATEST_URL" -o "$LATEST_JSON"; then
    echo "Hinweis: GitHub-Release nicht erreichbar, installiere den gepinnten Stand." >&2
    return 0
  fi
  LATEST_PARSED="$(python3 - "$LATEST_JSON" <<'PY'
import json
import sys

with open(sys.argv[1], encoding="utf-8") as handle:
    data = json.load(handle)
tag = data.get("tag_name") or ""
digest = ""
url = ""
for asset in data.get("assets") or []:
    if asset.get("name") == "magguu-dashboard-update.sh":
        digest = asset.get("digest") or ""
        url = asset.get("browser_download_url") or ""
        break
sys.stdout.write("%s\n%s\n%s\n" % (tag, digest, url))
PY
)" || {
    echo "Hinweis: Release-Antwort nicht lesbar, installiere den gepinnten Stand." >&2
    return 0
  }
  LATEST_TAG="$(printf '%s\n' "$LATEST_PARSED" | sed -n '1p')"
  LATEST_DIGEST="$(printf '%s\n' "$LATEST_PARSED" | sed -n '2p')"
  LATEST_ASSET_URL="$(printf '%s\n' "$LATEST_PARSED" | sed -n '3p')"
  printf '%s\n' "$LATEST_TAG" | grep -qx 'v[0-9][0-9]*\.[0-9][0-9]*\.[0-9][0-9]*' || return 0
  _tag_input=$RELEASE_TAG
  _tag_line="$(tag_parts)"
  _pin_major="${_tag_line%% *}"
  _tag_line="${_tag_line#* }"
  _pin_minor="${_tag_line%% *}"
  _pin_patch="${_tag_line#* }"
  _tag_input=$LATEST_TAG
  _tag_line="$(tag_parts)"
  _new_major="${_tag_line%% *}"
  _tag_line="${_tag_line#* }"
  _new_minor="${_tag_line%% *}"
  _new_patch="${_tag_line#* }"
  LATEST_IS_NEWER=0
  if [ "$_new_major" -gt "$_pin_major" ]; then
    LATEST_IS_NEWER=1
  elif [ "$_new_major" -eq "$_pin_major" ] && [ "$_new_minor" -gt "$_pin_minor" ]; then
    LATEST_IS_NEWER=1
  elif [ "$_new_major" -eq "$_pin_major" ] && [ "$_new_minor" -eq "$_pin_minor" ] \
      && [ "$_new_patch" -gt "$_pin_patch" ]; then
    LATEST_IS_NEWER=1
  fi
  [ "$LATEST_IS_NEWER" -eq 1 ] || return 0
  NEXT_URL="https://github.com/Derpsen/Magguu-Dashboard/releases/download/$LATEST_TAG/$UPDATER_ASSET"
  [ "$LATEST_ASSET_URL" = "$NEXT_URL" ] || return 0
  LATEST_HEX="${LATEST_DIGEST#sha256:}"
  printf '%s\n' "$LATEST_HEX" | grep -qx '[0-9a-f][0-9a-f]*' || return 0
  [ "$(printf '%s' "$LATEST_HEX" | wc -c | tr -d ' ')" -eq 64 ] || return 0
  NEXT_FILE="$WORK_DIR/$UPDATER_ASSET"
  if ! curl -fsSL --proto "$CURL_PROTO" --proto-redir "$CURL_PROTO" --retry 0 \
      --connect-timeout 5 --max-time 5 "$NEXT_URL" -o "$NEXT_FILE"; then
    echo "Hinweis: neuer Updater nicht ladbar, installiere den gepinnten Stand." >&2
    return 0
  fi
  NEXT_SHA="$(sha256sum "$NEXT_FILE" | cut -d' ' -f1)"
  if [ "$NEXT_SHA" != "$LATEST_HEX" ]; then
    echo "Prüfsumme des neuen Updaters stimmt nicht – behalte den Pin." >&2
    return 0
  fi
  grep -qx "RELEASE_TAG=$LATEST_TAG" "$NEXT_FILE" || return 0
  grep -qx "ARCHIVE_URL=https://github.com/Derpsen/Magguu-Dashboard/releases/download/$LATEST_TAG/magguu-dashboard-${LATEST_TAG#v}.tar.gz" "$NEXT_FILE" || return 0
  grep -E -q -x 'ARCHIVE_SHA256=[0-9a-f]{64}' "$NEXT_FILE" || return 0
  cp "$NEXT_FILE" "$UPDATER_PATH"
  chmod 755 "$UPDATER_PATH"
  rm -rf "$WORK_DIR"
  WORK_DIR=""
  if [ "$LOCK_HELD" = flock ]; then
    flock -u 9 || true
    LOCK_HELD=""
  fi
  if [ "$LOCK_HELD" = mkdir ]; then
    rm -rf "$LOCK_DIR"
    LOCK_HELD=""
  fi
  echo "Neuer Updater $LATEST_TAG geprüft, starte ihn."
  exec sh "$UPDATER_PATH"
}

main() {
  mkdir -p "$CONFIG_DIR"
  if [ "$LOCK_MODE" = auto ] && command -v flock >/dev/null 2>&1; then
    acquire_flock
  else
    acquire_mkdir_lock
  fi

  WORK_DIR="$(mktemp -d "$CONFIG_DIR/.magguu-dashboard-update.XXXXXX")"
  take_newer_updater
  ARCHIVE="$WORK_DIR/dashboard.tar.gz"
  # Time budget: Home Assistant kills a shell_command after 60 s. Worst case is
  # 5 s (release lookup) + 5 s (newer updater) + 2 x 15 s + 2 s = 42 s
  # (validate.py sums every curl and enforces <= 45 s).
  curl -fsSL --proto "$CURL_PROTO" --proto-redir "$CURL_PROTO" --retry 1 --retry-delay 2 --retry-max-time 25 \
    --connect-timeout 10 --max-time 15 "$ARCHIVE_URL" -o "$ARCHIVE"
  ARCHIVE_ACTUAL_SHA256="$(sha256sum "$ARCHIVE" | cut -d' ' -f1)"
  if [ "$ARCHIVE_ACTUAL_SHA256" != "$ARCHIVE_SHA256" ]; then
    echo "Prüfsumme des Release-Archivs stimmt nicht – nichts installiert." >&2
    exit 1
  fi
  # Commit SHA from the tar pax header ("comment=<40 hex>"); empty if absent.
  MAGGUU_COMMIT_SHA="$(gzip -dc "$ARCHIVE" 2>/dev/null | head -c 1024 | tr -d '\000' \
    | grep -o 'comment=[0-9a-f]\{40\}' | head -n 1 | cut -c9- || true)"
  tar -xzf "$ARCHIVE" -C "$WORK_DIR"
  SOURCE_DIR="$(find "$WORK_DIR" -mindepth 1 -maxdepth 1 -type d -name 'Magguu-Dashboard-*' | head -n 1)"

  if [ -z "$SOURCE_DIR" ] || [ ! -d "$SOURCE_DIR" ]; then
    echo "Dashboard-Quellverzeichnis wurde nicht gefunden." >&2
    exit 1
  fi

  INSTALLER="$SOURCE_DIR/scripts/install-dashboard.sh"
  if [ ! -f "$INSTALLER" ]; then
    echo "Fehlende Quelldatei: $INSTALLER" >&2
    exit 1
  fi

  # shellcheck source=scripts/install-dashboard.sh
  . "$INSTALLER"
  UPDATER_KEEP=""
  if [ -f "$UPDATER_PATH" ]; then
    UPDATER_KEEP="$WORK_DIR/updater.keep"
    cp -p "$UPDATER_PATH" "$UPDATER_KEEP"
  fi
  magguu_install_dashboard "$SOURCE_DIR" "$CONFIG_DIR"
  if [ -n "$UPDATER_KEEP" ]; then
    cp -p "$UPDATER_KEEP" "$UPDATER_PATH"
    chmod 755 "$UPDATER_PATH"
  fi

  echo "Magguu Dashboard aktualisiert. Backup: $MAGGUU_BACKUP_DIR"
}

# main and exit on one line: the shell parses it before running, so the
# installer overwriting this very file mid-run cannot inject new commands.
main; exit $?
