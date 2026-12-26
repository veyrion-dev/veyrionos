#!/usr/bin/env python3
"""VeyrionOS v0.3 apps: installer, task manager, screenshot/recording,
clipboard history, backup, disk cleanup, indexed search.
Our own implementation; Arabic + English. Modes via argv[1]."""
import gi, os, sys, subprocess, time, json, shutil, glob, signal
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, GLib, Gdk

HOME = os.path.expanduser('~')
SHARE = '/usr/share/veyrionos'
LANG = os.environ.get('VEYRION_LANG', 'en')
RTL = LANG == 'ar'
T = {
 'en': dict(installer='Install VeyrionOS', welcome='Welcome to VeyrionOS',
   choose_disk='Choose where to install', dual='Install alongside Windows (recommended)',
   erase='Erase the whole disk and install', erase_warn='WARNING: everything on this disk will be deleted.',
   backup_remind='Please back up your important files before continuing.',
   user='Your name (username)', password='Password', encrypt='Encrypt my files (recommended)',
   install='Install now', back='Back', next='Next', done='Installation complete!',
   restart='Restart now', installing='Installing… please wait', summary='Ready to install',
   tasks='Task Manager', end_task='End task', refresh='Refresh',
   shot='Screenshot & Recording', shot_now='Take screenshot', rec_start='Start recording',
   rec_stop='Stop recording', clip='Clipboard History', clear='Clear history',
   backup='Backup', backup_now='Back up now', restore='Restore', dest='Backup folder',
   cleanup='Disk Cleanup', clean_now='Clean now', search='Indexed Search',
   search_ph='Search files instantly…', windows_found='Windows found on this disk',
   no_windows='No Windows found', free_space='free space', process='Process',
   memory='Memory', cpu='CPU', pid='PID'),
 'ar': dict(installer='تثبيت VeyrionOS', welcome='مرحبًا بك في VeyrionOS',
   choose_disk='اختر مكان التثبيت', dual='التثبيت بجانب ويندوز (موصى به)',
   erase='مسح القرص بالكامل والتثبيت', erase_warn='تحذير: سيتم حذف كل شيء على هذا القرص.',
   backup_remind='يرجى نسخ ملفاتك المهمة احتياطيًا قبل المتابعة.',
   user='اسمك (اسم المستخدم)', password='كلمة السر', encrypt='تشفير ملفاتي (موصى به)',
   install='ثبّت الآن', back='رجوع', next='التالي', done='اكتمل التثبيت!',
   restart='أعد التشغيل الآن', installing='جارٍ التثبيت… انتظر من فضلك', summary='جاهز للتثبيت',
   tasks='مدير المهام', end_task='إنهاء المهمة', refresh='تحديث',
   shot='لقطات الشاشة والتسجيل', shot_now='التقط صورة', rec_start='بدء التسجيل',
   rec_stop='إيقاف التسجيل', clip='سجل الحافظة', clear='مسح السجل',
   backup='النسخ الاحتياطي', backup_now='انسخ الآن', restore='استعادة', dest='مجلد النسخ الاحتياطي',
   cleanup='تنظيف القرص', clean_now='نظّف الآن', search='البحث المفهرس',
   search_ph='ابحث في الملفات فورًا…', windows_found='تم العثور على ويندوز على هذا القرص',
   no_windows='لم يتم العثور على ويندوز', free_space='مساحة حرة', process='العملية',
   memory='الذاكرة', cpu='المعالج', pid='الرقم'),
}
def tr(k): return T.get(LANG, T['en']).get(k, k)

