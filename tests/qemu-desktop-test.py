#!/usr/bin/env python3
"""Boot VeyrionOS 0.2 desktop in QEMU (TCG), screenshot each test marker."""
import os, select, socket, subprocess, sys, time
from PIL import Image
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISO = os.environ.get('VEYRION_ISO', f'{root}/out/veyrionos-0.2-x86_64.iso')
outdir = sys.argv[1] if len(sys.argv) > 1 else '/tmp/veyrion-shots'
os.makedirs(outdir, exist_ok=True)
mon_path = '/tmp/veyrion-monitor.sock'
try: os.unlink(mon_path)
except FileNotFoundError: pass
cmd = ["qemu-system-x86_64", "-m", "1536", "-smp", "2",
       "-machine", "q35", "-cpu", "qemu64",
       "-device", "virtio-vga", "-device", "virtio-keyboard-pci",
       "-device", "virtio-tablet-pci",
       "-device", "intel-hda", "-device", "hda-duplex",
       "-netdev", "user,id=n0", "-device", "e1000,netdev=n0",
       "-kernel", f"{root}/out/vmlinuz-v02",
       "-initrd", f"{root}/out/initrd-v02.img",
       "-append", "console=ttyS0,115200 console=tty0 veyrion.test",
       "-cdrom", ISO,
       "-display", "none", "-serial", "stdio",
       "-monitor", f"unix:{mon_path},server,nowait"]
proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
buf = b""; shots = []
def screendump(name):
    ppm = os.path.join(outdir, name + '.ppm')
    try:
        s = socket.socket(socket.AF_UNIX); s.connect(mon_path)
        s.recv(4096); s.sendall(f"screendump {ppm}\n".encode()); time.sleep(1.5)
        s.close()
        Image.open(ppm).save(os.path.join(outdir, name + '.png'))
        os.unlink(ppm); shots.append(name); print('shot', name, flush=True)
    except Exception as e:
        print('screendump failed', name, e, flush=True)
markers = ['VEYRION-TEST-FILES','VEYRION-TEST-SETTINGS','VEYRION-TEST-EDITOR',
           'VEYRION-TEST-STORE','VEYRION-TEST-TERMINAL','VEYRION-TEST-SPOTLIGHT',
           'VEYRION-TEST-LAUNCHPAD','VEYRION-TEST-CONTROL','VEYRION-TEST-ARABIC','VEYRION-TEST-LOCK',
           'VEYRION-TEST-DONE']
seen = set(); start = time.time(); desktop_shot = False
while time.time() - start < 900:
    r, _, _ = select.select([proc.stdout], [], [], 1)
    if r:
        chunk = os.read(proc.stdout.fileno(), 65536)
        if not chunk: break
        buf += chunk
        sys.stdout.write(chunk.decode(errors='replace')); sys.stdout.flush()
    if not desktop_shot and b'VEYRION-TEST-DESKTOP' in buf:
        screendump('01-desktop'); desktop_shot = True
        try:
            s = socket.socket(socket.AF_UNIX); s.connect(mon_path); s.recv(4096)
            s.sendall(b'mouse_move 520 748\n'); time.sleep(3); s.close()
        except Exception as e: print('mouse_move failed', e)
        screendump('02-dock-hover')
    for m in markers:
        if m.encode() in buf and m not in seen:
            seen.add(m); time.sleep(18)
            screendump(m.replace('VEYRION-TEST-', '').lower())
    if 'VEYRION-TEST-DONE' in seen and b'wpctl' not in buf[-2000:]:
        # give final commands time to print
        if time.time() - start > 0 and buf.count(b'VEYRION-TEST-DONE') and len(buf) > 0:
            pass
    if b'VEYRION-TEST-LOGS-END' in buf or time.time() - start > 800:
        # wait a bit for ps output then stop
        time.sleep(10); break
    if proc.poll() is not None:
        break
try:
    s = socket.socket(socket.AF_UNIX); s.connect(mon_path)
    s.sendall(b"quit\n"); s.close()
except Exception: pass
try: proc.wait(timeout=15)
except Exception: proc.kill()
open(os.path.join(outdir, 'serial.log'), 'wb').write(buf)
print('markers seen:', sorted(seen))
print('shots:', shots)
sys.exit(0 if 'VEYRION-TEST-DONE' in seen else 1)
