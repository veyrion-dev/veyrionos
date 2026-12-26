#!/usr/bin/env python3
"""VeyrionOS v0.5 apps: mature Store (catalog, screenshots, ratings,
source badges, incremental size, duplicate warning, app updates),
Permissions (bubblewrap sandbox profiles), Updates (A/B delta status),
Secure Boot status, first-login forced password change, Mission
Control with workspace preview thumbnail. Arabic + English."""
import gi, os, sys, subprocess, json, glob
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gdk, GLib

HOME = os.path.expanduser('~')
LANG = os.environ.get('VEYRION_LANG', 'en')
RTL = LANG == 'ar'
T = {
 'en': dict(store='Veyrion Store', install='Install', updates='App updates',
   perms='Permissions & Sandbox', updates_sys='System Updates (A/B)',
   secure='Secure Boot', first='Change your password',
   mission='Mission Control', search='Search apps…'),
 'ar': dict(store='متجر Veyrion', install='تثبيت', updates='تحديثات التطبيقات',
   perms='الأذونات والعزل', updates_sys='تحديثات النظام (A/B)',
   secure='الإقلاع الآمن', first='غيّر كلمة السر',
   mission='التحكم بالمهمات', search='ابحث عن تطبيق…'),
}
def tr(k): return T.get(LANG, T['en']).get(k, k)
CSS = b"""
window { font-family: "DejaVu Sans", "Noto Sans Arabic", sans-serif; }
.card { background: rgba(255,255,255,0.85); border-radius: 16px; padding: 14px;
  box-shadow: 0 10px 28px rgba(0,0,0,0.20); }
.title { font-size: 24px; font-weight: bold; }
.badge { background: #3457d5; color: white; border-radius: 8px; padding: 2px 8px; }
button { border-radius: 12px; padding: 8px 14px; }
entry { border-radius: 12px; padding: 9px; }
.mono { font-family: monospace; font-size: 12px; }
"""
def load_css():
    p = Gtk.CssProvider(); p.load_from_data(CSS)
    d = Gdk.Display.get_default()
    if d: Gtk.StyleContext.add_provider_for_display(
        d, p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
def run(cmd, timeout=30):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return (r.stdout + r.stderr).strip()
    except Exception as e:
        return str(e)
def spawn(cmd):
    subprocess.Popen(cmd, shell=isinstance(cmd, str),
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

class App(Gtk.Application):
    title = 'VeyrionOS'; w = 900; h = 640
    def do_activate(self):
        load_css()
        if RTL: Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
        win = Gtk.ApplicationWindow(application=self, title=self.title)
        win.set_default_size(self.w, self.h)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
        box.set_margin_top(18); box.set_margin_start(22)
        box.set_margin_end(22); box.set_margin_bottom(18)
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
    def row(self, box, *ws):
        r = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=10)
        for w in ws: r.append(w)
        box.append(r); return r

# ---------------- Mature Store ----------------
def catalog():
    try: return json.load(open('/usr/share/veyrionos/store/catalog.json'))
    except Exception: return []
def installed_reg():
    try: return json.load(open(f'{HOME}/.config/veyrion/installed.json'))
    except Exception: return {}

class Store(App):
    title = 'Veyrion Store'
    def build(self, box):
        self.title_lbl = box.get_first_child()
        e = Gtk.SearchEntry(); e.set_placeholder_text(tr('search'))
        e.connect('search-changed', lambda *_: self.refresh(e.get_text()))
        box.append(e)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        sc = Gtk.ScrolledWindow(); sc.set_child(self.list); sc.set_vexpand(True)
        box.append(sc)
        self.status = Gtk.Label(label='')
        box.append(self.status)
        b = Gtk.Button(label=tr('updates'))
        b.connect('clicked', lambda *_: self.status.set_label(
            run(['vpkg', 'updates'], 60)[:400] or 'No updates'))
        box.append(b)
        self.refresh('')
    def refresh(self, q):
        child = self.list.get_first_child()
        while child:
            nxt = child.get_next_sibling(); self.list.remove(child); child = nxt
        reg = installed_reg()
        for a in catalog():
            if q and q.lower() not in (a['name'] + a['id']).lower():
                continue
            card = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=14)
            card.add_css_class('card')
            if os.path.exists(a.get('screenshot', '')):
                pic = Gtk.Picture.new_for_filename(a['screenshot'])
                pic.set_size_request(220, 138); card.append(pic)
            info = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            info.set_hexpand(True)
            name = a['name_ar'] if RTL else a['name']
            desc = a['desc_ar'] if RTL else a['desc']
            lbl = Gtk.Label(label=f"{name}  ★{a['rating']}")
            lbl.set_halign(Gtk.Align.START); info.append(lbl)
            d = Gtk.Label(label=desc); d.set_halign(Gtk.Align.START)
            d.set_wrap(True); info.append(d)
            badge = Gtk.Label(label=f"[{a['source']}]  {a['size_mb']} MB")
            badge.set_halign(Gtk.Align.START); info.append(badge)
            if a['id'] in reg:
                info.append(Gtk.Label(
                    label=f"Installed from {reg[a['id']].get('source')}"))
            card.append(info)
            btn = Gtk.Button(label=tr('install'))
            btn.set_valign(Gtk.Align.CENTER)
            btn.connect('clicked', lambda _b, a=a: self.install(a))
            card.append(btn)
            self.list.append(card)
    def install(self, a):
        info = run(['vpkg', 'info', a['id']], 30)
        self.status.set_label(info[-300:])
        spawn(f'foot -e sh -c "vpkg install --from={a["source"]} {a["id"]}; '
              f'echo Done; read x"')

