#!/usr/bin/env python3
"""Boot VeyrionOS in QEMU, run commands over serial, save the log.

Usage: qemu-test.py direct|iso|uefi LOGFILE
Exits non-zero if the banner or expected command output is missing.
"""
import os, select, subprocess, sys, time

mode, logfile = sys.argv[1], sys.argv[2]
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
base = ["qemu-system-x86_64", "-m", "512",
        "-netdev", "user,id=n0", "-device", "e1000,netdev=n0",
        "-display", "none", "-serial", "stdio", "-monitor", "none"]
if mode == "direct":
    cmd = base + ["-kernel", f"{root}/out/vmlinuz",
                  "-initrd", f"{root}/out/initrd.img",
                  "-append", "console=ttyS0,115200"]
elif mode == "uefi":
    import shutil
    shutil.copy("/usr/share/OVMF/OVMF_VARS_4M.fd", "/tmp/OVMF_VARS.fd")
    cmd = base + ["-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd",
                  "-drive", "if=pflash,format=raw,file=/tmp/OVMF_VARS.fd",
                  "-cdrom", f"{root}/out/veyrionos-0.1-x86_64.iso",
                  "-boot", "d"]
else:
    cmd = base + ["-cdrom", f"{root}/out/veyrionos-0.1-x86_64.iso",
                  "-boot", "d"]

proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
buf = b""

def read_until(needle, timeout):
    global buf
    end = time.time() + timeout
    while needle.encode() not in buf and time.time() < end:
        r, _, _ = select.select([proc.stdout], [], [], 1)
        if r:
            chunk = os.read(proc.stdout.fileno(), 65536)
            if not chunk:
                break
            buf += chunk
    return needle.encode() in buf

def send(line):
    proc.stdin.write((line + "\n").encode())
    proc.stdin.flush()
    time.sleep(2)

ok = True
# GRUB timeout is 5s; kernel+init should reach the banner well within 180s
# under TCG emulation (no KVM in the build environment).
if not read_until("Welcome to VeyrionOS", 180):
    print("FAIL: banner not seen"); ok = False
else:
    print("banner seen")
    time.sleep(3)
    for c in ["uname -a", "cat /etc/os-release", "veyrion",
              "veyrion-help", "ip addr", "ping -c 1 10.0.2.2", "ls /"]:
        before = buf.count(b"__DONE__")
        send(c + "; echo __DO''NE__")
        end = time.time() + 30
        while buf.count(b"__DONE__") <= before and time.time() < end:
            r, _, _ = select.select([proc.stdout], [], [], 1)
            if r:
                chunk = os.read(proc.stdout.fileno(), 65536)
                if chunk:
                    buf += chunk
        time.sleep(0.5)
    for needle in ["veyrionos", "PRETTY_NAME=\"VeyrionOS 0.1\"",
                   "VeyrionOS 0.1 - quick help",
                   "1 packets received"]:
        if needle.encode() not in buf:
            print(f"FAIL: expected output missing: {needle}"); ok = False
    send("poweroff")
    try:
        proc.wait(timeout=30)
        print(f"qemu exited rc={proc.returncode} after poweroff")
    except subprocess.TimeoutExpired:
        print("FAIL: poweroff did not stop QEMU"); ok = False
        proc.kill()

# Drain remaining output
try:
    while True:
        r, _, _ = select.select([proc.stdout], [], [], 1)
        if not r:
            break
        chunk = os.read(proc.stdout.fileno(), 65536)
        if not chunk:
            break
        buf += chunk
except OSError:
    pass

with open(logfile, "wb") as f:
    f.write(buf)
print(f"log written: {logfile} ({len(buf)} bytes)")
sys.exit(0 if ok else 1)
