#!/bin/sh
# Pin update-ha.sh to a reviewed release: build the release archive from an
# existing tag, upload it as release asset (once, never replaced) and write
# its URL and SHA-256 into update-ha.sh. Tagging itself stays a manual step.
#
#   sh tools/release-pin.sh v6.10.4            build, upload, pin
#   sh tools/release-pin.sh --check v6.10.4    only compare the uploaded asset with the pin
#
# The tag must point at a commit whose CI is green; the release must have
# been created with `gh release create <tag> --target <full sha>` so the
# dashboard update hint can read the commit (releases/latest target_commitish).
set -eu

REPO=Derpsen/Magguu-Dashboard
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
UPDATER="$ROOT_DIR/update-ha.sh"

mode=pin
if [ "${1:-}" = "--check" ]; then
  mode=check
  shift
fi
tag="${1:-}"
case "$tag" in
  v[0-9]*.[0-9]*.[0-9]*) ;;
  *) echo "Aufruf: sh tools/release-pin.sh [--check] vX.Y.Z" >&2; exit 2 ;;
esac
version="${tag#v}"
asset="magguu-dashboard-$version.tar.gz"
url="https://github.com/$REPO/releases/download/$tag/$asset"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT

if [ "$mode" = check ]; then
  gh release download "$tag" -R "$REPO" -p "$asset" -D "$work"
  actual="$(sha256sum "$work/$asset" | cut -d' ' -f1)"
  grep -qx "ARCHIVE_URL=$url" "$UPDATER" || { echo "update-ha.sh pinnt nicht $url" >&2; exit 1; }
  grep -qx "ARCHIVE_SHA256=$actual" "$UPDATER" || { echo "Prüfsumme weicht ab: Asset $actual" >&2; exit 1; }
  grep -qx "RELEASE_TAG=$tag" "$UPDATER" || { echo "update-ha.sh pinnt nicht $tag" >&2; exit 1; }
  gh release download "$tag" -R "$REPO" -p magguu-dashboard-update.sh -D "$work"
  cmp -s "$work/magguu-dashboard-update.sh" "$UPDATER" || { echo "Updater-Asset weicht von update-ha.sh ab" >&2; exit 1; }
  echo "release-pin: OK ($tag, $actual)"
  exit 0
fi

commit="$(git -C "$ROOT_DIR" rev-parse --verify "$tag^{commit}")"
# git archive of a commit writes the commit ID into the pax header; the
# installer stamps it as installed commit.
git -C "$ROOT_DIR" archive --format=tar.gz --prefix="Magguu-Dashboard-$version/" \
  -o "$work/$asset" "$commit"
sha="$(sha256sum "$work/$asset" | cut -d' ' -f1)"

if gh release view "$tag" -R "$REPO" --json assets --jq '.assets[].name' | grep -qx "$asset"; then
  gh release download "$tag" -R "$REPO" -p "$asset" -D "$work/remote"
  sha="$(sha256sum "$work/remote/$asset" | cut -d' ' -f1)"
  echo "Asset existiert bereits, es wird nicht ersetzt; Pin nutzt dessen Prüfsumme."
else
  gh release upload "$tag" -R "$REPO" "$work/$asset"
fi

sed -e "s#^RELEASE_TAG=.*#RELEASE_TAG=$tag#" \
  -e "s#^ARCHIVE_URL=.*#ARCHIVE_URL=$url#" \
  -e "s#^ARCHIVE_SHA256=.*#ARCHIVE_SHA256=$sha#" \
  "$UPDATER" > "$work/update-ha.sh"
cat "$work/update-ha.sh" > "$UPDATER"
# The updater asset is what an already installed (older) updater downloads,
# checks against GitHub's asset digest and then runs. Never replaced.
# gh uses the file name as the asset name (#text is only a label).
updater_asset=magguu-dashboard-update.sh
if gh release view "$tag" -R "$REPO" --json assets --jq '.assets[].name' | grep -qx "$updater_asset"; then
  echo "Updater-Asset existiert bereits, es wird nicht ersetzt."
else
  cp "$UPDATER" "$work/$updater_asset"
  gh release upload "$tag" -R "$REPO" "$work/$updater_asset"
fi
echo "release-pin: $tag ($commit) -> $sha"