# ---------------- Permissions / sandbox ----------------
PERM_FILE = f'{HOME}/.config/veyrion/permissions.json'
def load_perms():
    try: return json.load(open(PERM_FILE))
    except Exception:
        return {'camera': False, 'microphone': False, 'location': False,
                'home': False, 'network': False}
class Permissions(App):
    title = 'Permissions & Sandbox'
    def build(self, box):
        box.append(Gtk.Label(label=(
            'Store apps run inside bubblewrap. Nothing is allowed unless '
            'you turn it on here.' if not RTL else
            'تطبيقات المتجر تعمل داخل عزل bubblewrap. لا شيء مسموح إلا إذا فعّلته هنا.')))
        self.perms = load_perms(); self.switches = {}
        for key in ('camera', 'microphone', 'location', 'home', 'network'):
            sw = Gtk.Switch(); sw.set_active(bool(self.perms.get(key)))
            sw.connect('state-set', self.toggle, key)
            lbl = Gtk.Label(label=key); lbl.set_hexpand(True)
            lbl.set_halign(Gtk.Align.START)
            self.row(box, lbl, sw); self.switches[key] = sw
        b = Gtk.Button(label='Test sandbox denial' if not RTL else 'اختبار المنع')
        b.connect('clicked', lambda *_: self.test())
        box.append(b)
        self.tv = self.textview(box, '')
    def toggle(self, sw, state, key):
        self.perms[key] = bool(state)
        os.makedirs(os.path.dirname(PERM_FILE), exist_ok=True)
        json.dump(self.perms, open(PERM_FILE, 'w'), indent=1)
        return False
    def test(self):
        out = run(['veyrion-sandbox', 'test'], 30)
        self.tv.get_buffer().set_text(out)

# ---------------- System updates A/B ----------------
class Updates(App):
    title = 'System Updates (A/B)'
    def build(self, box):
        state = '/var/lib/veyrion/ab-state.json'
        alt = f'{HOME}/.config/veyrion/ab-state.json'
        text = ''
        for p in (state, alt):
            if os.path.exists(p):
                text = open(p).read(); break
        if not text:
            text = ('No A/B update applied yet.\n'
                    'Engine: veyrion-ab-update (Rust, signed chunk delta).\n'
                    'Production signing key stays with Ahmed; test keys only '
                    'in development builds.')
        self.tv = self.textview(box, text + '\n\n' +
                                run(['veyrion-ab-update', 'status'], 15))
        b = Gtk.Button(label='Check app updates')
        b.connect('clicked', lambda *_: self.tv.get_buffer().set_text(
            run(['vpkg', 'updates'], 60)))
        box.append(b)

