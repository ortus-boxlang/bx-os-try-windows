#!/usr/bin/env python3
"""The Python half of runtime/package.sh: reads the lock, checks and unpacks the inputs, writes runtime.json and the archives.

	python3 -I runtime/package.py inputs LOCK
		prints one line per download: FILE<TAB>URL<TAB>SHA256 (package.sh downloads and checks them)
	python3 -I runtime/package.py assemble --lock LOCK --downloads DIRECTORY --version VERSION --staging DIRECTORY
	                                       --output DIRECTORY --repository DIRECTORY [--source]

Standard library only, so it runs with any Python 3.9 or later on Windows (Git Bash), Linux and macOS. The downloads are
untrusted until their SHA-256 matches the lock; the runtime zip's own manifest is then checked file by file.
"""
import argparse
import bz2
import hashlib
import json
import os
import shutil
import sys
import time
import zipfile

NAME = "bxos-try-runtime-windows-x64"
# the console-less copy of QEMU: the app starts qemu-system-x86_64.exe without a window (CREATE_NO_WINDOW)
DROPPED = {"bin/qemu-system-x86_64w.exe"}
UPSTREAM_MANIFEST = "provenance/runtime-manifest.json"
# files from this repository that go into the source archive, beside Try Omarchy's source zip
OUR_SOURCES = ["LICENSE", "README.md", "THIRD_PARTY_NOTICES.md", "runtime", ".github/workflows/runtime.yml"]


def fail(message):
	sys.exit("package.py: " + message)


def sha256_bytes(data):
	return hashlib.sha256(data).hexdigest()


def sha256_file(path):
	digest = hashlib.sha256()
	with open(path, "rb") as source:
		for block in iter(lambda: source.read(1 << 20), b""):
			digest.update(block)
	return digest.hexdigest()


def downloads(lock):
	"""Every file to download: (file, url, sha256)."""
	out = [(lock["runtime"]["file"], lock["runtime"]["url"], lock["runtime"]["sha256"])]
	out += [(entry["file"], entry["url"], entry["sha256"]) for entry in lock["firmware"]["files"]]
	out.append((lock["source"]["file"], lock["source"]["url"], lock["source"]["sha256"]))
	return out


def checked(directory, file, sha256):
	path = os.path.join(directory, file)
	if not os.path.isfile(path):
		fail(f"missing download: {path}")
	actual = sha256_file(path)
	if actual != sha256:
		fail(f"{path}: SHA-256 is {actual}, the lock says {sha256}")
	return path


def safe_name(name):
	"""An archive member name that stays inside the folder it is unpacked to."""
	parts = name.split("/")
	if name.startswith("/") or "\\" in name or ":" in name or any(part in ("", ".", "..") for part in parts):
		fail(f"unsafe name in the runtime zip: {name!r}")
	return name


def target(name):
	"""Where an entry of Try Omarchy's zip goes in ours, or None to leave it out. bin/ becomes the root (the app's layout)."""
	if name in DROPPED:
		return None
	if name.startswith("bin/"):
		return name[len("bin/"):]
	if name.startswith(("LICENSES/", "provenance/")):
		return name
	if name == "README.txt":
		return "provenance/try-omarchy-README.txt"
	fail(f"unexpected entry in the runtime zip (the upstream layout changed?): {name}")


def unpack_runtime(zip_path, staging):
	"""Checks every file against the zip's own manifest, then writes the flat layout. Returns the upstream manifest."""
	with zipfile.ZipFile(zip_path) as archive:
		members = {safe_name(info.filename): info for info in archive.infolist() if not info.is_dir()}
		if UPSTREAM_MANIFEST not in members:
			fail(f"{UPSTREAM_MANIFEST} is missing from the runtime zip")
		manifest = json.loads(archive.read(UPSTREAM_MANIFEST))
		listed = {entry["path"]: entry for entry in manifest["files"]}
		unlisted = sorted(set(members) - set(listed) - {UPSTREAM_MANIFEST})
		if unlisted:
			fail("files in the runtime zip that its manifest does not list: " + ", ".join(unlisted))
		for path, entry in sorted(listed.items()):
			if path not in members:
				fail(f"the runtime manifest lists {path}, which is not in the zip")
			data = archive.read(members[path])
			if len(data) != entry["size"] or sha256_bytes(data) != entry["sha256"]:
				fail(f"{path} does not match the runtime manifest")
			destination = target(path)
			if destination is None:
				continue
			write(staging, destination, data)
		write(staging, target(UPSTREAM_MANIFEST), archive.read(UPSTREAM_MANIFEST))
	return manifest


def write(staging, relative, data):
	path = os.path.join(staging, *relative.split("/"))
	os.makedirs(os.path.dirname(path), exist_ok=True)
	with open(path, "wb") as out:
		out.write(data)


