# Upstream: Try Omarchy for Windows

This runtime starts from [Try Omarchy for Windows](https://github.com/omacom/try-omarchy-windows) (MIT) and the [WINQ-EMU](https://github.com/cmspam/winq-emu) QEMU and virglrenderer forks it builds.

| What | Where | Pinned at |
| --- | --- | --- |
| The runtime we repackage (phase 1) | release [`runtime-v1-r31`](https://github.com/omacom/try-omarchy-windows/releases/tag/runtime-v1-r31), `winq-emu-alpha10-portable.zip` | SHA-256 in `sources.lock.json` |
| Its corresponding source | the same release, `winq-emu-alpha10-source.zip` (QEMU and virglrenderer trees, the build recipe that made r31, the patches) | SHA-256 in `sources.lock.json` |
| The build recipe we read, and the license text we copied | repository [`omacom/try-omarchy-windows`](https://github.com/omacom/try-omarchy-windows/tree/e4b973bd9a698b4c45f2f6fe340bebf5c1b4feec/runtime-build), `runtime-build/` | commit `e4b973bd9a698b4c45f2f6fe340bebf5c1b4feec` |
| QEMU (WINQ-EMU fork, 11.0.0 base) and the edk2 files | [`cmspam/winq-emu-qemu`](https://github.com/cmspam/winq-emu-qemu) | commit `2ce303cfbbc8b0e4a7a3c66e27a094a980426d73` |

Notes on r31, checked on 2026-12-24:

- The runtime's `provenance/runtime-manifest.json` and `provenance/sources.lock.json` name the build `winq-emu-alpha10-source-r30` and list 34 QEMU patches; the repository's lock at `e4b973bd` is r32 with 35. Our archive records what r31 actually contains.
- r31 has no edk2 files, so `package.sh` adds `edk2-x86_64-code.fd`, `edk2-i386-vars.fd` and `edk2-licenses.txt` from `pc-bios/` of the QEMU fork at the commit above. They are byte for byte the files in the source zip's `qemu/pc-bios/`, and `package.sh` checks that when it writes the source archive.

## What is copied from Try Omarchy

- `runtime/licenses/try-omarchy-windows.txt`: their `LICENSE`, verbatim, from commit `e4b973bd`. `package.sh` puts it in the archive as `LICENSES/try-omarchy-windows/LICENSE`, because their patches and recipe are in the archive's `provenance/` and their zip does not carry the notice.
- Their runtime zip and source zip, unchanged inside our archives (see `THIRD_PARTY_NOTICES.md`).

No Try Omarchy code is copied into this repository in phase 1: `package.sh`, `Packager.bx`, `SmokeUefi.bx` and the rest of `runtime/` are ours (Apache-2.0). Phase 2 imports their `runtime-build/` into `runtime/`; each imported file then keeps their MIT notice in its header, and this file records the commit it came from.

Their MIT notice:

```text
MIT License

Copyright (c) 2026 Brandon South
Copyright (c) 2026 Try Omarchy contributors
```

The full text is in `runtime/licenses/try-omarchy-windows.txt`.
