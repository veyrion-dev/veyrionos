#!/usr/bin/env python3
"""VeyrionOS v0.4 apps: device manager, notification center, mission
control (honest app/workspace overview), calendar, LAN sharing + phone
upload, voice/OCR, battery saver, snapshots, shared-layer report.
Our own implementation; Arabic + English. Modes via argv[1]."""
import gi, os, sys, subprocess, time, json, glob, hashlib, calendar as calmod
from datetime import date
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, GLib, Gdk

HOME = os.path.expanduser('~')
SHARE = '/usr/share/veyrionos'
LANG = os.environ.get('VEYRION_LANG', 'en')
RTL = LANG == 'ar'
T = {
 'en': dict(devices='Device Manager', refresh='Refresh', troubleshoot='Troubleshoot',
   copy_report='Copy report', notif='Notification Center', clear='Clear all',
   mission='Mission Control', workspaces='Workspaces', running='Running apps',
   calendar='Calendar', add_event='Add event', today='Today',
   share='LAN Sharing & Phone', start_share='Start sharing', stop_share='Stop sharing',
   voice='Voice Typing & OCR', record='Record 5 seconds', ocr='OCR screenshot (Arabic+English)',
   battery='Battery Saver', saver_on='Turn saver on', saver_off='Turn saver off',
   snapshots='System Snapshots', snap_now='Create snapshot', restore='Restore',
   shared='Shared Layer Report', scan='Measure duplication'),
 'ar': dict(devices='مدير الأجهزة', refresh='تحديث', troubleshoot='حل المشاكل',
   copy_report='نسخ التقرير', notif='مركز الإشعارات', clear='مسح الكل',
   mission='التحكم بالمهمات', workspaces='مساحات العمل', running='التطبيقات الجارية',
   calendar='التقويم', add_event='إضافة حدث', today='اليوم',
   share='المشاركة والهاتف', start_share='بدء المشاركة', stop_share='إيقاف المشاركة',
   voice='الكتابة الصوتية والتعرف على النص', record='تسجيل ٥ ثوانٍ', ocr='قراءة نص الشاشة (عربي+إنجليزي)',
   battery='توفير البطارية', saver_on='تشغيل التوفير', saver_off='إيقاف التوفير',
   snapshots='لقطات النظام', snap_now='إنشاء لقطة', restore='استعادة',
   shared='تقرير الطبقة المشتركة', scan='قياس التكرار'),
}
def tr(k): return T.get(LANG, T['en']).get(k, k)
CSS = b"""
window { font-family: "DejaVu Sans", "Noto Sans Arabic", sans-serif; }
.card { background: rgba(255,255,255,0.82); border-radius: 16px; padding: 18px;
  box-shadow: 0 12px 32px rgba(0,0,0,0.22); }
.title { font-size: 24px; font-weight: bold; }
button { border-radius: 12px; padding: 9px 16px; }
entry { border-radius: 12px; padding: 9px; }
.mono { font-family: monospace; font-size: 12px; }
"""
def load_css():
    p = Gtk.CssProvider(); p.load_from_data(CSS)
    d = Gdk.Display.get_default()
    if d: Gtk.StyleContext.add_provider_for_display(d, p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
def run(cmd, timeout=10):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip()
    except Exception as e:
        return str(e)
def spawn(cmd):
    subprocess.Popen(cmd, shell=isinstance(cmd, str),
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

class App(Gtk.Application):
    title = 'VeyrionOS'; w = 820; h = 600
    def do_activate(self):
        load_css()
        if RTL: Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
        win = Gtk.ApplicationWindow(application=self, title=self.title)
        win.set_default_size(self.w, self.h)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(20); box.set_margin_start(24); box.set_margin_end(24)
        box.set_margin_bottom(20)
        t = Gtk.Label(label=self.title); t.add_css_class('title')
        t.set_halign(Gtk.Align.START); box.append(t)
        self.box = box; self.build(box)
        win.set_child(box); win.present()
    def build(self, box): pass
    def textview(self, box, text=''):
        tv = Gtk.TextView(); tv.set_editable(False); tv.set_monospace(True)
        tv.set_wrap_mode(Gtk.WrapMode.WORD_CHAR)
        tv.get_buffer().set_text(text)
        sc = Gtk.ScrolledWindow(); sc.set_child(tv); sc.set_vexpand(True)
        box.append(sc); return tv
    def row(self, box, *widgets):
        r = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for w in widgets: r.append(w)
        box.append(r); return r

# ---------------- Device Manager ----------------
def device_report():
    lines = []
    try:
        cpu = [l.split(':', 1)[1].strip() for l in open('/proc/cpuinfo')
               if l.startswith('model name')][0]
    except Exception: cpu = '?'
    mem = run(['sh', '-c', "awk '/MemTotal/{print int($2/1024)}' /proc/meminfo"])
    lines.append(f'CPU: {cpu}\nRAM: {mem} MB\nKernel: {run(["uname","-r"])}')
    for label, path in [('Network', '/sys/class/net'), ('Graphics', '/sys/class/drm'),
                        ('Sound', '/sys/class/sound'), ('Storage', '/sys/class/block'),
                        ('Battery', '/sys/class/power_supply'),
                        ('Backlight', '/sys/class/backlight'),
                        ('Bluetooth', '/sys/class/bluetooth'),
                        ('Input', '/sys/class/input')]:
        try: items = sorted(os.listdir(path))
        except Exception: items = []
        lines.append(f'{label}: {", ".join(items) if items else "none detected"}')
    lines.append('\nPCI devices:\n' + (run(['lspci'], 5) or 'lspci unavailable'))
    lines.append('\nUSB devices:\n' + (run(['lsusb'], 5) or 'lsusb unavailable'))
    lines.append('\nWi-Fi (iwctl):\n' + (run(['iwctl', 'device', 'list'], 5) or 'no Wi-Fi device'))
    lines.append('\nAudio (wpctl):\n' + run(['wpctl', 'status'], 5)[:1200])
    return '\n'.join(lines)

class Devices(App):
    title = 'Device Manager'
    def build(self, box):
        self.tv = self.textview(box, device_report())
        b1 = Gtk.Button(label=tr('refresh'))
        b1.connect('clicked', lambda *_: self.tv.get_buffer().set_text(device_report()))
        b2 = Gtk.Button(label=tr('troubleshoot'))
        b2.connect('clicked', lambda *_: self.troubleshoot())
        b3 = Gtk.Button(label=tr('copy_report'))
        b3.connect('clicked', lambda *_: spawn(
            'wl-copy < /tmp/veyrion-device-report.txt'))
        self.row(box, b1, b2, b3)
    def troubleshoot(self):
        out = ['== Troubleshooters ==']
        out.append('Network gateway ping: ' + run(
            ['sh', '-c', 'ping -c1 -W3 $(ip route | awk "/default/{print \\$3; exit}") 2>&1 | tail -2'], 8))
        out.append('DNS: ' + run(['sh', '-c', 'getent hosts example.com || echo DNS-FAILED'], 8))
        out.append('Audio sinks: ' + run(['wpctl', 'status'], 5)[:600])
        out.append('Disk space:\n' + run(['df', '-h', '/'], 5))
        out.append('Recent kernel errors:\n' + run(
            ['sh', '-c', 'dmesg 2>/dev/null | grep -iE "error|fail|firmware" | tail -15'], 5))
        txt = device_report() + '\n\n' + '\n'.join(out)
        open('/tmp/veyrion-device-report.txt', 'w').write(txt)
        self.tv.get_buffer().set_text(txt)

# ---------------- Notification Center ----------------
class Notifications(App):
    title = 'Notification Center'; w = 520
    def build(self, box):
        self.tv = self.textview(box, self.history())
        b1 = Gtk.Button(label=tr('refresh'))
        b1.connect('clicked', lambda *_: self.tv.get_buffer().set_text(self.history()))
        b2 = Gtk.Button(label=tr('clear'))
        b2.connect('clicked', lambda *_: (run(['makoctl', 'dismiss', '--all']),
            self.tv.get_buffer().set_text(self.history())))
        b3 = Gtk.Button(label='Test notification')
        b3.connect('clicked', lambda *_: spawn(
            'notify-send VeyrionOS "Notification center works"'))
        self.row(box, b1, b2, b3)
    def history(self):
        h = run(['makoctl', 'history'], 5)
        lst = run(['makoctl', 'list'], 5)
        return ('Active:\n' + (lst or 'none') + '\n\nHistory:\n' +
                (h or 'No notifications yet'))

# ---------------- Mission Control (honest overview) ----------------
class Mission(App):
    title = 'Mission Control'
    def build(self, box):
        box.append(Gtk.Label(label=tr('workspaces') +
            ' (labwc: Super+1..4 switches; buttons below send the keys)'))
        btns = []
        for i in range(1, 5):
            b = Gtk.Button(label=f'Workspace {i}')
            b.connect('clicked', lambda _b, i=i: spawn(
                f'wtype -M logo {i} -m logo'))
            btns.append(b)
        self.row(box, *btns)
        box.append(Gtk.Label(label=tr('running')))
        self.tv = self.textview(box, self.apps())
        b = Gtk.Button(label=tr('refresh'))
        b.connect('clicked', lambda *_: self.tv.get_buffer().set_text(self.apps()))
        self.row(box, b)
    def apps(self):
        seen = {}
        for p in glob.glob('/proc/[0-9]*/cmdline'):
            try:
                cmd = open(p, 'rb').read().replace(b'\0', b' ').decode(errors='replace').strip()
            except Exception: continue
            for key in ('firefox', 'soffice', 'thunderbird', 'evince', 'foot',
                        'veyrion-files', 'veyrion-settings', 'veyrion-store',
                        'veyrion-editor', 'veyrion-installer', 'mpv'):
                if key in cmd: seen[key] = cmd[:110]
        if not seen: return 'No major apps running'
        return '\n'.join(f'● {k}\n  {v}' for k, v in sorted(seen.items()))

# ---------------- Calendar ----------------
CAL_FILE = HOME + '/.local/share/veyrion/calendar.json'
class Calendar(App):
    title = 'Calendar'
    def build(self, box):
        today = date.today()
        box.append(Gtk.Label(label=f"{tr('today')}: {today.isoformat()}"))
        self.tv = self.textview(box, calmod.month(today.year, today.month) +
                                '\n' + self.events())
        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text('2026-12-27 10:00 Meeting')
        self.entry.set_hexpand(True)
        b = Gtk.Button(label=tr('add_event'))
        b.connect('clicked', lambda *_: self.add())
        self.row(box, self.entry, b)
    def load(self):
        try: return json.load(open(CAL_FILE))
        except Exception: return []
    def events(self):
        ev = self.load()
        return 'Events:\n' + ('\n'.join(ev) if ev else 'none')
    def add(self):
        txt = self.entry.get_text().strip()
        if not txt: return
        ev = self.load(); ev.append(txt); ev.sort()
        os.makedirs(os.path.dirname(CAL_FILE), exist_ok=True)
        json.dump(ev, open(CAL_FILE, 'w'))
        # ICS export alongside
        ics = ['BEGIN:VCALENDAR', 'VERSION:2.0', 'PRODID:-//VeyrionOS//Calendar//EN']
        for e in ev:
            ics += ['BEGIN:VEVENT', 'SUMMARY:' + e, 'END:VEVENT']
        ics.append('END:VCALENDAR')
        open(HOME + '/Documents/veyrion-calendar.ics', 'w').write('\n'.join(ics))
        self.entry.set_text('')
        today = date.today()
        self.tv.get_buffer().set_text(calmod.month(today.year, today.month) +
                                      '\n' + self.events())

# ---------------- LAN sharing + phone upload ----------------
class Share(App):
    title = 'LAN Sharing & Phone'
    def build(self, box):
        os.makedirs(HOME + '/Public', exist_ok=True)
        self.info = Gtk.Label(label=self.status()); self.info.set_wrap(True)
        box.append(self.info)
        b1 = Gtk.Button(label=tr('start_share'))
        b1.connect('clicked', lambda *_: self.start())
        b2 = Gtk.Button(label=tr('stop_share'))
        b2.connect('clicked', lambda *_: self.stop())
        b3 = Gtk.Button(label='Open Public folder')
        b3.connect('clicked', lambda *_: spawn('veyrion-files ' + HOME + '/Public'))
        self.row(box, b1, b2, b3)
        box.append(Gtk.Label(label='Put files in ~/Public, start sharing, then open '
            'the address on your phone/computer on the same Wi-Fi to download. '
            'Uploads from the phone land in ~/Public too. '
            'Sharing opens port 8765 on your local network only while running.'))
    def ip(self):
        out = run(['sh', '-c', "ip -o addr show scope global | awk '{print $4}' | head -1"])
        return out.split('/')[0] if out else '127.0.0.1'
    def status(self):
        pid = run(['pgrep', '-f', 'veyrion-share-server'])
        if pid: return f'Sharing ON — http://{self.ip()}:8765/'
        return 'Sharing is off'
    def start(self):
        spawn('veyrion-share-server')
        GLib.timeout_add(1200, lambda: (self.info.set_label(self.status()), False)[1])
    def stop(self):
        run(['pkill', '-f', 'veyrion-share-server'])
        self.info.set_label(self.status())

# ---------------- Voice typing & OCR ----------------
class Voice(App):
    title = 'Voice Typing & OCR'
    def build(self, box):
        self.tv = self.textview(box, self.availability())
        b1 = Gtk.Button(label=tr('record'))
        b1.connect('clicked', lambda *_: self.record())
        b2 = Gtk.Button(label=tr('ocr'))
        b2.connect('clicked', lambda *_: self.ocr())
        self.row(box, b1, b2)
    def availability(self):
        whisper = run(['sh', '-c', 'command -v whisper-cli || command -v whisper-cpp || true'])
        tess = run(['sh', '-c', 'tesseract --list-langs 2>&1 | tail -n +2 | tr "\\n" " "'])
        return ('Speech recognition engine: ' +
                ((whisper + ' (whisper.cpp; model downloads on first use to '
                  '~/.local/share/veyrionos/models/ — tiny-q5_1 32MB EN/light, '
                  'base-q5_1 60MB Arabic candidate; tiny Arabic quality is poor)')
                 if whisper else 'not installed') +
                '\nOCR languages: ' + (tess or 'tesseract missing'))
    def record(self):
        self.tv.get_buffer().set_text('Recording 5 seconds… speak now')
        def job():
            run(['sh', '-c', 'timeout 6 pw-record --rate 16000 /tmp/veyrion-voice.wav '
                             '2>/dev/null || timeout 6 arecord -d 5 -f S16_LE -r 16000 '
                             '/tmp/veyrion-voice.wav'], 12)
            size = os.path.getsize('/tmp/veyrion-voice.wav') \
                if os.path.exists('/tmp/veyrion-voice.wav') else 0
            txt = f'Recorded /tmp/veyrion-voice.wav ({size} bytes).\n' + self.availability()
            GLib.idle_add(lambda: self.tv.get_buffer().set_text(txt))
        import threading; threading.Thread(target=job, daemon=True).start()
    def ocr(self):
        def job():
            run(['sh', '-c', 'grim /tmp/veyrion-ocr.png'], 10)
            txt = run(['tesseract', '/tmp/veyrion-ocr.png', 'stdout', '-l', 'ara+eng'], 60)
            GLib.idle_add(lambda: self.tv.get_buffer().set_text(
                'OCR result:\n' + (txt or '(no text found)')))
        import threading; threading.Thread(target=job, daemon=True).start()

# ---------------- Battery saver ----------------
class Battery(App):
    title = 'Battery Saver'; w = 560
    def build(self, box):
        self.info = Gtk.Label(label=self.status()); self.info.set_wrap(True)
        box.append(self.info)
        b1 = Gtk.Button(label=tr('saver_on'))
        b1.connect('clicked', lambda *_: self.set_saver(True))
        b2 = Gtk.Button(label=tr('saver_off'))
        b2.connect('clicked', lambda *_: self.set_saver(False))
        self.row(box, b1, b2)
        box.append(Gtk.Label(label='Saver: brightness 40%, CPU powersave governor '
            '(where permitted), animations off flag for Veyrion apps.'))
    def status(self):
        parts = []
        for bat in sorted(glob.glob('/sys/class/power_supply/BAT*')):
            try:
                parts.append(f"{os.path.basename(bat)}: " +
                             open(bat + '/capacity').read().strip() + '% ' +
                             open(bat + '/status').read().strip())
            except Exception: pass
        gov = run(['sh', '-c', 'cat /sys/devices/system/cpu/cpu0/cpufreq/scaling_governor 2>/dev/null'])
        flag = os.path.exists(HOME + '/.config/veyrion/battery-saver')
        return ('\n'.join(parts) if parts else 'No battery (AC / virtual machine)') + \
               f'\nCPU governor: {gov or "unknown"}\nSaver: {"ON" if flag else "off"}'
    def set_saver(self, on):
        os.makedirs(HOME + '/.config/veyrion', exist_ok=True)
        flag = HOME + '/.config/veyrion/battery-saver'
        if on:
            open(flag, 'w').write('1')
            run(['brightnessctl', 'set', '40%'], 5)
            run(['sh', '-c', 'doas sh -c "for g in /sys/devices/system/cpu/cpu*/cpufreq/'
                             'scaling_governor; do echo powersave > $g; done" 2>/dev/null'], 8)
        else:
            try: os.unlink(flag)
            except Exception: pass
            run(['brightnessctl', 'set', '80%'], 5)
            run(['sh', '-c', 'doas sh -c "for g in /sys/devices/system/cpu/cpu*/cpufreq/'
                             'scaling_governor; do echo schedutil > $g 2>/dev/null || '
                             'echo ondemand > $g; done" 2>/dev/null'], 8)
        self.info.set_label(self.status())

# ---------------- Snapshots ----------------
SNAP_DIR = HOME + '/Snapshots'
class Snapshots(App):
    title = 'System Snapshots'
    def build(self, box):
        self.tv = self.textview(box, self.listing())
        b1 = Gtk.Button(label=tr('snap_now'))
        b1.connect('clicked', lambda *_: self.create())
        b2 = Gtk.Button(label=tr('restore') + ' latest')
        b2.connect('clicked', lambda *_: self.restore())
        self.row(box, b1, b2)
        box.append(Gtk.Label(label='Snapshots copy your settings and documents '
            '(hardlinked where possible). vpkg takes one automatically before '
            'system updates. Full A/B system-image rollback is not enabled yet.'))
    def listing(self):
        snaps = sorted(glob.glob(SNAP_DIR + '/*'))
        return 'Snapshots:\n' + ('\n'.join(snaps) if snaps else 'none yet')
    def create(self):
        stamp = time.strftime('%Y%m%d-%H%M%S')
        dest = f'{SNAP_DIR}/snapshot-{stamp}'
        def job():
            run(['sh', '-c', f'mkdir -p "{dest}" && '
                f'cp -al "$HOME/.config" "{dest}/config" 2>/dev/null; '
                f'rsync -a "$HOME/Documents/" "{dest}/Documents/" 2>/dev/null; '
                f'echo done'], 120)
            GLib.idle_add(lambda: self.tv.get_buffer().set_text(self.listing()))
        import threading; threading.Thread(target=job, daemon=True).start()
        self.tv.get_buffer().set_text('Creating snapshot…')
    def restore(self):
        snaps = sorted(glob.glob(SNAP_DIR + '/*'))
        if not snaps:
            self.tv.get_buffer().set_text('No snapshot to restore'); return
        latest = snaps[-1]
        run(['sh', '-c', f'rsync -a "{latest}/Documents/" "$HOME/Documents/" 2>/dev/null; echo ok'], 60)
        self.tv.get_buffer().set_text(f'Restored documents from {latest}\n' + self.listing())

# ---------------- Shared Layer measurement ----------------
class Shared(App):
    title = 'Shared Layer Report'
    def build(self, box):
        self.tv = self.textview(box, 'Press measure to scan /usr/lib and '
            '/usr/share for byte-identical duplicate files.')
        b = Gtk.Button(label=tr('scan'))
        b.connect('clicked', lambda *_: self.scan())
        self.row(box, b)
    def scan(self):
        self.tv.get_buffer().set_text('Scanning…')
        def job():
            by_hash = {}; total = 0; files = 0
            for base in ('/usr/lib', '/usr/share'):
                for root, _dirs, names in os.walk(base):
                    for n in names:
                        p = os.path.join(root, n)
                        try:
                            if os.path.islink(p): continue
                            size = os.path.getsize(p)
                            if size < 65536: continue
                            h = hashlib.sha256()
                            with open(p, 'rb') as f:
                                for chunk in iter(lambda: f.read(1 << 20), b''):
                                    h.update(chunk)
                            by_hash.setdefault(h.hexdigest(), []).append((p, size))
                            total += size; files += 1
                        except Exception: continue
            dup_bytes = 0; dup_files = 0; examples = []
            for paths in by_hash.values():
                if len(paths) > 1:
                    dup_files += len(paths) - 1
                    dup_bytes += paths[0][1] * (len(paths) - 1)
                    if len(examples) < 12:
                        examples.append(f"{paths[0][1]//1024} KiB x{len(paths)}: " +
                                        ', '.join(p for p, _s in paths[:3]))
            txt = (f'Scanned {files} files >=64KiB, {total/1048576:.0f} MiB total.\n'
                   f'Duplicate copies: {dup_files} files, '
                   f'{dup_bytes/1048576:.1f} MiB reclaimable by dedup.\n\n' +
                   '\n'.join(examples))
            os.makedirs(HOME + '/.local/share/veyrion', exist_ok=True)
            open(HOME + '/.local/share/veyrion/shared-layer-report.txt', 'w').write(txt)
            GLib.idle_add(lambda: self.tv.get_buffer().set_text(txt))
        import threading; threading.Thread(target=job, daemon=True).start()

APPS = {'devices': Devices, 'notifications': Notifications, 'mission': Mission,
        'calendar': Calendar, 'share': Share, 'voice': Voice,
        'battery': Battery, 'snapshots': Snapshots, 'shared': Shared}
if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'devices'
    APPS[mode]().run([sys.argv[0]])
