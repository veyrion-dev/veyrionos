#!/usr/bin/env python3
"""Boot VeyrionOS 0.4 desktop in QEMU (TCG), screenshot each test marker."""
import os, select, socket, subprocess, sys, time
from PIL import Image
root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ISO = os.environ.get('VEYRION_ISO', f'{root}/out/veyrionos-0.5.1-x86_64.iso')
outdir = sys.argv[1] if len(sys.argv) > 1 else '/tmp/veyrion-v03-shots'
os.makedirs(outdir, exist_ok=True)
mon_path = f'/tmp/veyrion-monitor-{os.getpid()}.sock'
cmd = ["qemu-system-x86_64", "-m", "1280", "-smp", "1",
       "-machine", "q35", "-cpu", "qemu64",
       "-device", "virtio-vga", "-device", "virtio-keyboard-pci",
       "-device", "virtio-tablet-pci",
       "-device", "intel-hda", "-device", "hda-duplex",
       "-netdev", "user,id=n0", "-device", "e1000,netdev=n0",
       "-kernel", f"{root}/out/vmlinuz-v02",
       "-initrd", f"{root}/out/initrd-v051.img",
       "-append", "console=ttyS0,115200 console=tty0 veyrion.test",
       "-cdrom", ISO,
       "-display", "none", "-serial", "stdio",
       "-monitor", f"unix:{mon_path},server,nowait"]
proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL,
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
MARKERS = ['DESKTOP','FILES','SETTINGS','EDITOR','STORE','TERMINAL','SPOTLIGHT',
 'LAUNCHPAD','CONTROL','BROWSER','OFFICE','SHEET','PDF','MAIL','DEVICES',
 'NOTIFICATIONS','MISSION','CALENDAR','SHARE','VOICE','BATTERY','SNAPSHOTS',
 'SHARED','INSTALLER','PERMISSIONS','UPDATES','SECUREBOOT','MISSION2','TASKMANAGER','SCREENSHOT','CLIPBOARD','BACKUP',
 'CLEANUP','SEARCH','CALCULATOR','IMAGEVIEWER','VIDEOPLAYER','MUSICPLAYER',
 'VMENU','SHORTCUTS','WALLPAPERS','NIGHTLIGHT','ASSISTANT','BACKUPSCHED','PERMCLEAR','THEMES','THEME-glass-light','THEME-midnight','THEME-desert-gold','THEME-emerald','THEME-rose','THEME-glass-dark','ARABIC','LOCK','DONE']
seen = set(); start = time.time()
while time.time() - start < 2700:
    r, _, _ = select.select([proc.stdout], [], [], 1)
    if r:
        chunk = os.read(proc.stdout.fileno(), 65536)
        if not chunk: break
        buf += chunk
        sys.stdout.write(chunk.decode(errors='replace')); sys.stdout.flush()
    for m in MARKERS:
        if f'VEYRION-TEST-{m}'.encode() in buf and m not in seen:
            seen.add(m); time.sleep(38 if m in ('OFFICE','SHEET','MAIL','BROWSER') else 8)
            screendump(m.lower())
    if b'VEYRION-TEST-LOGS-END' in buf:
        time.sleep(5); break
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
print('missing:', [m for m in MARKERS if m not in seen])
print('shots:', shots)
sys.exit(0 if 'DONE' in seen else 1)
