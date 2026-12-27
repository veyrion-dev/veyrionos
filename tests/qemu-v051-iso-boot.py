#!/usr/bin/env python3
"""Boot VeyrionOS 0.5.1 ISO via BIOS and UEFI, screenshot desktop."""
import os, shutil, socket, subprocess, sys, time
from PIL import Image
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISO = f'{root}/out/veyrionos-0.5.1-x86_64.iso'
outdir = sys.argv[1]
os.makedirs(outdir, exist_ok=True)

def boot(name, extra):
    mon = f'/tmp/veyrion-mon-{name}-{os.getpid()}.sock'
    cmd = ["qemu-system-x86_64", "-m", "1280", "-smp", "1",
           "-machine", "q35", "-cpu", "qemu64",
           "-device", "virtio-vga", "-device", "virtio-keyboard-pci",
           "-device", "virtio-tablet-pci",
           "-netdev", "user,id=n0", "-device", "e1000,netdev=n0",
           "-cdrom", ISO, "-boot", "d",
           "-display", "none", "-serial", "stdio",
           "-monitor", f"unix:{mon},server,nowait"] + extra
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    time.sleep(210)
    ppm = os.path.join(outdir, name + '.ppm')
    try:
        s = socket.socket(socket.AF_UNIX); s.connect(mon); s.recv(4096)
        s.sendall(f"screendump {ppm}\n".encode()); time.sleep(2)
        Image.open(ppm).save(os.path.join(outdir, name + '.png'))
        os.unlink(ppm)
        s.sendall(b"quit\n"); s.close()
    except Exception as e:
        print(name, 'screendump failed', e)
    try: proc.wait(timeout=20)
    except Exception: proc.kill()
    out = proc.stdout.read().decode(errors='replace') if proc.stdout else ''
    open(os.path.join(outdir, name + '.log'), 'w').write(out)
    print(name, 'done, log bytes', len(out))

boot('iso-bios', [])
shutil.copy("/usr/share/OVMF/OVMF_VARS_4M.fd", "/tmp/OVMF_VARS_V05.fd")
boot('iso-uefi', ["-drive", "if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd",
                  "-drive", "if=pflash,format=raw,file=/tmp/OVMF_VARS_V05.fd"])
