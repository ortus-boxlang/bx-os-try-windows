#!/usr/bin/env python3
"""Smoke test for the Windows runtime: start QEMU with the Try BxOS app's argument line and boot a blank disk to the UEFI firmware.

	python3 -I runtime/tests/smoke_uefi.py --runtime DIRECTORY [options]
	python3 -I runtime/tests/smoke_uefi.py --qemu PATH --code PATH --vars PATH [--share DIRECTORY] [--qemu-img PATH] [options]

--runtime is an unpacked runtime archive (qemu-system-x86_64[.exe], qemu-img[.exe], share/). The explicit form runs the same test
with another QEMU, for example a Linux one with the edk2 files package.sh downloaded. Standard library only.

The arguments are the ones the app sends on Windows (bx-os-try: util/Qemu.bx, models/LaunchPlan.bx): q35, -L share, pflash UEFI
code and a copy of the variables template, a virtio disk, virtio-vga, -display sdl,window-close=off, qemu-xhci with usb-tablet,
user networking on virtio-net-pci with romfile=, the status port (virtserialport io.bxos.try.status on a loopback TCP chardev),
QMP on loopback TCP, the host credential in SMBIOS, the serial log in a file. Two differences:
  - the accelerator: --accel tcg (the default) sends -accel tcg,thread=multi -cpu max, as the app does without KVM; --accel whpx
    sends the app's -accel whpx -cpu host
  - the display: --display auto (the default) tries the app's sdl,window-close=off first and, only when SDL cannot open (no
    desktop, or QEMU built without SDL), starts again with -display none. The result says which one ran.
Then it checks:
  1. QMP greets, qmp_capabilities works, query-status says running, query-version answers.
  2. The status port accepts a TCP connection (QEMU listens with server=on,wait=off).
  3. The firmware writes to the serial log (boot manager or shell text).
  4. A QMP screendump is written and is not one flat color (the firmware drew on virtio-vga).
  5. quit through QMP ends QEMU with exit code 0.
"""
import argparse
import json
import os
import shutil
import socket
import subprocess
import sys
import time

MARKERS = (b"BdsDxe", b"Shell>", b"UEFI Interactive Shell", b"Boot0", b"Press ESC")
APP_DISPLAY = "sdl,window-close=off"
# what QEMU prints when the SDL display cannot start
SDL_FAILURES = ("Could not initialize SDL", "SDL support is disabled", "Parameter 'type' does not accept value 'sdl'",
	"display 'sdl' is not available", "SDL2 not available")


def free_port():
	with socket.socket() as listener:
		listener.bind(("127.0.0.1", 0))
		return listener.getsockname()[1]


class Qmp:
	def __init__(self, port, deadline, process):
		last = None
		while time.time() < deadline:
			if process.poll() is not None:
				raise RuntimeError(f"QEMU exited with {process.returncode} before QMP opened")
			try:
				self.socket = socket.create_connection(("127.0.0.1", port), timeout=30)
				break
			except OSError as error:
				last = error
				time.sleep(0.2)
		else:
			raise RuntimeError(f"QMP did not open: {last}")
		self.file = self.socket.makefile("rwb")
		greeting = self.read()
		if "QMP" not in greeting:
			raise RuntimeError(f"no QMP greeting: {greeting}")

	def read(self):
		while True:
			line = self.file.readline()
			if not line:
				raise RuntimeError("QMP closed")
			message = json.loads(line)
			if "event" not in message:
				return message

	def run(self, command, **arguments):
		payload = {"execute": command}
		if arguments:
			payload["arguments"] = arguments
		self.file.write(json.dumps(payload).encode() + b"\r\n")
		self.file.flush()
		reply = self.read()
		if "error" in reply:
			raise RuntimeError(f"{command}: {reply['error']}")
		return reply.get("return")

	def close(self):
		try:
			self.socket.close()
		except OSError:
			pass


def ppm_is_flat(path):
	"""True when a binary PPM (P6) holds one color, or is not a PPM."""
	with open(path, "rb") as source:
		data = source.read()
	if not data.startswith(b"P6"):
		return True
	fields, index = [], 2
	while len(fields) < 3:
		while data[index:index + 1].isspace():
			index += 1
		if data[index:index + 1] == b"#":
			index = data.index(b"\n", index) + 1
			continue
		start = index
		while not data[index:index + 1].isspace():
			index += 1
		fields.append(int(data[start:index]))
	pixels = data[index + 1:]
	first = pixels[:3]
	return all(pixels[offset:offset + 3] == first for offset in range(0, len(pixels), 3 * 97))


def option_value(value):
	"""A value inside a QEMU option list: QEMU reads a doubled comma as a comma (Qemu.optionValue in the app)."""
	return value.replace(",", ",,")