def add_firmware(lock, directory, staging):
	for entry in lock["firmware"]["files"]:
		with open(checked(directory, entry["file"], entry["sha256"]), "rb") as source:
			data = source.read()
		if entry.get("unpack") == "bz2":
			data = bz2.decompress(data)
			if len(data) != entry["unpackedSize"] or sha256_bytes(data) != entry["unpackedSha256"]:
				fail(f"{entry['file']} unpacks to a file that does not match the lock")
		elif "unpack" in entry:
			fail(f"unknown unpack method: {entry['unpack']}")
		write(staging, entry["path"], data)


def file_list(staging):
	out = []
	for folder, folders, files in os.walk(staging):
		folders.sort()
		for file in sorted(files):
			path = os.path.join(folder, file)
			relative = os.path.relpath(path, staging).replace(os.sep, "/")
			out.append({"path": relative, "size": os.path.getsize(path), "sha256": sha256_file(path)})
	return sorted(out, key=lambda entry: entry["path"])


def version_of(tag):
	return tag[1:] if tag.startswith("v") else tag


def runtime_json(lock, upstream, version, build, files):
	qemu, virgl = upstream["sources"]["qemu"], upstream["sources"]["virglrenderer"]
	return {
		"schema": 1,
		"name": NAME,
		"version": version,
		"build": build,
		"system": "windows",
		"arch": "x86_64",
		"program": "qemu-system-x86_64.exe",
		"firmware": {"code": "share/edk2-x86_64-code.fd", "vars": "share/edk2-i386-vars.fd", "edk2": lock["firmware"]["edk2"],
			"repository": lock["firmware"]["repository"], "commit": lock["firmware"]["commit"]},
		"upstream": {
			"project": "Try Omarchy for Windows",
			"repository": lock["runtime"]["repository"],
			"release": lock["runtime"]["release"],
			"url": lock["runtime"]["url"],
			"sha256": lock["runtime"]["sha256"],
			"manifestName": upstream["name"],
		},
		"qemu": {"version": version_of(qemu["baseTag"]), "repository": qemu["repository"], "commit": qemu["commit"],
			"baseTag": qemu["baseTag"], "baseCommit": qemu["baseCommit"], "license": qemu["license"],
			"patches": [os.path.basename(patch["file"]) for patch in qemu["patches"]]},
		"virglrenderer": {"version": version_of(virgl["baseTag"]), "repository": virgl["repository"], "commit": virgl["commit"],
			"baseTag": virgl["baseTag"], "baseCommit": virgl["baseCommit"], "license": virgl["license"],
			"patches": [os.path.basename(patch["file"]) for patch in virgl["patches"]]},
		"msys2Packages": upstream["msys2Packages"],
		"source": {"file": f"{NAME}-{version}-source.zip", "upstreamUrl": lock["source"]["url"], "upstreamSha256": lock["source"]["sha256"]},
		"files": files,
	}


def zip_time():
	"""Every entry gets the same time, so the same inputs give the same archive: SOURCE_DATE_EPOCH, or 1980-01-01."""
	epoch = int(os.environ.get("SOURCE_DATE_EPOCH", "315532800"))
	return time.gmtime(max(epoch, 315532800))[:6]


def write_zip(path, entries):
	"""entries: (name, source path or bytes, compress), written in name order with the same time and mode."""
	partial = path + ".partial"
	with zipfile.ZipFile(partial, "w") as archive:
		for name, source, compress in sorted(entries, key=lambda entry: entry[0]):
			info = zipfile.ZipInfo(name, zip_time())
			info.external_attr = 0o644 << 16
			info.compress_type = zipfile.ZIP_DEFLATED if compress else zipfile.ZIP_STORED
			if isinstance(source, bytes):
				archive.writestr(info, source)
				continue
			with open(source, "rb") as handle, archive.open(info, "w", force_zip64=True) as out:
				shutil.copyfileobj(handle, out, 1 << 20)
	os.replace(partial, path)
	with open(path + ".sha-256", "w", newline="\n") as out:
		out.write(f"{sha256_file(path)}  {os.path.basename(path)}\n")


def our_sources(repository):
	out = []
	for top in OUR_SOURCES:
		start = os.path.join(repository, *top.split("/"))
		if os.path.isfile(start):
			out.append((top, start))
			continue
		for folder, folders, files in os.walk(start):
			folders[:] = sorted(name for name in folders if name != "__pycache__")
			for file in sorted(files):
				path = os.path.join(folder, file)
				out.append((os.path.relpath(path, repository).replace(os.sep, "/"), path))
	return out


def check_source_firmware(lock, source_zip):
	"""The edk2 files we add must be the ones in the source we publish."""
	with zipfile.ZipFile(source_zip) as archive:
		for entry in lock["firmware"]["files"]:
			name = "qemu/pc-bios/" + entry["file"]
			try:
				data = archive.read(name)
			except KeyError:
				fail(f"{name} is missing from the source zip")
			if sha256_bytes(data) != entry["sha256"]:
				fail(f"{name} in the source zip differs from the firmware we add")


