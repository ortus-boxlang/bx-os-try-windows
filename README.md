# Try BxOS: Windows runtime

Status: **phase 1, repackaged.** The runtime is Try Omarchy for Windows' published r31 build, pinned by SHA-256 and rearranged into the layout the app expects, with the UEFI firmware added. Phase 2 builds it ourselves in MSYS2 from their recipe. The design is in the BxOS docs: [Try BxOS](https://github.com/ortus-boxlang/bx-os/tree/development/docs/try), and this repository's part in [runtimes](https://github.com/ortus-boxlang/bx-os/blob/development/docs/try/runtimes.md).

This repository makes the virtual machine runtime that the [Try BxOS app](https://github.com/ortus-boxlang/bx-os-try) uses on Windows: QEMU for the Windows Hypervisor Platform, the graphics renderer, the UEFI firmware and the libraries they need. The app itself is in [`bx-os-try`](https://github.com/ortus-boxlang/bx-os-try).

## What is in the runtime

| Part | What |
| --- | --- |
| QEMU | 11.0.0 (the WINQ-EMU fork) for Windows x86_64, with the Windows Hypervisor Platform (WHPX) accelerator and Try Omarchy's 34 patches |
| Graphics | The WINQ-EMU virglrenderer 1.3.0: VirGL (OpenGL) and Venus (Vulkan). The app uses CPU rendering on Windows for now |
| Display | QEMU's SDL window (there is no GTK) |
| Firmware | edk2 for x86_64 (`edk2-stable202408`), from the same QEMU tree |
| Libraries | Every DLL QEMU and the renderer load (21: virglrenderer and 20 from 17 MSYS2 packages), so nothing comes from the system except Windows itself |

Versions, patches and the SHA-256 of every file are in `runtime.json` inside the archive. Licenses: `THIRD_PARTY_NOTICES.md`.

The guest it runs is x86_64 Arch Linux with BxOS, built by the [image factory](https://github.com/ortus-boxlang/bx-os/blob/development/docs/try/factory.md) in `bx-os`.

## Requirements

- Windows 10 or 11, 64-bit (x86_64). ARM64 Windows is not supported.
- Virtualization turned on in the firmware. The Try BxOS app turns on the Windows Hypervisor Platform feature if needed (one restart).

## The archive

`bxos-try-runtime-windows-x64-VERSION.zip` is the folder the app bundles as `<resources>/qemu` (paths from `util/Qemu.bx` in the app):

```text
qemu-system-x86_64.exe     the program the app starts (qemu-system-x86_64w.exe is left out: the app starts QEMU without a window)
qemu-img.exe               disk create and resize
*.dll                      SDL2, virglrenderer, GLib, pixman, libslirp, ... (21 DLLs)
share/
├── edk2-x86_64-code.fd    added: UEFI code (pflash, read only)
├── edk2-i386-vars.fd      added: the UEFI variables template the app copies
├── edk2-licenses.txt      added
└── bios*.bin, vgabios-*.bin, efi-virtio.rom, kvmvapic.bin, ...   QEMU's data folder; the app passes -L <qemu>/share
LICENSES/                  qemu/, virglrenderer/, msys2/<package>/, try-omarchy-windows/
provenance/                Try Omarchy's manifest, lock, patches and MSYS2 package list for r31
THIRD_PARTY_NOTICES.md
runtime.json               our manifest: version, upstream release, QEMU, virglrenderer, edk2, MSYS2 packages, every file's SHA-256
```

## Layout

```text
runtime/
├── VERSION              our runtime version (0.1.0)
├── sources.lock.json    every input: URL, size, SHA-256 (the r31 zip, its source zip, the edk2 files)
├── package.sh           downloads and checks the inputs, writes dist/ (the same on Windows Git Bash, Linux, macOS)
├── Packager.bx          its MatchBox half: unpack, check against r31's own manifest, flatten, runtime.json, archives
├── SmokeUefi.bx         boots a blank disk to the UEFI boot manager with the app's argument line
├── Tests.bx             the unit tests of the scripts (no download, no QEMU)
├── lib/                 what the scripts share: Options, Files, Bytes, Qmp, Detached (a program run in the background), Checks
├── tests/               the unit test cases
├── licenses/            license texts we must carry (Try Omarchy's MIT notice)
└── UPSTREAM.md          what comes from Try Omarchy, at which release and commit
scripts/get-matchbox.sh  downloads the MatchBox snapshot build for this system and checks its SHA-256
THIRD_PARTY_NOTICES.md   every component in the archive, its version and license, and where its source is
```

## Package

Needs bash, curl, `sha256sum` and [MatchBox](https://github.com/ortus-boxlang/matchbox) (`MATCHBOX`, else `matchbox` on the PATH); on Windows, Git Bash. `scripts/get-matchbox.sh` downloads the build CI uses (it needs `jq`):

```bash
scripts/get-matchbox.sh build/matchbox/matchbox      # build/matchbox/matchbox.exe on Windows
export MATCHBOX=build/matchbox/matchbox
runtime/package.sh                 # writes dist/, keeps downloads in build/downloads
runtime/package.sh --no-source     # skips the source archive and its 230 MB download
runtime/package.sh --version 0.1.0-snapshot --build version.json   # what CI does: the release version and its build stamp
```

It writes:

```text
dist/bxos-try-runtime-windows-x64-VERSION.zip  (+ .sha-256)
dist/bxos-try-runtime-windows-x64-VERSION.json                 the runtime.json inside the zip
dist/bxos-try-runtime-windows-x64-VERSION-source.zip  (+ .sha-256)
```

Every download must match its SHA-256 in the lock, every file of the r31 zip must match r31's own manifest, and the edk2 files must match the source zip. The archives are reproducible: the same inputs (and the same `--build` stamp) give the same bytes.

## Test

The unit tests of the scripts:

```bash
"$MATCHBOX" runtime/Tests.bx
```

On Windows (Git Bash), with the archive unpacked; the test starts QEMU in the background through `sh`:

```bash
powershell -NoProfile -Command "Expand-Archive dist/bxos-try-runtime-windows-x64-0.1.0.zip build/qemu"
"$MATCHBOX" runtime/SmokeUefi.bx --runtime build/qemu
```

On Linux, the same test with the system QEMU and the packaged firmware and data folder (`package.sh` leaves the unpacked runtime in `build/runtime`):

```bash
"$MATCHBOX" runtime/SmokeUefi.bx --qemu "$(command -v qemu-system-x86_64)" --qemu-img "$(command -v qemu-img)" \
	--share build/runtime/share --code build/runtime/share/edk2-x86_64-code.fd --vars build/runtime/share/edk2-i386-vars.fd
```

The test starts QEMU with the argument line the app sends on Windows, except the accelerator: TCG (`-accel tcg,thread=multi -cpu max`) unless `--accel whpx`. It uses the app's `-display sdl,window-close=off`, and only when SDL cannot open does it start again with `-display none`; it prints which one ran. It passes when QMP greets and `query-status` is running, the status port accepts a connection, the firmware writes to the serial log, a screendump is not one flat color, and `quit` ends QEMU with exit code 0.

## What CI proves, and what it does not

`.github/workflows/runtime.yml` runs on pull requests, on pushes to `development` and `main`, and by hand.

Both jobs download MatchBox with `scripts/get-matchbox.sh` and run the unit tests (`runtime/Tests.bx`) first.

The Windows job (`windows-latest`) packages the runtime, unpacks it, and checks that:

- the program starts (`-version`), so every DLL it links loads from the folder;
- `-accel help` lists `whpx` and `tcg`, `-display help` lists `sdl`, and the devices the app uses exist;
- the smoke test passes with TCG.

Then it tries the smoke test with WHPX and only reports the result in the job summary. GitHub's hosted runners are not expected to offer WHPX (no nested virtualization), so **WHPX is unverified** until that report shows it working, and the real check is on physical PCs. The archive, its `.sha-256` and its `.json` are uploaded as an artifact.

The Linux job checks the shell scripts, packages the runtime without the source archive, and runs the smoke test with Ubuntu's QEMU and the packaged firmware.

Not proven by CI: booting the BxOS image, WHPX on real hardware (Intel and AMD, Windows 10 and 11, a PC with full Hyper-V), the SDL window on a desktop, non-ASCII user folders. Whether the SDL display opens on the hosted runner is shown in the smoke test's output.

## Releases

The same flow as BxOS. `runtime/VERSION` holds the base version, and `scripts/release.sh` (tested by `scripts/release-test.sh`) does the rest.

| Push to | Version | Publishes |
|---|---|---|
| `development` | `X.Y.Z-snapshot+BUILD` | S3 channel `snapshot` and the rolling GitHub release `snapshot`, both replaced by the next snapshot |
| `main` | `X.Y.Z` | S3 `stable`, tag `vX.Y.Z` and its GitHub release. Then development moves to the next minor |

Pull requests only build and test. A patch release is a manual edit of `runtime/VERSION` on development before merging to main.

Each release is the archive, its `.sha-256`, its `.json` (the `runtime.json` inside, with a `build` stamp: build version, number, date, commit and channel), and the source archive. On S3:

```text
https://downloads.ortussolutions.com/ortussolutions/bxos/try/runtime/windows-x64/VERSION/   the files (X.Y.Z-snapshot or X.Y.Z)
https://downloads.ortussolutions.com/ortussolutions/bxos/try/runtime/windows-x64/latest.json  {snapshot, stable}: version, build, url, sha256, size, source, manifest
```

The app follows `snapshot` on its development branch and pins an exact `stable` version for its releases (its `runtime.lock.json`).

Still to do: sign the executables and DLLs with the Ortus code-signing certificate and check Authenticode, and add the MSYS2 source packages of the shipped libraries to the source archive.

## Phase 2: our own build

Import Try Omarchy's `runtime-build/` (MIT) into `runtime/`, build QEMU and virglrenderer in MSYS2 UCRT64 in CI from their pinned sources and patches, keep this archive layout and `runtime.json`, and run their smoke tests beside ours. `runtime/UPSTREAM.md` records what comes from them.

## Starting point

The runtime starts from [Try Omarchy for Windows](https://github.com/omacom/try-omarchy-windows) (MIT): its runtime release, its `runtime-build/`, its patches and its smoke tests, and from [WINQ-EMU](https://github.com/cmspam/winq-emu). We follow their updates and send fixes upstream.

## Licenses

QEMU is GPL-2.0. Each runtime archive is published with its corresponding source archive (Try Omarchy's source zip, unchanged, and this repository's scripts), and every input is pinned in `runtime/sources.lock.json`. Every component and its license is listed in `THIRD_PARTY_NOTICES.md`.

The scripts and docs in this repository are Copyright Ortus Solutions, under the Apache License 2.0 (`LICENSE`). Files that come from Try Omarchy keep their MIT notice (`runtime/UPSTREAM.md`).