CSS = b"""
window { font-family: "DejaVu Sans", "Noto Sans Arabic", sans-serif; }
.card { background: rgba(255,255,255,0.82); border-radius: 16px; padding: 18px;
  box-shadow: 0 12px 32px rgba(0,0,0,0.22); }
.title { font-size: 24px; font-weight: bold; }
.warn { color: #b91c1c; font-weight: bold; }
button { border-radius: 12px; padding: 9px 16px; }
entry { border-radius: 12px; padding: 9px; }
"""
def load_css():
    p = Gtk.CssProvider(); p.load_from_data(CSS)
    d = Gdk.Display.get_default()
    if d: Gtk.StyleContext.add_provider_for_display(d, p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

def icon(name, size=56):
    img = Gtk.Image.new_from_file(f'{SHARE}/icons/{name}.svg')
    img.set_pixel_size(size); return img

class App(Gtk.Application):
    title = 'VeyrionOS'; icon_name = 'veyrion'; w = 760; h = 560
    def do_activate(self):
        load_css()
        if RTL: Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
        win = Gtk.ApplicationWindow(application=self, title=self.title)
        win.set_default_size(self.w, self.h)
        self.build(win); win.present()
    def build(self, win): pass

# ---------------- disk detection (shared with engine tests) ----------------
def list_disks():
    """Return [{name,path,size,model,windows,free_gb,partitions}] via lsblk."""
    try:
        r = subprocess.run(['lsblk', '-J', '-b', '-o', 'NAME,SIZE,TYPE,MODEL,FSTYPE,LABEL,PARTTYPE'],
                           capture_output=True, text=True, timeout=10)
        data = json.loads(r.stdout)
    except Exception:
        return []
    disks = []
    for dev in data.get('blockdevices', []):
        if dev.get('type') != 'disk': continue
        if dev['name'].startswith(('loop', 'ram')): continue
        parts = dev.get('children', []) or []
        windows = any((p.get('fstype') in ('ntfs', 'vfat') and
                       (p.get('label') or '').upper().startswith(('WINDOWS', 'SYSTEM')))
                      or (p.get('parttype') or '').lower().startswith('ebd0a0a2')
                      for p in parts)
        used = sum(int(p.get('size') or 0) for p in parts)
        free = max(0, int(dev.get('size') or 0) - used)
        disks.append(dict(name=dev['name'], path='/dev/' + dev['name'],
                          size=int(dev.get('size') or 0), model=(dev.get('model') or '').strip(),
                          windows=windows, free_gb=round(free / 1e9, 1),
                          partitions=len(parts)))
    return disks

# ---------------- Installer ----------------
class Installer(App):
    title = 'Install VeyrionOS'; icon_name = 'installer'
    def build(self, win):
        self.win = win; self.disks = list_disks(); self.sel_disk = None
        self.mode = 'dual'; self.page = 0
        self.box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        self.box.set_margin_top(24); self.box.set_margin_start(28); self.box.set_margin_end(28)
        win.set_child(self.box); self.show_page(0)
    def clear(self):
        c = self.box.get_first_child()
        while c:
            n = c.get_next_sibling(); self.box.remove(c); c = n
    def nav(self, back=True, nxt=True, next_label=None, on_next=None):
        row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        row.set_margin_top(16)
        if back:
            b = Gtk.Button(label=tr('back'))
            b.connect('clicked', lambda *_: self.show_page(self.page - 1)); row.append(b)
        sp = Gtk.Box(); sp.set_hexpand(True); row.append(sp)
        if nxt:
            b = Gtk.Button(label=next_label or tr('next'))
            b.connect('clicked', lambda *_: (on_next or (lambda: self.show_page(self.page + 1)))())
            row.append(b)
        self.box.append(row)
    def show_page(self, p):
        self.page = p; self.clear()
        [self.p_welcome, self.p_disk, self.p_user, self.p_summary, self.p_progress][p]()
    def p_welcome(self):
        self.box.append(icon('veyrion', 96))
        t = Gtk.Label(label=tr('welcome')); t.add_css_class('title'); self.box.append(t)
        self.box.append(Gtk.Label(label=tr('backup_remind')))
        hw = Gtk.Label(label=self.hw_summary()); hw.set_wrap(True); self.box.append(hw)
        self.nav(back=False)
    def hw_summary(self):
        try:
            cpu = [l.split(':', 1)[1].strip() for l in open('/proc/cpuinfo')
                   if l.startswith('model name')][0]
        except Exception: cpu = 'CPU'
        try:
            mem = int([l.split()[1] for l in open('/proc/meminfo')
                       if l.startswith('MemTotal')][0]) // 1024
        except Exception: mem = 0
        return f'{cpu} · {mem} MB RAM'
    def p_disk(self):
        t = Gtk.Label(label=tr('choose_disk')); t.add_css_class('title'); self.box.append(t)
        if not self.disks:
            self.box.append(Gtk.Label(label='No disks found'))
        group = None
        for d in self.disks:
            gb = round(d['size'] / 1e9)
            label = f"{d['path']} · {gb} GB {d['model']} · " + \
                    (tr('windows_found') if d['windows'] else tr('no_windows')) + \
                    f" · {d['free_gb']} GB {tr('free_space')}"
            rb = Gtk.CheckButton(label=label)
            if group: rb.set_group(group)
            else: group = rb; rb.set_active(True); self.sel_disk = d
            rb.connect('toggled', lambda b, d=d: setattr(self, 'sel_disk', d) if b.get_active() else None)
            self.box.append(rb)
        self.dual_rb = Gtk.CheckButton(label=tr('dual')); self.dual_rb.set_active(True)
        self.erase_rb = Gtk.CheckButton(label=tr('erase')); self.erase_rb.set_group(self.dual_rb)
        self.warn = Gtk.Label(label=tr('erase_warn')); self.warn.add_css_class('warn')
        self.warn.set_visible(False)
        self.erase_rb.connect('toggled', lambda b: self.warn.set_visible(b.get_active()))
        self.box.append(self.dual_rb); self.box.append(self.erase_rb); self.box.append(self.warn)
        self.box.append(Gtk.Label(label=tr('backup_remind')))
        self.nav(on_next=self.disk_next)
    def disk_next(self):
        self.mode = 'erase' if self.erase_rb.get_active() else 'dual'
        self.show_page(2)
    def p_user(self):
        t = Gtk.Label(label=tr('user')); t.add_css_class('title'); self.box.append(t)
        self.user_e = Gtk.Entry(); self.user_e.set_text('ahmed'); self.box.append(self.user_e)
        self.box.append(Gtk.Label(label=tr('password')))
        self.pw_e = Gtk.Entry(); self.pw_e.set_visibility(False); self.box.append(self.pw_e)
        self.enc = Gtk.CheckButton(label=tr('encrypt')); self.enc.set_active(True)
        self.box.append(self.enc)
        self.box.append(Gtk.Label(label='Profile / الملف:'))
        self.daily_rb = Gtk.CheckButton(
            label='Daily — browser, media, utilities (lighter)')
        self.office_rb = Gtk.CheckButton(
            label='Office — Daily + LibreOffice + Thunderbird mail/calendar')
        self.office_rb.set_group(self.daily_rb); self.office_rb.set_active(True)
        self.box.append(self.daily_rb); self.box.append(self.office_rb)
        self.nav()
    def p_summary(self):
        t = Gtk.Label(label=tr('summary')); t.add_css_class('title'); self.box.append(t)
        d = self.sel_disk or {}
        txt = (f"{tr('dual') if self.mode == 'dual' else tr('erase')}\n"
               f"{d.get('path','?')} · {round(d.get('size',0)/1e9)} GB\n"
               f"{tr('user')}: {self.user_e.get_text()}\n"
               f"{tr('encrypt')}: {'✓' if self.enc.get_active() else '—'}\n"
               f"Profile: {'Daily' if self.daily_rb.get_active() else 'Office'}\n"
               f"{tr('backup_remind')}")
        lbl = Gtk.Label(label=txt); lbl.set_wrap(True); self.box.append(lbl)
        self.nav(next_label=tr('install'), on_next=lambda: self.show_page(4))
    def p_progress(self):
        t = Gtk.Label(label=tr('installing')); t.add_css_class('title'); self.box.append(t)
        self.bar = Gtk.ProgressBar(); self.bar.set_show_text(True); self.box.append(self.bar)
        self.log = Gtk.TextView(); self.log.set_editable(False); self.log.set_monospace(True)
        sc = Gtk.ScrolledWindow(); sc.set_child(self.log); sc.set_vexpand(True)
        self.box.append(sc)
        self.done_lbl = Gtk.Label(label=''); self.box.append(self.done_lbl)
        pw_file = '/tmp/.veyrion-install-pw'
        with open(pw_file, 'w') as f: f.write(self.pw_e.get_text() or 'veyrion')
        os.chmod(pw_file, 0o600)
        cmd = ['doas', '/usr/lib/veyrionos/veyrion-install-engine',
               '--disk', (self.sel_disk or {}).get('path', ''),
               '--mode', self.mode, '--user', self.user_e.get_text() or 'ahmed',
               '--password-file', pw_file,
               '--encrypt', '1' if self.enc.get_active() else '0',
               '--profile', 'daily' if self.daily_rb.get_active() else 'office']
        self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, text=True)
        GLib.io_add_watch(self.proc.stdout, GLib.IO_IN | GLib.IO_HUP, self.on_log)
        GLib.timeout_add(400, self.pulse)
    def pulse(self):
        if self.proc.poll() is None:
            self.bar.pulse(); return True
        self.bar.set_fraction(1.0)
        ok = self.proc.returncode == 0
        self.done_lbl.set_label(tr('done') if ok else f'Error (code {self.proc.returncode})')
        if ok:
            b = Gtk.Button(label=tr('restart'))
            b.connect('clicked', lambda *_: subprocess.Popen(['doas', 'reboot']))
            self.box.append(b)
        return False
    def on_log(self, src, cond):
        line = src.readline()
        if line:
            buf = self.log.get_buffer()
            buf.insert(buf.get_end_iter(), line)
            return True
        return False