SOURCE_README = """Corresponding source for {name}-{version}.zip

upstream/{upstream_file}
	Published by Try Omarchy for Windows beside runtime release {release}, unchanged.
	SHA-256 {upstream_sha256}.
	It holds the QEMU tree (WINQ-EMU fork, commit {qemu_commit}) with its submodules
	(roms/edk2 included), the virglrenderer tree, and Try Omarchy's build recipe and patches the runtime was built with.
	The edk2 files in the runtime's share/ are qemu/pc-bios/ of that tree ({edk2}).

bx-os-try-windows/
	The scripts of https://github.com/ortus-boxlang/bx-os-try-windows that made the runtime archive from those inputs.

The MSYS2 libraries (the DLLs) are unchanged MSYS2 packages. Their list with versions is provenance/msys2-packages.txt in the
runtime archive; their sources are at https://mirror.msys2.org/mingw/sources/.
"""


def read_build(path, version):
	"""The build stamp for runtime.json: scripts/release.sh metadata --json FILE in CI, empty for a local build."""
	if not path:
		return {}
	with open(path, encoding="utf-8") as source:
		metadata = json.load(source)
	if metadata.get("version") != version:
		fail(f"{path} is for version {metadata.get('version')}, not {version}")
	keys = ("build_version", "build_id", "build_date", "revision", "channel")
	return {key: metadata[key] for key in keys if key in metadata}


def assemble(options):
	with open(options.lock, encoding="utf-8") as source:
		lock = json.load(source)
	version = options.version
	build = read_build(options.build, version)
	staging = options.staging
	shutil.rmtree(staging, ignore_errors=True)
	os.makedirs(staging)
	os.makedirs(options.output, exist_ok=True)

	runtime_zip = checked(options.downloads, lock["runtime"]["file"], lock["runtime"]["sha256"])
	upstream = unpack_runtime(runtime_zip, staging)
	add_firmware(lock, options.downloads, staging)
	shutil.copyfile(os.path.join(options.repository, "THIRD_PARTY_NOTICES.md"), os.path.join(staging, "THIRD_PARTY_NOTICES.md"))
	# Try Omarchy's MIT notice covers their patches and recipe in provenance/; their zip does not carry it
	with open(os.path.join(options.repository, "runtime", "licenses", "try-omarchy-windows.txt"), "rb") as source:
		write(staging, "LICENSES/try-omarchy-windows/LICENSE", source.read())
	for required in ("qemu-system-x86_64.exe", "qemu-img.exe", "share/edk2-x86_64-code.fd", "share/edk2-i386-vars.fd"):
		if not os.path.isfile(os.path.join(staging, *required.split("/"))):
			fail(f"{required} is missing from the runtime")

	manifest = runtime_json(lock, upstream, version, build, file_list(staging))
	text = json.dumps(manifest, indent="\t") + "\n"
	write(staging, "runtime.json", text.encode())
	base = os.path.join(options.output, f"{NAME}-{version}")
	with open(base + ".json", "w", encoding="utf-8", newline="\n") as out:
		out.write(text)
	write_zip(base + ".zip", [(entry["path"], os.path.join(staging, *entry["path"].split("/")), True) for entry in manifest["files"]]
		+ [("runtime.json", text.encode(), True)])
	print(f"{base}.zip: {len(manifest['files']) + 1} files")

	if options.source:
		source_zip = checked(options.downloads, lock["source"]["file"], lock["source"]["sha256"])
		check_source_firmware(lock, source_zip)
		readme = SOURCE_README.format(name=NAME, version=version, upstream_file=lock["source"]["file"], release=lock["runtime"]["release"],
			upstream_sha256=lock["source"]["sha256"], qemu_commit=upstream["sources"]["qemu"]["commit"], edk2=lock["firmware"]["edk2"])
		entries = [("README.txt", readme.encode(), True), ("upstream/" + lock["source"]["file"], source_zip, False)]
		entries += [("bx-os-try-windows/" + name, path, True) for name, path in our_sources(options.repository)]
		write_zip(base + "-source.zip", entries)
		print(f"{base}-source.zip")


def main():
	parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	commands = parser.add_subparsers(dest="command", required=True)
	inputs = commands.add_parser("inputs")
	inputs.add_argument("lock")
	build = commands.add_parser("assemble")
	build.add_argument("--lock", required=True)
	build.add_argument("--downloads", required=True)
	build.add_argument("--version", required=True)
	build.add_argument("--staging", required=True)
	build.add_argument("--output", required=True)
	build.add_argument("--repository", required=True)
	build.add_argument("--source", action="store_true", help="also write the -source.zip")
	build.add_argument("--build", help="scripts/release.sh metadata --json FILE: stamps runtime.json with the build")
	options = parser.parse_args()
	if options.command == "inputs":
		sys.stdout.reconfigure(newline="\n")
		with open(options.lock, encoding="utf-8") as source:
			for file, url, sha256 in downloads(json.load(source)):
				sys.stdout.write(f"{file}\t{url}\t{sha256}\n")
	else:
		assemble(options)


if __name__ == "__main__":
	main()