# ---------------- Secure Boot ----------------
class SecureBoot(App):
    title = 'Secure Boot'
    def build(self, box):
        lines = []
        sb = '/sys/firmware/efi/efivars'
        lines.append('UEFI: ' + ('yes' if os.path.isdir(sb) else 'no (BIOS mode)'))
        for name in glob.glob(sb + '/SecureBoot-*'):
            try:
                data = open(name, 'rb').read()
                lines.append(f'SecureBoot variable: {data[-1]} '
                             f'({"on" if data[-1] else "off"})')
            except Exception as e:
                lines.append(str(e))
        lines.append('')
        lines.append('VeyrionOS signing chain (test keys in dev builds):')
        lines.append('PK -> KEK -> db -> shim -> GRUB -> kernel, each '
                     'verified with sbverify before shipping.')
        lines.append('Production keys are generated and kept by Ahmed; '
                     'see docs/SECURE-BOOT.md for enrollment steps.')
        self.textview(box, '\n'.join(lines))

# ---------------- First-login password change ----------------
class FirstLogin(App):
    title = 'Change your password'; w = 520; h = 420
    def build(self, box):
        box.append(Gtk.Label(label=(
            'This system still uses the temporary password. '
            'Choose your own now.' if not RTL else
            'النظام ما زال بكلمة السر المؤقتة. اختر كلمتك الآن.')))
        self.pw1 = Gtk.Entry(); self.pw1.set_visibility(False)
        self.pw1.set_placeholder_text('New password')
        self.pw2 = Gtk.Entry(); self.pw2.set_visibility(False)
        self.pw2.set_placeholder_text('Repeat password')
        box.append(self.pw1); box.append(self.pw2)
        self.msg = Gtk.Label(label=''); box.append(self.msg)
        b = Gtk.Button(label='Set password' if not RTL else 'حفظ كلمة السر')
        b.connect('clicked', lambda *_: self.apply())
        box.append(b)
    def apply(self):
        p1, p2 = self.pw1.get_text(), self.pw2.get_text()
        if len(p1) < 6:
            self.msg.set_label('Use at least 6 characters'); return
        if p1 != p2:
            self.msg.set_label('Passwords do not match'); return
        r = subprocess.run(['passwd'], input=f'veyrion\n{p1}\n{p1}\n',
                           capture_output=True, text=True, timeout=20)
        if r.returncode == 0:
            for flag in (f'{HOME}/.config/veyrion/first-login',
                         '/etc/veyrion-first-login'):
                try: os.unlink(flag)
                except Exception: pass
            self.msg.set_label('Password changed ✓')
            GLib.timeout_add(1200, self.quit)
        else:
            self.msg.set_label((r.stdout + r.stderr)[-200:])

# ---------------- Mission Control with preview ----------------
class Mission(App):
    title = 'Mission Control'
    def build(self, box):
        shot = '/tmp/veyrion-mission.png'
        run(['grim', shot], 15)
        if os.path.exists(shot):
            pic = Gtk.Picture.new_for_filename(shot)
            pic.set_size_request(640, 400); box.append(pic)
            box.append(Gtk.Label(label=(
                'Current workspace preview (live screenshot). '
                'Switch workspaces with Super+1..4.' if not RTL else
                'معاينة مساحة العمل الحالية. بدّل بـSuper+1..4.')))
        apps = run(['sh', '-c',
                    "ps -eo comm | sort -u | grep -E 'firefox|soffice|"
                    "thunderbird|foot|veyrion|evince|mpv'"], 10)
        self.textview(box, 'Running:\n' + (apps or 'none detected'))

MODES = {'store': Store, 'permissions': Permissions, 'updates': Updates,
         'secureboot': SecureBoot, 'firstlogin': FirstLogin,
         'mission': Mission}
if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'store'
    MODES[mode]().run([sys.argv[0]])