# ---------------- Task Manager ----------------
class TaskManager(App):
    title = 'Task Manager'; icon_name = 'taskmanager'
    def build(self, win):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(14); box.set_margin_start(16); box.set_margin_end(16)
        self.info = Gtk.Label(label=''); box.append(self.info)
        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        r = Gtk.Button(label=tr('refresh')); r.connect('clicked', lambda *_: self.refresh())
        head.append(r); box.append(head)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        sc = Gtk.ScrolledWindow(); sc.set_child(self.list); sc.set_vexpand(True)
        box.append(sc); win.set_child(box); self.refresh()
        GLib.timeout_add_seconds(3, lambda: (self.refresh(), True)[1])
    def procs(self):
        out = []
        for p in glob.glob('/proc/[0-9]*'):
            try:
                name = open(p + '/comm').read().strip()
                stat = open(p + '/stat').read().split()
                rss = int(open(p + '/statm').read().split()[1]) * 4096
                out.append((int(p.split('/')[-1]), name, rss,
                            int(stat[13]) + int(stat[14])))
            except Exception: continue
        return sorted(out, key=lambda x: -x[2])[:40]
    def refresh(self):
        try:
            mem = {l.split(':')[0]: int(l.split()[1]) for l in open('/proc/meminfo')
                   if ':' in l}
            used = (mem['MemTotal'] - mem.get('MemAvailable', 0)) // 1024
            total = mem['MemTotal'] // 1024
            load = open('/proc/loadavg').read().split()[0]
            self.info.set_label(f"{tr('memory')}: {used} / {total} MB · {tr('cpu')} load: {load}")
        except Exception: pass
        c = self.list.get_first_child()
        while c:
            n = c.get_next_sibling(); self.list.remove(c); c = n
        for pid, name, rss, _cpu in self.procs():
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            lbl = Gtk.Label(label=f'{name}  ({tr("pid")} {pid})  {rss // 1048576} MB')
            lbl.set_hexpand(True); lbl.set_halign(Gtk.Align.START); row.append(lbl)
            b = Gtk.Button(label=tr('end_task'))
            b.connect('clicked', lambda _b, p=pid: (os.kill(p, signal.SIGTERM)
                        if p != os.getpid() else None, self.refresh()))
            row.append(b); self.list.append(row)