def command_line(options, display, vars_copy, disk, disk_format, serial_log, qmp_port, status_port):
	accelerator = ["-accel", "whpx", "-cpu", "host"] if options.accel == "whpx" else ["-accel", "tcg,thread=multi", "-cpu", "max"]
	command = [options.qemu, "-name", "Try BxOS", "-machine", "q35"]
	if options.share:
		command += ["-L", options.share]
	command += accelerator
	command += ["-smp", str(options.cpus), "-m", str(options.memory)]
	command += ["-drive", "if=pflash,format=raw,readonly=on,file=" + option_value(os.path.abspath(options.code)),
		"-drive", "if=pflash,format=raw,file=" + option_value(vars_copy)]
	command += ["-drive", f"file={option_value(disk)},format={disk_format},if=virtio,discard=unmap"]
	command += ["-device", "virtio-vga", "-display", display]
	command += ["-device", "qemu-xhci", "-device", "usb-tablet"]
	command += ["-netdev", "user,id=n0", "-device", "virtio-net-pci,netdev=n0,romfile="]
	command += ["-device", "virtio-serial-pci",
		"-chardev", f"socket,id=trystatus,host=127.0.0.1,port={status_port},server=on,wait=off",
		"-device", "virtserialport,chardev=trystatus,name=io.bxos.try.status"]
	command += ["-qmp", f"tcp:127.0.0.1:{qmp_port},server=on,wait=off"]
	command += ["-smbios", "type=11,value=io.systemd.credential:bxostry.host=smoke"]
	command += ["-serial", "file:" + serial_log]
	return command


def tail(path, size=2000):
	if not os.path.exists(path):
		return ""
	with open(path, "rb") as source:
		return source.read()[-size:].decode("utf-8", "replace")


def start(options, display, work, disk, disk_format):
	"""Starts QEMU. Returns (process, qmp_port, status_port, serial_log, stderr_path)."""
	vars_copy = os.path.join(work, "vars.fd")
	shutil.copyfile(options.vars, vars_copy)
	serial_log = os.path.join(work, "serial.log")
	if os.path.exists(serial_log):
		os.remove(serial_log)
	qmp_port, status_port = free_port(), free_port()
	command = command_line(options, display, vars_copy, disk, disk_format, serial_log, qmp_port, status_port)
	print("QEMU:", subprocess.list2cmdline(command), flush=True)
	stderr_path = os.path.join(work, "qemu-stderr.log")
	with open(stderr_path, "wb") as stderr:
		process = subprocess.Popen(command, cwd=work, stdin=subprocess.DEVNULL, stdout=stderr, stderr=stderr)
	return process, qmp_port, status_port, serial_log, stderr_path


def sdl_failed(process, stderr_path, seconds=10):
	"""True when QEMU stopped within a few seconds because the SDL display could not start."""
	deadline = time.time() + seconds
	while time.time() < deadline and process.poll() is None:
		time.sleep(0.25)
	if process.poll() is None:
		return False
	output = tail(stderr_path, 20000)
	return any(failure in output for failure in SDL_FAILURES)


def summary(lines):
	path = os.environ.get("GITHUB_STEP_SUMMARY")
	if path:
		with open(path, "a", encoding="utf-8") as out:
			out.write("\n".join(lines) + "\n")


