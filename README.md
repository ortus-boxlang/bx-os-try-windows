# Try BxOS: Windows runtime

Status: **design.** Nothing is built yet. The design is in the BxOS docs: [Try BxOS](https://github.com/ortus-boxlang/bx-os/tree/development/docs/try), and this repository's part in [runtimes](https://github.com/ortus-boxlang/bx-os/blob/development/docs/try/runtimes.md).

This repository builds the virtual machine runtime that the [Try BxOS app](https://github.com/ortus-boxlang/bx-os-try) uses on Windows: QEMU for the Windows Hypervisor Platform, the graphics renderer, the UEFI firmware and the libraries they need. The app itself is in [`bx-os-try`](https://github.com/ortus-boxlang/bx-os-try).

## What is in the runtime

| Part | What |
| --- | --- |
| QEMU | Built for Windows x86_64, with the Windows Hypervisor Platform (WHPX) accelerator and our patches |
| Graphics | The WINQ-EMU renderer: VirGL (OpenGL) and Venus (Vulkan). CPU rendering when the GPU or driver cannot |
| Display | QEMU's SDL window |
| Firmware | edk2 for x86_64 |
| Libraries | Every DLL QEMU and the renderer load, so nothing comes from the system except Windows itself |

The guest it runs is x86_64 Arch Linux with BxOS, built by the [image factory](https://github.com/ortus-boxlang/bx-os/blob/development/docs/try/factory.md) in `bx-os`.

## Requirements

- Windows 10 or 11, 64-bit (x86_64). ARM64 Windows is not supported.
- Virtualization turned on in the firmware. The Try BxOS app turns on the Windows Hypervisor Platform feature if needed (one restart).

## Layout (planned)

```text
runtime/
├── sources.lock.json    every source: URL, version, SHA-256
├── patches/             one patch per change, each with its reason and upstream link
├── build.sh             the build, the same on a build machine and in CI
└── tests/               smoke tests: start, display, input, audio, network, the bridge ports
THIRD_PARTY_NOTICES.md   every component and its license
```

## Build (planned)

The build runs on Windows with MSYS2, in CI and on a build machine:

```bash
runtime/build.sh --output dist/
runtime/tests/run.sh dist/
```

## Releases (planned)

Each release is a versioned archive with a manifest (QEMU, renderer and firmware versions, the patches applied, the source commit), a SHA-256 and a signature:

```text
https://downloads.ortussolutions.com/ortussolutions/bxos/try/runtime/windows-x64/VERSION/
```

The executables and DLLs are signed with the Ortus code-signing certificate. The app pins one runtime version in its `runtime.lock.json`, so a runtime change reaches people with the next app release.

## Starting point

The runtime starts from [Try Omarchy for Windows](https://github.com/omacom/try-omarchy-windows) (MIT): its `runtime-build/`, its patches and its smoke tests, and from [WINQ-EMU](https://github.com/cmspam/winq-emu). We follow their updates and send fixes upstream.

## Licenses

QEMU is GPL-2.0. This repository holds the exact sources, patches and build for every binary we ship, which is how we offer their source. Every component and its license is listed in `THIRD_PARTY_NOTICES.md`.

Copyright Ortus Solutions for the build scripts and docs in this repository.
