#!/usr/bin/env python3
"""Installer engine tests in QEMU on virtual disks only.
Usage: qemu-installer-test.py <erase|dual|erase-enc> <disk.img> <logfile>
Boots live ISO kernel+initrd with veyrion.installtest=<mode>; the guest
runs the installer engine on /dev/vda, prints INSTALLTEST rc, powers off.
"""
import os, subprocess, sys
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
mode, disk, logfile = sys.argv[1], sys.argv[2], sys.argv[3]
cmd = ["qemu-system-x86_64", "-m", "4096", "-smp", "2",
       "-machine", "q35", "-cpu", "qemu64",
       "-device", "virtio-vga", "-device", "virtio-keyboard-pci",
       "-netdev", "user,id=n0", "-device", "e1000,netdev=n0",
       "-kernel", f"{root}/out/vmlinuz-v02",
       "-initrd", f"{root}/out/initrd-v04.img",
       "-append", f"console=ttyS0,115200 console=tty0 veyrion.installtest={mode} veyrion.profile=daily",
       "-cdrom", f"{root}/out/veyrionos-0.4-x86_64.iso",
       "-drive", f"file={disk},format=raw,if=virtio",
       "-display", "none", "-serial", "stdio", "-no-reboot"]
with open(logfile, 'wb') as log:
    try:
        r = subprocess.run(cmd, stdout=log, stderr=subprocess.STDOUT,
                           stdin=subprocess.DEVNULL, timeout=1800)
        print('qemu rc', r.returncode)
    except subprocess.TimeoutExpired:
        print('TIMEOUT')
data = open(logfile, 'rb').read().decode(errors='replace')
ok = 'INSTALLTEST rc=0' in data and 'DONE: VeyrionOS installed' in data
print('INSTALLTEST', mode, 'OK' if ok else 'FAILED')
sys.exit(0 if ok else 1)
