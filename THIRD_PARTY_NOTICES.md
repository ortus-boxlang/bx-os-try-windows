# Third-party notices

The Windows runtime archive (`bxos-try-runtime-windows-x64-VERSION.zip`) redistributes the components below, each under its own license. The Apache-2.0 license in `LICENSE` covers only this repository's own scripts and documents.

Phase 1 (this version) repackages the runtime published by Try Omarchy for Windows as release `runtime-v1-r31` and adds the edk2 firmware from the same QEMU tree. Versions come from that runtime's `provenance/runtime-manifest.json` and `provenance/msys2-packages.txt`; the license texts are in the archive's `LICENSES/` folder.

## Components

| Component | Version | License | License text in the archive |
| --- | --- | --- | --- |
| QEMU (WINQ-EMU fork, `cmspam/winq-emu-qemu`), with Try Omarchy's 34 patches: `qemu-system-x86_64.exe`, `qemu-img.exe` | 11.0.0 base (`v11.0.0`), fork commit `2ce303cfbbc8b0e4a7a3c66e27a094a980426d73` | GPL-2.0, with parts under GPL-2.0-or-later, LGPL, BSD and MIT (see QEMU's `LICENSE`) | `LICENSES/qemu/` |
| virglrenderer (WINQ-EMU fork, `cmspam/winq-emu-virglrenderer`), with Try Omarchy's 9 patches: `libvirglrenderer-1.dll` | 1.3.0 base, fork commit `e80354b8f5a0dedc62374b905a181874682659cc` | MIT | `LICENSES/virglrenderer/` |
| edk2 OVMF for x86_64 (TianoCore): `share/edk2-x86_64-code.fd`, `share/edk2-i386-vars.fd` | from `pc-bios/` of the QEMU fork at the commit above; `roms/edk2-version` there says `edk2-stable202408` | BSD-2-Clause-Patent, and the licenses of the parts it bundles (OpenSSL and others) | `share/edk2-licenses.txt` |
| SeaBIOS: `share/bios.bin`, `share/bios-256k.bin`, `share/bios-microvm.bin` | from `pc-bios/` of the QEMU fork | LGPL-3.0 | sources in `qemu/roms/seabios` of the source zip |
| SeaVGABIOS: `share/vgabios*.bin` | from `pc-bios/` of the QEMU fork (built from SeaBIOS with `roms/config.vga-*`) | LGPL-3.0 | sources in `qemu/roms/seabios` of the source zip |
| iPXE: `share/efi-virtio.rom`, `share/pxe-virtio.rom` | from `pc-bios/` of the QEMU fork | GPL-2.0 or later, with the Unmodified Binary Distribution Licence option (see `COPYING` there) | sources in `qemu/roms/ipxe` of the source zip |
| qboot: `share/qboot.rom` | from `pc-bios/` of the QEMU fork | GPL-2.0 | sources in `qemu/roms/qboot` of the source zip |
| QEMU option ROMs: `share/kvmvapic.bin`, `share/linuxboot_dma.bin`, `share/multiboot_dma.bin`, `share/pvh.bin` | from the QEMU fork | GPL-2.0 (part of QEMU) | `LICENSES/qemu/` |
| SDL2 (`SDL2.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-SDL2` 2.32.10-1 | Zlib | `LICENSES/msys2/mingw-w64-ucrt-x86_64-SDL2/` |
| bzip2 (`libbz2-1.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-bzip2` 1.0.8-4 | bzip2-1.0.6 (BSD-style) | `LICENSES/msys2/mingw-w64-ucrt-x86_64-bzip2/` |
| libfdt from dtc (`libfdt-1.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-dtc` 1.8.1-2 | GPL-2.0-or-later or BSD-2-Clause (libfdt is dual licensed; the archive carries only the GPL text) | `LICENSES/msys2/mingw-w64-ucrt-x86_64-dtc/` |
| libintl from gettext (`libintl-8.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-gettext-runtime` 1.0-1 | LGPL-2.1-or-later (the library) | `LICENSES/msys2/mingw-w64-ucrt-x86_64-gettext-runtime/` |
| GLib (`libglib-2.0-0.dll`, `libgio-2.0-0.dll`, `libgobject-2.0-0.dll`, `libgmodule-2.0-0.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-glib2` 2.90.2-1 | LGPL-2.1-or-later | `LICENSES/msys2/mingw-w64-ucrt-x86_64-glib2/` |
| libepoxy (`libepoxy-0.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-libepoxy` 1.5.10-7 | MIT | `LICENSES/msys2/mingw-w64-ucrt-x86_64-libepoxy/` |
| libffi (`libffi-8.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-libffi` 3.8.3-1 | MIT | `LICENSES/msys2/mingw-w64-ucrt-x86_64-libffi/` |
| GCC runtime (`libgcc_s_seh-1.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-libgcc` 16.2.0-7 | GPL-3.0-or-later with the GCC Runtime Library Exception 3.1 | `LICENSES/msys2/mingw-w64-ucrt-x86_64-libgcc/` |
| libiconv (`libiconv-2.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-libiconv` 1.19.1-1 | LGPL-2.1-or-later (the library) | `LICENSES/msys2/mingw-w64-ucrt-x86_64-libiconv/` |
| libslirp (`libslirp-0.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-libslirp` 4.9.8-1 | BSD-3-Clause and MIT (the archive carries only its `COPYRIGHT` file) | `LICENSES/msys2/mingw-w64-ucrt-x86_64-libslirp/` |
| libusb (`libusb-1.0.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-libusb` 1.0.30-1 | LGPL-2.1-or-later | `LICENSES/msys2/mingw-w64-ucrt-x86_64-libusb/` |
| winpthreads from mingw-w64 (`libwinpthread-1.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-libwinpthread` 14.0.0.r777.g38da246f8-2 | MIT, with BSD-3-Clause parts | `LICENSES/msys2/mingw-w64-ucrt-x86_64-libwinpthread/` |
| ncurses (`libncursesw6.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-ncurses` 6.6-5 | X11 (MIT style) | `LICENSES/msys2/mingw-w64-ucrt-x86_64-ncurses/` |
| PCRE2 (`libpcre2-8-0.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-pcre2` 10.49-2 | BSD-3-Clause, with the PCRE2 exception | `LICENSES/msys2/mingw-w64-ucrt-x86_64-pcre2/` |
| pixman (`libpixman-1-0.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-pixman` 0.46.4-3 | MIT | `LICENSES/msys2/mingw-w64-ucrt-x86_64-pixman/` |
| zlib (`libz-1.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-zlib` 1.4-2 | Zlib | `LICENSES/msys2/mingw-w64-ucrt-x86_64-zlib/` |
| Zstandard (`libzstd.dll`) | MSYS2 `mingw-w64-ucrt-x86_64-zstd` 1.6.0-1 | BSD-3-Clause (zstd is dual licensed BSD-3-Clause or GPL-2.0) | `LICENSES/msys2/mingw-w64-ucrt-x86_64-zstd/` |
| Try Omarchy for Windows: the build recipe and patches the runtime was built with (`provenance/`) | release `runtime-v1-r31`; license text from commit `e4b973bd9a698b4c45f2f6fe340bebf5c1b4feec` | MIT, Copyright (c) 2026 Brandon South, Copyright (c) 2026 Try Omarchy contributors | `LICENSES/try-omarchy-windows/LICENSE` |
| WINQ-EMU (`cmspam/winq-emu`): the Windows changes inside the QEMU and virglrenderer forks above | Alpha 10 | GPL-2.0 (QEMU), MIT (virglrenderer) | `LICENSES/qemu/`, `LICENSES/virglrenderer/` |

The licenses of the ROMs and of the MSYS2 libraries follow each project's own license files and QEMU's `pc-bios/README`. They are listed here for convenience; the texts in the archive and in the sources are what apply.

## Getting the source

QEMU and several libraries are under the GPL or LGPL. Their corresponding source is published at the same place as each runtime archive, as `bxos-try-runtime-windows-x64-VERSION-source.zip`. It contains:

- `upstream/winq-emu-alpha10-source.zip`, unchanged, as Try Omarchy for Windows publishes it beside the runtime: <https://github.com/omacom/try-omarchy-windows/releases/download/runtime-v1-r31/winq-emu-alpha10-source.zip> (SHA-256 `4991ab864011b982963634101d586c7e71d8dccfc9cdf7a5c9afc326a82ec8e1`). It holds the QEMU tree at the fork commit above with its submodules (`roms/edk2`, `roms/seabios`, `roms/ipxe` and the others), the virglrenderer tree, the build recipe and the patches. The three edk2 files in `share/` are byte for byte the ones in its `qemu/pc-bios/`.
- `bx-os-try-windows/`: the scripts of this repository, <https://github.com/ortus-boxlang/bx-os-try-windows>, that made the archive from those inputs.

Every input is pinned by URL and SHA-256 in `runtime/sources.lock.json`. The MSYS2 libraries are unchanged MSYS2 packages at the versions above; their sources are at <https://mirror.msys2.org/mingw/sources/>. Adding those source packages to our source archive is planned (see the README).