def main():
	parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
	parser.add_argument("--runtime", help="an unpacked runtime archive: sets --qemu, --qemu-img, --share, --code and --vars")
	parser.add_argument("--qemu", help="qemu-system-x86_64")
	parser.add_argument("--qemu-img", help="qemu-img, to make the blank qcow2 disk (without it: a raw file)")
	parser.add_argument("--share", help="QEMU's data folder, sent as -L like the app does on Windows")
	parser.add_argument("--code", help="edk2-x86_64-code.fd")
	parser.add_argument("--vars", help="edk2-i386-vars.fd (the template; the test uses a copy)")
	parser.add_argument("--accel", choices=["tcg", "whpx"], default="tcg")
	parser.add_argument("--display", choices=["auto", "sdl", "none"], default="auto",
		help="auto: the app's sdl,window-close=off, or none when SDL cannot open")
	parser.add_argument("--cpus", type=int, default=2)
	parser.add_argument("--memory", type=int, default=2048, help="MB (the app's smallest setting is 2048)")
	parser.add_argument("--work", default="smoke-work")
	parser.add_argument("--timeout", type=float, default=300, help="seconds to wait for the firmware")
	options = parser.parse_args()
	if options.runtime:
		suffix = ".exe" if os.path.exists(os.path.join(options.runtime, "qemu-system-x86_64.exe")) else ""
		options.qemu = options.qemu or os.path.join(options.runtime, "qemu-system-x86_64" + suffix)
		options.qemu_img = options.qemu_img or os.path.join(options.runtime, "qemu-img" + suffix)
		options.share = options.share or os.path.join(options.runtime, "share")
		options.code = options.code or os.path.join(options.runtime, "share", "edk2-x86_64-code.fd")
		options.vars = options.vars or os.path.join(options.runtime, "share", "edk2-i386-vars.fd")
	if not (options.qemu and options.code and options.vars):
		parser.error("give --runtime, or --qemu, --code and --vars")
	for name in ("qemu", "qemu_img", "code", "vars"):
		value = getattr(options, name)
		if value:
			setattr(options, name, os.path.abspath(value))
	if options.share:
		options.share = os.path.abspath(options.share)

	work = os.path.abspath(options.work)
	shutil.rmtree(work, ignore_errors=True)
	os.makedirs(work)
	if options.qemu_img:
		disk, disk_format = os.path.join(work, "disk.qcow2"), "qcow2"
		subprocess.run([options.qemu_img, "create", "-f", "qcow2", disk, "1G"], check=True)
	else:
		disk, disk_format = os.path.join(work, "disk.raw"), "raw"
		with open(disk, "wb") as handle:
			handle.truncate(64 * 1024 * 1024)
	screen = os.path.join(work, "screen.ppm")

	display = "none" if options.display == "none" else APP_DISPLAY
	display_note = display
	process, qmp_port, status_port, serial_log, stderr_path = start(options, display, work, disk, disk_format)
	if options.display == "auto" and sdl_failed(process, stderr_path):
		reason = tail(stderr_path, 400).strip().splitlines()[-1:] or ["no output"]
		display_note = f"none (SDL could not open: {reason[0]})"
		print("display: SDL could not open, starting again with -display none", flush=True)
		shutil.copyfile(stderr_path, os.path.join(work, "qemu-stderr-sdl.log"))
		process, qmp_port, status_port, serial_log, stderr_path = start(options, "none", work, disk, disk_format)

	deadline = time.time() + options.timeout
	failures, results = [], []
	qmp = None
	try:
		qmp = Qmp(qmp_port, time.time() + 60, process)
		qmp.run("qmp_capabilities")
		status = qmp.run("query-status")
		if status.get("status") != "running":
			failures.append(f"query-status is {status.get('status')}, not running")
		version = qmp.run("query-version")
		results.append(f"QMP: running, QEMU {version['qemu']['major']}.{version['qemu']['minor']}.{version['qemu']['micro']} {version.get('package', '').strip()}")

		try:
			socket.create_connection(("127.0.0.1", status_port), timeout=5).close()
			results.append("status port: accepts connections")
		except OSError as error:
			failures.append(f"the status port refused: {error}")

		seen = None
		while time.time() < deadline and seen is None:
			if process.poll() is not None:
				failures.append(f"QEMU exited early with {process.returncode}")
				break
			try:
				with open(serial_log, "rb") as handle:
					text = handle.read()
				seen = next((marker for marker in MARKERS if marker in text), None)
			except FileNotFoundError:
				pass
			time.sleep(1)
		if seen is None:
			failures.append("no firmware text on the serial log before the deadline")
		else:
			results.append(f"serial: firmware wrote {seen.decode()!r}")

		qmp.run("screendump", filename=screen)
		time.sleep(1)
		if not os.path.exists(screen) or ppm_is_flat(screen):
			failures.append("the screendump is missing or one flat color")
		else:
			results.append("screendump: the firmware drew on virtio-vga")

		qmp.run("quit")
		code = process.wait(timeout=60)
		if code != 0:
			failures.append(f"QEMU exit code {code} after quit")
		else:
			results.append("quit: exit code 0")
	except Exception as error:  # every failure is reported the same way
		failures.append(str(error))
	finally:
		if qmp:
			qmp.close()
		if process.poll() is None:
			process.kill()
			process.wait()

	for name in ("serial.log", "qemu-stderr.log"):
		text = tail(os.path.join(work, name))
		if text:
			print(f"--- {name} (last 2000 bytes)\n{text}")
	lines = [f"accelerator: {options.accel}", f"display: {display_note}"] + results
	print("\n".join(lines))
	if failures:
		print("FAILED:", *failures, sep="\n  ")
		summary(["### UEFI smoke test: failed", ""] + [f"- {line}" for line in lines + failures])
		return 1
	print("PASSED")
	summary(["### UEFI smoke test: passed", ""] + [f"- {line}" for line in lines])
	return 0


if __name__ == "__main__":
	sys.exit(main())
