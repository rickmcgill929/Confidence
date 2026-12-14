#!/bin/bash
# Build the Mac app on this Mac and attach it to a GitHub release — for when GitHub's
# Mac build machines are busy and the workflow can't build it.
#
#   packaging/release_mac.sh v0.18.1            # this Mac's architecture
#   packaging/release_mac.sh v0.18.1 --intel    # Apple silicon Mac: also build the Intel app
#
# Run it from the release's commit (after `git pull`). If the workflow already published
# the release (Windows and Linux), the Mac files are added to it; otherwise the release is
# created with that version's CHANGELOG notes. Needs the GitHub CLI, signed in (`gh auth login`).
# The Intel build uses Rosetta and the python.org Python (universal2) at /usr/local/bin/python3.
set -euo pipefail
cd "$(dirname "$0")/.."

TAG="${1:-}"; shift || true
INTEL=""
for a in "$@"; do
  case "$a" in
    --intel) INTEL=1 ;;
    *) echo "unknown option: $a" >&2; exit 2 ;;
  esac
done
[[ "$TAG" == v* ]] || { echo "usage: packaging/release_mac.sh vX.Y.Z [--intel]" >&2; exit 2; }
VERSION="${TAG#v}"

command -v gh >/dev/null || { echo "Needs the GitHub CLI: brew install gh, then gh auth login" >&2; exit 1; }
gh auth status >/dev/null 2>&1 || { echo "Sign in to GitHub first: gh auth login" >&2; exit 1; }

echo "==> Checking out $TAG"
git fetch --quiet --tags origin
TAG_SHA="$(git rev-parse "$TAG^{commit}" 2>/dev/null)" || { echo "No tag $TAG — push it first (git push --tags)" >&2; exit 1; }
if [ "$(git rev-parse HEAD)" != "$TAG_SHA" ]; then
  echo "This folder is at $(git rev-parse --short HEAD), not $TAG ($(git rev-parse --short "$TAG_SHA"))." >&2
  echo "Run: git pull   (or: git checkout $TAG)" >&2
  exit 1
fi
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  echo "There are uncommitted changes — commit or stash them so the build matches $TAG." >&2
  git status --short --untracked-files=no >&2
  exit 1
fi
SRC_VERSION="$(python3 -c 'import sys; sys.path.insert(0, "src"); import dsan; print(dsan.__version__)')"
[ "$SRC_VERSION" = "$VERSION" ] || { echo "The code says $SRC_VERSION but the tag is $TAG." >&2; exit 1; }

PY="${PYTHON:-/usr/local/bin/python3}"
[ -x "$PY" ] || PY="$(command -v python3)"

echo "==> Building for $(uname -m)"
PYTHON="$PY" packaging/build_macos.sh

if [ -n "$INTEL" ] && [ "$(uname -m)" = "arm64" ]; then
  echo "==> Building for x86_64 (Rosetta)"
  arch -x86_64 /usr/bin/true 2>/dev/null || { echo "Rosetta isn't installed: softwareupdate --install-rosetta" >&2; exit 1; }
  lipo -archs "$(python3 -c 'import os,sys; print(os.path.realpath(sys.argv[1]))' "$PY")" 2>/dev/null | grep -q x86_64 \
    || { echo "$PY has no Intel part — install Python from python.org (universal2)." >&2; exit 1; }
  arch -x86_64 /bin/bash -c "PYTHON='$PY' VENV=.build-venv-x86_64 packaging/build_macos.sh"
fi

FILES=(dist/Confidence-"$VERSION"-macOS-*.dmg dist/Confidence-"$VERSION"-macOS-*.zip)
for f in "${FILES[@]}"; do [ -f "$f" ] || { echo "Missing $f" >&2; exit 1; }; done

REPO="$(python3 -c 'import sys; sys.path.insert(0, "src"); from dsan import updates; print(updates.REPO)')"
echo "==> Uploading to $REPO $TAG"
if gh release view "$TAG" --repo "$REPO" >/dev/null 2>&1; then
  gh release upload "$TAG" "${FILES[@]}" --repo "$REPO" --clobber
else
  NOTES="$(mktemp)"
  PYTHONPATH=src python3 -c "import sys; from dsan import version as v; print(v.changelog_section(sys.argv[1]) or 'See CHANGELOG.md.')" "$VERSION" > "$NOTES"
  gh release create "$TAG" "${FILES[@]}" --repo "$REPO" --title "Confidence $VERSION" --notes-file "$NOTES" --verify-tag
  rm -f "$NOTES"
fi

echo
echo "Done: https://github.com/$REPO/releases/tag/$TAG"
for f in "${FILES[@]}"; do echo "  $(basename "$f")"; done
