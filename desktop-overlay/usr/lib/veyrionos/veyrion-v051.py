#!/usr/bin/env python3
"""VeyrionOS v0.5.1 desktop-gap apps: shortcuts, wallpapers,
night light, assistant, backup schedule, clearer permissions."""
import gi, os, sys, subprocess, glob, json, time, re
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, GLib

HOME = os.path.expanduser('~')
SHARE = '/usr/share/veyrionos'
CFG = HOME + '/.config/veyrion'
LANG = os.environ.get('VEYRION_LANG', 'en'); RTL = LANG == 'ar'

def spawn(cmd):
    subprocess.Popen(cmd, shell=isinstance(cmd, str),
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
def run(cmd, timeout=15):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip()
    except Exception as e:
        return str(e)
def cfg_read(name, default=''):
    try: return open(f'{CFG}/{name}').read().strip()
    except Exception: return default
def cfg_write(name, value):
    os.makedirs(CFG, exist_ok=True); open(f'{CFG}/{name}', 'w').write(str(value))

class App(Gtk.Application):
    title = 'VeyrionOS'; w = 680; h = 560
    def do_activate(self):
        if RTL: Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
        win = Gtk.ApplicationWindow(application=self, title=self.title)
        win.set_default_size(self.w, self.h)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        box.set_margin_top(18); box.set_margin_start(22); box.set_margin_end(22)
        box.set_margin_bottom(18)
        win.set_child(box); self.build(box); win.present()
    def build(self, box): pass
    def row(self, box, *widgets):
        r = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
        for w in widgets: r.append(w)
        box.append(r); return r
    def textview(self, box, text):
        tv = Gtk.TextView(); tv.set_editable(False); tv.set_wrap_mode(Gtk.WrapMode.WORD)
        tv.get_buffer().set_text(text)
        sc = Gtk.ScrolledWindow(); sc.set_child(tv); sc.set_vexpand(True)
        box.append(sc); return tv

RC_USER = HOME + '/.config/labwc/rc.xml'
RC_SYS = '/etc/xdg/labwc/rc.xml'
class Shortcuts(App):
    title = 'Keyboard Shortcuts / اختصارات لوحة المفاتيح'
    def build(self, box):
        box.append(Gtk.Label(label='Edit the key (e.g. W-e, A-Tab, Print), then Save. '
            'W = Super. Applies at next login.' if not RTL else
            'عدّل المفتاح (مثل W-e) ثم احفظ. W تعني Super. يطبق عند الدخول التالي.'))
        self.entries = []
        src = RC_USER if os.path.isfile(RC_USER) else RC_SYS
        self.xml = open(src).read() if os.path.isfile(src) else ''
        grid = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        for key, action, _cmd in re.findall(r'keybind key="([^"]+)".*?action name="([^"]+)"(?: command="([^"]*)")?', self.xml):
            e = Gtk.Entry(); e.set_text(key); e.set_size_request(140, -1)
            lbl = Gtk.Label(label=action); lbl.set_hexpand(True)
            lbl.set_halign(Gtk.Align.START)
            self.row(grid, e, lbl); self.entries.append((key, e))
        sc = Gtk.ScrolledWindow(); sc.set_child(grid); sc.set_vexpand(True)
        box.append(sc)
        self.status = Gtk.Label(label=''); box.append(self.status)
        save = Gtk.Button(label='Save / حفظ')
        save.connect('clicked', lambda *_: self.save()); box.append(save)
    def save(self):
        xml = self.xml
        for old, e in self.entries:
            new = e.get_text().strip()
            if new and new != old:
                xml = xml.replace(f'keybind key="{old}"', f'keybind key="{new}"', 1)
        os.makedirs(os.path.dirname(RC_USER), exist_ok=True)
        open(RC_USER, 'w').write(xml)
        self.status.set_label('✓ Saved to ~/.config/labwc/rc.xml — applies at next login')

class Wallpapers(App):
    title = 'Wallpapers / الخلفيات'
    def build(self, box):
        box.append(Gtk.Label(label='Choose a wallpaper — 4K designs, preview, applies instantly.' if not RTL else 'اختر خلفية 4K — معاينة وتطبيق فوري محفوظ.'))
        self.status = Gtk.Label(label='Current: ' + (cfg_read('wallpaper') or 'default'))
        grid = Gtk.FlowBox(); grid.set_max_children_per_line(3)
        grid.set_selection_mode(Gtk.SelectionMode.NONE)
        files = sorted(glob.glob(SHARE + '/wallpapers/*.svg')) + [SHARE + '/wallpaper.svg']
        for f in files:
            b = Gtk.Button(); vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            pic = Gtk.Picture.new_for_filename(f); pic.set_size_request(180, 110)
            pic.set_content_fit(Gtk.ContentFit.COVER); vb.append(pic)
            vb.append(Gtk.Label(label=os.path.basename(f))); b.set_child(vb)
            b.connect('clicked', lambda _b, p=f: self.choose(p))
            grid.append(b)
        sc = Gtk.ScrolledWindow(); sc.set_child(grid); sc.set_vexpand(True)
        box.append(sc); box.append(self.status)
    def choose(self, path):
        cfg_write('wallpaper', path)
        self.status.set_label('✓ ' + os.path.basename(path))
        spawn('notify-send VeyrionOS "Wallpaper applied"')

class NightLight(App):
    title = 'Night Light / الإضاءة الليلية'; w = 520; h = 460
    def build(self, box):
        box.append(Gtk.Label(label='Warm overlay + optional scheduled dark mode '
            '(19:00–07:00).' if not RTL else 'طبقة دافئة ووضع ليلي مجدول اختياري.'))
        self.status = Gtk.Label(label='')
        for label, value in [('Off / إيقاف', 'off'), ('On now / تشغيل الآن', 'on'),
                             ('Schedule 19:00–07:00 / مجدول', 'schedule')]:
            b = Gtk.Button(label=label)
            b.connect('clicked', lambda _b, v=value: self.set_mode(v)); box.append(b)
        cb = Gtk.CheckButton(label='Scheduled dark mode / وضع ليلي مجدول')
        cb.set_active(cfg_read('dark-schedule') == 'on')
        cb.connect('toggled', lambda b: cfg_write('dark-schedule',
                     'on' if b.get_active() else 'off'))
        box.append(cb)
        hc = Gtk.CheckButton(label='Hot corners / الزوايا الساخنة')
        hc.set_active(cfg_read('hot-corners', 'on') != 'off')
        hc.connect('toggled', lambda b: cfg_write('hot-corners',
                     'on' if b.get_active() else 'off'))
        box.append(hc); box.append(self.status); self.refresh()
    def set_mode(self, v):
        cfg_write('night-light', v); self.refresh()
        spawn('notify-send VeyrionOS "Night light: ' + v + '"')
    def refresh(self):
        self.status.set_label('Night light: ' + (cfg_read('night-light') or 'off'))

COMMANDS = [
    (['files', 'ملفات', 'الملفات'], 'veyrion-files', 'Files'),
    (['terminal', 'طرفية', 'الطرفية'], 'foot', 'Terminal'),
    (['settings', 'إعدادات', 'الإعدادات'], 'veyrion-settings', 'Settings'),
    (['browser', 'firefox', 'متصفح', 'المتصفح'], 'firefox', 'Firefox'),
    (['store', 'متجر', 'المتجر'], 'veyrion-store', 'Store'),
    (['editor', 'محرر', 'المحرر'], 'veyrion-editor', 'Editor'),
    (['mail', 'بريد', 'البريد'], 'thunderbird', 'Mail'),
    (['office', 'أوفيس', 'مكتب'], 'libreoffice', 'Office'),
    (['calendar', 'تقويم', 'التقويم'], 'veyrion-calendar', 'Calendar'),
    (['calculator', 'حاسبة', 'الحاسبة'], 'veyrion-calculator', 'Calculator'),
    (['screenshot', 'لقطة', 'تصوير'], 'veyrion-screenshot', 'Screenshot'),
    (['lock', 'قفل', 'اقفل'], 'veyrion-lock', 'Lock'),
    (['wallpaper', 'خلفية', 'الخلفيات'], 'veyrion-wallpapers', 'Wallpapers'),
    (['shortcuts', 'اختصارات'], 'veyrion-shortcuts', 'Shortcuts'),
    (['backup', 'نسخ', 'احتياطي'], 'veyrion-backup', 'Backup'),
    (['task', 'مهام', 'المهام'], 'veyrion-taskmanager', 'Task Manager'),
]
def assistant_act(text):
    t = text.lower().strip()
    for keys, cmd, name in COMMANDS:
        if any(k in t for k in keys):
            spawn(cmd); return f'Opening {name} / جارٍ فتح {name}'
    if t:
        spawn('veyrion-search')
        return 'Searching: ' + text
    return 'Type a command / اكتب أمرًا'

class Assistant(App):
    title = 'Assistant / المساعد'; w = 560; h = 500
    def build(self, box):
        box.append(Gtk.Label(label='Local assistant (not Siri): type or speak '
            '“open files”, «افتح الملفات», “lock”, «اقفل»…' if not RTL else
            'مساعد محلي (ليس Siri): اكتب أو قل «افتح الملفات» أو “open files”.'))
        self.entry = Gtk.Entry()
        self.entry.set_placeholder_text('open files / افتح الملفات')
        self.entry.connect('activate', lambda *_: self.go())
        box.append(self.entry)
        self.status = Gtk.Label(label=''); self.status.set_wrap(True)
        go = Gtk.Button(label='Go / تنفيذ'); go.connect('clicked', lambda *_: self.go())
        mic = Gtk.Button(label='🎙 Voice / صوت')
        mic.connect('clicked', lambda *_: self.voice())
        self.row(box, go, mic); box.append(self.status)
        box.append(Gtk.Label(label='Commands: files, terminal, settings, browser, '
            'store, editor, mail, office, calendar, calculator, screenshot, '
            'lock, wallpaper, shortcuts, backup, tasks — Arabic works too.'))
    def go(self):
        self.status.set_label(assistant_act(self.entry.get_text()))
    def voice(self):
        self.status.set_label('Recording 4s… / جارٍ التسجيل')
        def work():
            wav = '/tmp/veyrion-assistant.wav'
            run(['sh', '-c', f'arecord -q -d 4 -f cd {wav} 2>/dev/null || '
                 f'pw-record --rate 16000 {wav} & sleep 4; pkill pw-record'], 15)
            model = HOME + '/.local/share/veyrion/whisper-model.bin'
            if os.path.isfile(model) and os.path.isfile(wav):
                out = run(['whisper-cli', '-m', model, '-f', wav, '-nt'], 120)
                text = out.strip().splitlines()[-1] if out.strip() else ''
                GLib.idle_add(lambda: (self.entry.set_text(text), self.go(), False)[2])
            else:
                GLib.idle_add(lambda: (self.status.set_label(
                    'Voice model not downloaded yet; typing works. '
                    'النموذج الصوتي غير منزّل بعد؛ الكتابة تعمل.'), False)[1])
        import threading; threading.Thread(target=work, daemon=True).start()

class BackupSchedule(App):
    title = 'Scheduled Backup / النسخ الاحتياطي المجدول'; w = 560; h = 480
    def build(self, box):
        box.append(Gtk.Label(label='Automatic backup of Documents/Desktop/Pictures '
            'at login when due.' if not RTL else 'نسخ تلقائي عند الدخول عند الاستحقاق.'))
        self.dest = Gtk.Entry()
        self.dest.set_text(cfg_read('backup-dest') or HOME + '/Backups')
        box.append(Gtk.Label(label='Destination / الوجهة')); box.append(self.dest)
        self.freq = cfg_read('backup-freq', 'daily')
        for label, value in [('Off / إيقاف', 'off'), ('Daily / يومي', 'daily'),
                             ('Weekly / أسبوعي', 'weekly')]:
            b = Gtk.Button(label=label)
            b.connect('clicked', lambda _b, v=value: self.set_freq(v)); box.append(b)
        now = Gtk.Button(label='Back up now / انسخ الآن')
        now.connect('clicked', lambda *_: spawn('veyrion-backup')); box.append(now)
        self.status = Gtk.Label(label=''); self.status.set_wrap(True)
        box.append(self.status); self.refresh()
    def set_freq(self, v):
        self.freq = v
        cfg_write('backup-freq', v); cfg_write('backup-dest', self.dest.get_text())
        self.refresh()
    def refresh(self):
        last = HOME + '/.cache/veyrion-last-backup'
        when = 'never'
        try: when = time.strftime('%Y-%m-%d %H:%M', time.localtime(int(open(last).read())))
        except Exception: pass
        self.status.set_label(f'Schedule: {self.freq}\nLast backup: {when}\n'
                              f'Destination: {self.dest.get_text()}')

PERM_INFO = [
    ('camera', 'Camera / الكاميرا', 'Video devices /dev/video*'),
    ('microphone', 'Microphone / الميكروفون', 'Audio capture devices'),
    ('location', 'Location / الموقع', 'Geolocation data'),
    ('home', 'Home files / ملفات المنزل', 'Your Documents and files'),
    ('network', 'Network / الشبكة', 'Internet and LAN access'),
]
class PermissionsClear(App):
    title = 'Permissions / الأذونات'
    def build(self, box):
        box.append(Gtk.Label(label='Store apps run sandboxed (bubblewrap). '
            'Everything is denied unless you allow it here.' if not RTL else
            'تطبيقات المتجر معزولة. كل شيء ممنوع إلا إذا سمحت هنا.'))
        pf = CFG + '/permissions.json'
        try: self.perms = json.load(open(pf))
        except Exception: self.perms = {}
        for key, label, desc in PERM_INFO:
            sw = Gtk.Switch(); sw.set_active(bool(self.perms.get(key)))
            sw.connect('state-set', self.toggle, key)
            lbl = Gtk.Label(label=f'{label}\n{desc}'); lbl.set_hexpand(True)
            lbl.set_halign(Gtk.Align.START)
            self.row(box, lbl, sw)
        test = Gtk.Button(label='Test denial / اختبار المنع')
        test.connect('clicked', lambda *_: self.tv.get_buffer().set_text(
            run(['veyrion-sandbox', 'test'], 30)))
        box.append(test); self.tv = self.textview(box, '')
    def toggle(self, sw, state, key):
        self.perms[key] = bool(state)
        os.makedirs(CFG, exist_ok=True)
        json.dump(self.perms, open(CFG + '/permissions.json', 'w'), indent=1)
        return False


THEME_LIST = [
    ('glass-light', 'Veyrion Glass Light', 'aurora-4k.svg', '#0ea5e9'),
    ('glass-dark', 'Veyrion Glass Dark', 'midnight-4k.svg', '#312e81'),
    ('midnight', 'Midnight', 'midnight-4k.svg', '#1e3a8a'),
    ('desert-gold', 'Desert Gold', 'desert-gold-4k.svg', '#b45309'),
    ('emerald', 'Emerald', 'emerald-4k.svg', '#059669'),
    ('rose', 'Rose', 'rose-4k.svg', '#db2777'),
]
class Themes(App):
    title = 'Themes / الثيمات'
    def build(self, box):
        box.append(Gtk.Label(label='Full themes: menu bar, Dock, dialogs, accent '
            'and default wallpaper. Applies instantly and is saved.' if not RTL else
            'ثيمات كاملة: الشريط والDock والحوارات والتمييز والخلفية. تطبق فورًا وتحفظ.'))
        grid = Gtk.FlowBox(); grid.set_max_children_per_line(3)
        grid.set_selection_mode(Gtk.SelectionMode.NONE)
        for key, name, wp, color in THEME_LIST:
            b = Gtk.Button(); vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            pic = Gtk.Picture.new_for_filename(f'{SHARE}/wallpapers/{wp}')
            pic.set_size_request(190, 110); pic.set_content_fit(Gtk.ContentFit.COVER)
            vb.append(pic); vb.append(Gtk.Label(label=name)); b.set_child(vb)
            b.connect('clicked', lambda _b, k=key, w=wp: self.choose(k, w))
            grid.append(b)
        sc = Gtk.ScrolledWindow(); sc.set_child(grid); sc.set_vexpand(True)
        box.append(sc)
        self.status = Gtk.Label(label='Current: ' + (cfg_read('theme') or 'glass-dark'))
        box.append(self.status)
    def choose(self, key, wp):
        cfg_write('theme', key)
        cfg_write('wallpaper', f'{SHARE}/wallpapers/{wp}')
        self.status.set_label('✓ ' + key)
        spawn('notify-send VeyrionOS "Theme: ' + key + '"')

MODES = {'shortcuts': Shortcuts, 'wallpapers': Wallpapers,
         'nightlight': NightLight, 'assistant': Assistant,
         'backup-schedule': BackupSchedule, 'permissions': PermissionsClear,
         'themes': Themes}
if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'assistant':
        print(assistant_act(' '.join(sys.argv[2:]))); sys.exit(0)
    mode = sys.argv[1] if len(sys.argv) > 1 else 'assistant'
    MODES[mode]().run([sys.argv[0]])
