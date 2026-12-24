#!/usr/bin/env bash
# Makes the Windows runtime archive for the Try BxOS app from pinned inputs (phase 1: Try Omarchy's r31 build, repackaged).
#   runtime/package.sh [--output DIRECTORY] [--downloads DIRECTORY] [--no-source] [--version VERSION] [--build FILE]
# Downloads every input in runtime/sources.lock.json (kept in --downloads, default build/downloads) and checks its SHA-256, then
# writes to --output (default dist):
#   bxos-try-runtime-windows-x64-VERSION.zip (+ .sha-256)          the folder the app bundles as <resources>/qemu
#   bxos-try-runtime-windows-x64-VERSION.json                      a copy of the runtime.json inside the zip
#   bxos-try-runtime-windows-x64-VERSION-source.zip (+ .sha-256)   Try Omarchy's source zip plus this repository's scripts
# --version is X.Y.Z or X.Y.Z-snapshot (default: runtime/VERSION); --build FILE (scripts/release.sh metadata --json) stamps runtime.json.
# --no-source skips the source archive and its 230 MB download (for quick local runs; a release always has it).
# The same on Linux, macOS and Windows (Git Bash). Needs bash, curl, sha256sum (or shasum) and Python 3.9 or later.
set -euo pipefail
root="$(cd "$(dirname "$0")/.." && pwd)"
cd "$root"
output="dist"
downloads="build/downloads"
source="yes"
version=""
build=""
while (($#)); do
	case "$1" in
		--output) output="$2"; shift 2 ;;
		--downloads) downloads="$2"; shift 2 ;;
		--no-source) source="no"; shift ;;
		--version) version="$2"; shift 2 ;;
		--build) build="$2"; shift 2 ;;
		*) echo "usage: runtime/package.sh [--output DIRECTORY] [--downloads DIRECTORY] [--no-source] [--version VERSION] [--build FILE]" >&2; exit 2 ;;
	esac
done

# Windows has python (python3 there may be the Store's placeholder, which does not run); Linux and macOS have python3
python=""
for candidate in "${PYTHON:-}" python3 python; do
	if [[ -n "$candidate" ]] && "$candidate" -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then python="$candidate"; break; fi
done
[[ -n "$python" ]] || { echo "package.sh: Python 3.9 or later is needed" >&2; exit 1; }

sha256() {
	if command -v sha256sum >/dev/null; then sha256sum "$1" | cut -d' ' -f1; else shasum -a 256 "$1" | cut -d' ' -f1; fi
}

[[ -n "$version" ]] || version="$(tr -d '[:space:]' < runtime/VERSION)"
[[ "$version" =~ ^[0-9]+\.[0-9]+\.[0-9]+(-snapshot)?$ ]] || { echo "package.sh: the version is not MAJOR.MINOR.PATCH[-snapshot]: $version" >&2; exit 1; }

mkdir -p "$downloads"
inputs="$("$python" -I runtime/package.py inputs runtime/sources.lock.json)"
while IFS=$'\t' read -r file url expected; do
	expected="${expected%$'\r'}"
	if [[ "$source" == "no" && "$file" == *-source.zip ]]; then continue; fi
	path="$downloads/$file"
	if [[ -f "$path" && "$(sha256 "$path")" == "$expected" ]]; then echo "have $file"; continue; fi
	echo "download $url"
	curl -fsSL --retry 3 -o "$path.partial" "$url"
	actual="$(sha256 "$path.partial")"
	if [[ "$actual" != "$expected" ]]; then
		rm -f "$path.partial"
		echo "package.sh: $file has SHA-256 $actual, the lock says $expected" >&2
		exit 1
	fi
	mv -f "$path.partial" "$path"
done <<< "$inputs"

flags=(--staging build/runtime --output "$output" --repository .)
if [[ "$source" == "yes" ]]; then flags+=(--source); fi
if [[ -n "$build" ]]; then flags+=(--build "$build"); fi
"$python" -I runtime/package.py assemble --lock runtime/sources.lock.json --downloads "$downloads" --version "$version" "${flags[@]}"
echo "done: $output/bxos-try-runtime-windows-x64-$version.zip"