# ---------------- Screenshot & recording ----------------
class Screenshot(App):
    title = 'Screenshot & Recording'; icon_name = 'screenshot'; w = 520; h = 420
    def build(self, win):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(20); box.set_margin_start(24); box.set_margin_end(24)
        box.append(icon('screenshot', 72))
        self.status = Gtk.Label(label='~/Pictures'); box.append(self.status)
        b = Gtk.Button(label=tr('shot_now')); b.connect('clicked', lambda *_: self.shot())
        box.append(b)
        self.rec_btn = Gtk.Button(label=tr('rec_start'))
        self.rec_btn.connect('clicked', lambda *_: self.toggle_rec()); box.append(self.rec_btn)
        self.rec = None; win.set_child(box)
    def shot(self):
        os.makedirs(HOME + '/Pictures', exist_ok=True)
        path = f"{HOME}/Pictures/screenshot-{time.strftime('%Y%m%d-%H%M%S')}.png"
        def later():
            r = subprocess.run(['grim', path], capture_output=True, text=True)
            self.status.set_label(path if r.returncode == 0 else r.stderr[:120])
            return False
        self.status.set_label('…'); GLib.timeout_add(600, later)
    def toggle_rec(self):
        if self.rec and self.rec.poll() is None:
            self.rec.send_signal(signal.SIGINT); self.rec = None
            self.rec_btn.set_label(tr('rec_start')); self.status.set_label('~/Videos')
            return
        os.makedirs(HOME + '/Videos', exist_ok=True)
        path = f"{HOME}/Videos/recording-{time.strftime('%Y%m%d-%H%M%S')}.mp4"
        self.rec = subprocess.Popen(['wf-recorder', '-f', path],
                                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.rec_btn.set_label(tr('rec_stop')); self.status.set_label(path)

# ---------------- Clipboard history ----------------
CLIP_FILE = HOME + '/.local/share/veyrion/clipboard.json'
def clip_load():
    try: return json.load(open(CLIP_FILE))
    except Exception: return []
def clip_save(items):
    os.makedirs(os.path.dirname(CLIP_FILE), exist_ok=True)
    json.dump(items[:50], open(CLIP_FILE, 'w'))
class Clipboard(App):
    title = 'Clipboard History'; icon_name = 'clipboard'; w = 560; h = 520
    def build(self, win):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(14); box.set_margin_start(16); box.set_margin_end(16)
        b = Gtk.Button(label=tr('clear'))
        b.connect('clicked', lambda *_: (clip_save([]), self.refresh())); box.append(b)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        sc = Gtk.ScrolledWindow(); sc.set_child(self.list); sc.set_vexpand(True)
        box.append(sc); win.set_child(box); self.refresh()
    def refresh(self):
        c = self.list.get_first_child()
        while c:
            n = c.get_next_sibling(); self.list.remove(c); c = n
        for item in clip_load():
            b = Gtk.Button(label=item[:90].replace('\n', ' '))
            b.set_halign(Gtk.Align.START)
            b.connect('clicked', lambda _b, t=item: subprocess.Popen(
                ['wl-copy'], stdin=subprocess.PIPE).communicate(t.encode()))
            self.list.append(b)

# ---------------- Backup ----------------
BACKUP_DIRS = ['Documents', 'Desktop', 'Pictures']
class Backup(App):
    title = 'Backup'; icon_name = 'backup'
    def build(self, win):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_margin_top(18); box.set_margin_start(22); box.set_margin_end(22)
        box.append(icon('backup', 72))
        box.append(Gtk.Label(label=tr('dest')))
        self.dest = Gtk.Entry()
        cfg = HOME + '/.config/veyrion/backup-dest'
        self.dest.set_text(open(cfg).read().strip() if os.path.isfile(cfg)
                           else HOME + '/Backups')
        box.append(self.dest)
        self.status = Gtk.Label(label=''); self.status.set_wrap(True); box.append(self.status)
        b = Gtk.Button(label=tr('backup_now')); b.connect('clicked', lambda *_: self.run_backup())
        box.append(b)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        sc = Gtk.ScrolledWindow(); sc.set_child(self.list); sc.set_vexpand(True)
        box.append(sc); win.set_child(box); self.refresh()
    def snapshots(self):
        d = self.dest.get_text()
        return sorted(glob.glob(d + '/veyrion-backup-*'), reverse=True) \
            if os.path.isdir(d) else []
    def refresh(self):
        c = self.list.get_first_child()
        while c:
            n = c.get_next_sibling(); self.list.remove(c); c = n
        for snap in self.snapshots():
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            lbl = Gtk.Label(label=os.path.basename(snap)); lbl.set_hexpand(True)
            lbl.set_halign(Gtk.Align.START); row.append(lbl)
            b = Gtk.Button(label=tr('restore'))
            b.connect('clicked', lambda _b, s=snap: self.restore(s)); row.append(b)
            self.list.append(row)
    def run_backup(self):
        dest = self.dest.get_text()
        os.makedirs(os.path.dirname(HOME + '/.config/veyrion/backup-dest'), exist_ok=True)
        open(HOME + '/.config/veyrion/backup-dest', 'w').write(dest)
        snap = f"{dest}/veyrion-backup-{time.strftime('%Y%m%d-%H%M%S')}"
        os.makedirs(snap, exist_ok=True)
        srcs = [f'{HOME}/{d}/' for d in BACKUP_DIRS if os.path.isdir(f'{HOME}/{d}')]
        self.status.set_label('…')
        def work():
            for s in srcs:
                subprocess.run(['rsync', '-a', s, snap + '/' + os.path.basename(s.rstrip('/')) + '/'],
                               capture_output=True)
            GLib.idle_add(lambda: (self.status.set_label('✓ ' + snap), self.refresh(), False)[2])
        import threading; threading.Thread(target=work, daemon=True).start()
    def restore(self, snap):
        for d in BACKUP_DIRS:
            src = f'{snap}/{d}/'
            if os.path.isdir(src):
                subprocess.run(['rsync', '-a', src, f'{HOME}/{d}/'], capture_output=True)
        self.status.set_label('✓ ' + snap)

# ---------------- Disk cleanup ----------------
CLEAN_PATHS = ['.cache', '.local/share/Trash', '.local/share/veyrion/clipboard.json']
def dir_size(path):
    total = 0
    for root, _dirs, files in os.walk(path):
        for f in files:
            try: total += os.path.getsize(os.path.join(root, f))
            except OSError: pass
    return total
class Cleanup(App):
    title = 'Disk Cleanup'; icon_name = 'cleanup'; w = 560; h = 460
    def build(self, win):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_margin_top(18); box.set_margin_start(22); box.set_margin_end(22)
        box.append(icon('cleanup', 72))
        self.info = Gtk.Label(label=''); self.info.set_wrap(True); box.append(self.info)
        b = Gtk.Button(label=tr('clean_now')); b.connect('clicked', lambda *_: self.clean())
        box.append(b); win.set_child(box); self.refresh()
    def refresh(self):
        lines = []
        for rel in CLEAN_PATHS:
            p = os.path.join(HOME, rel)
            sz = dir_size(p) if os.path.isdir(p) else \
                (os.path.getsize(p) if os.path.isfile(p) else 0)
            lines.append(f'{rel}: {sz / 1048576:.1f} MB')
        try:
            st = shutil.disk_usage(HOME)
            lines.append(f"Disk free: {st.free / 1e9:.1f} GB / {st.total / 1e9:.1f} GB")
        except Exception: pass
        self.info.set_label('\n'.join(lines))
    def clean(self):
        for rel in CLEAN_PATHS:
            p = os.path.join(HOME, rel)
            if os.path.isdir(p): shutil.rmtree(p, ignore_errors=True)
            elif os.path.isfile(p): os.unlink(p)
        # old temp files owned by us
        for f in glob.glob('/tmp/*'):
            try:
                if os.path.isfile(f) and time.time() - os.path.getmtime(f) > 86400:
                    os.unlink(f)
            except OSError: pass
        self.refresh()

# ---------------- Indexed search ----------------
INDEX_FILE = HOME + '/.cache/veyrion/index.json'
def build_index():
    items = []
    for root, dirs, files in os.walk(HOME):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for f in files:
            items.append(os.path.join(root, f))
            if len(items) >= 20000: break
    os.makedirs(os.path.dirname(INDEX_FILE), exist_ok=True)
    json.dump(items, open(INDEX_FILE, 'w'))
    return items
class Search(App):
    title = 'Indexed Search'; icon_name = 'search'
    def build(self, win):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(14); box.set_margin_start(16); box.set_margin_end(16)
        self.entry = Gtk.SearchEntry(); self.entry.set_placeholder_text(tr('search_ph'))
        self.entry.connect('search-changed', lambda *_: self.query()); box.append(self.entry)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        sc = Gtk.ScrolledWindow(); sc.set_child(self.list); sc.set_vexpand(True)
        box.append(sc); win.set_child(box)
        self.items = build_index(); self.query()
    def query(self):
        q = self.entry.get_text().lower()
        c = self.list.get_first_child()
        while c:
            n = c.get_next_sibling(); self.list.remove(c); c = n
        hits = [p for p in self.items if q in os.path.basename(p).lower()][:40] if q \
            else self.items[:40]
        for p in hits:
            b = Gtk.Button(label=p); b.set_halign(Gtk.Align.START)
            b.connect('clicked', lambda _b, p=p: subprocess.Popen(
                ['veyrion-files', os.path.dirname(p)]))
            self.list.append(b)

APPS = {'installer': Installer, 'taskmanager': TaskManager,
        'screenshot': Screenshot, 'clipboard': Clipboard, 'backup': Backup,
        'cleanup': Cleanup, 'search': Search}
if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'taskmanager'
    APPS[mode]().run([sys.argv[0]])
