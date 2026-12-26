#!/usr/bin/env python3
"""VeyrionOS desktop shell and core apps (GTK4 + layer-shell).

Modes: shell | files | settings | editor | store | lock
Our own implementation; no Apple assets.
"""
import gi, os, sys, subprocess, time, glob, configparser, shutil, signal
gi.require_version('Gtk', '4.0')
from gi.repository import Gtk, Gio, GLib, Gdk, Pango
try:
    gi.require_version('Gtk4LayerShell', '1.0')
    from gi.repository import Gtk4LayerShell as LayerShell
    HAVE_LAYER = True
except Exception:
    HAVE_LAYER = False

HOME = os.path.expanduser('~')
SHARE = '/usr/share/veyrionos'
LANG = os.environ.get('VEYRION_LANG', 'en')
RTL = LANG == 'ar'
T = {
 'en': dict(files='Files', terminal='Terminal', settings='Settings', editor='Text Editor',
   store='Veyrion Store', launchpad='Launchpad', installer='Install VeyrionOS', search='Spotlight Search',
   welcome='Welcome, Ahmed', control='Control Center', lock='Lock', dark='Dark Mode',
   light='Light Mode', volume='Volume', network='Network', about='About VeyrionOS',
   recents='Recents', documents='Documents', downloads='Downloads', desktop='Desktop',
   home='Home', applications='Applications', save='Save', open='Open', install='Install',
   remove='Remove', search_apps='Search apps and files', password='Password', unlock='Unlock',
   appearance='Appearance', sound='Sound', users='Users', language='Language', general='General', privacy='Privacy & Security', clear_glass='Clear Glass', tinted_glass='Tinted Glass', preview='Preview', personal='Personal', connectivity='Connectivity', system='System'),
 'ar': dict(files='الملفات', terminal='الطرفية', settings='الإعدادات', editor='محرر النصوص',
   store='متجر Veyrion', launchpad='التطبيقات', installer='تثبيت VeyrionOS', search='البحث',
   welcome='أهلًا أحمد', control='مركز التحكم', lock='قفل', dark='الوضع الليلي',
   light='الوضع النهاري', volume='الصوت', network='الشبكة', about='حول VeyrionOS',
   recents='الأخيرة', documents='المستندات', downloads='التنزيلات', desktop='سطح المكتب',
   home='الرئيسية', applications='التطبيقات', save='حفظ', open='فتح', install='تثبيت',
   remove='حذف', search_apps='ابحث في التطبيقات والملفات', password='كلمة السر', unlock='فتح القفل',
   appearance='المظهر', sound='الصوت', users='المستخدمون', language='اللغة', general='عام', privacy='الخصوصية والأمان', clear_glass='زجاج واضح', tinted_glass='زجاج ملون', preview='معاينة', personal='شخصي', connectivity='الاتصال', system='النظام'),
}
def tr(k): return T.get(LANG, T['en']).get(k, k)

APPS = [
 ('files', 'files', 'veyrion-files'), ('launchpad', 'launchpad', None),
 ('terminal', 'terminal', 'foot'), ('editor', 'editor', 'veyrion-editor'),
 ('store', 'store', 'veyrion-store'), ('settings', 'settings', 'veyrion-settings'),
 ('installer', 'installer', 'veyrion-installer'),
]

CSS = b"""
window { font-family: "DejaVu Sans", "Noto Sans Arabic", sans-serif; }
.glass { background: linear-gradient(to bottom, rgba(20,22,38,0.34), rgba(20,22,38,0.10));
  color: #ffffff; border-bottom: 1px solid rgba(255,255,255,0.14); }
.menubar { padding: 3px 14px; font-size: 13px; }
.menubar button { background: transparent; color: #ffffff; border: none;
  padding: 2px 8px; border-radius: 7px; box-shadow: none; text-shadow: 0 1px 3px rgba(0,0,0,0.5); }
.menubar button:hover { background: rgba(255,255,255,0.22); }
.dock { background: linear-gradient(to bottom, rgba(255,255,255,0.34), rgba(255,255,255,0.16));
  border: 1px solid rgba(255,255,255,0.55); border-radius: 30px; padding: 10px 14px;
  box-shadow: 0 18px 44px rgba(0,0,0,0.45), inset 0 1px 0 rgba(255,255,255,0.65); }
.dock button { background: transparent; border: none; box-shadow: none;
  padding: 2px; border-radius: 16px; }
.dock button:hover { background: rgba(255,255,255,0.18); }
.dot { color: #ffffff; font-size: 8px; text-shadow: 0 1px 2px rgba(0,0,0,0.6); }
.panel { background: linear-gradient(to bottom, rgba(44,44,50,0.92), rgba(30,30,34,0.94));
  color: #ffffff; border-radius: 22px; border: 1px solid rgba(255,255,255,0.38);
  padding: 18px; box-shadow: 0 24px 60px rgba(0,0,0,0.55), inset 0 1px 0 rgba(255,255,255,0.35); }
.panel entry { border-radius: 14px; padding: 11px; font-size: 16px;
  background: rgba(255,255,255,0.14); color: #ffffff; border: 1px solid rgba(255,255,255,0.3); }
.panel button { border-radius: 12px; padding: 8px 12px; }
.appbtn { background: transparent; border: none; box-shadow: none; color: #ffffff;
  border-radius: 18px; padding: 12px; text-shadow: 0 1px 3px rgba(0,0,0,0.55); }
.appbtn:hover { background: rgba(255,255,255,0.18); }
.sidebar { background: linear-gradient(to bottom, rgba(140,150,185,0.24), rgba(120,130,165,0.16)); padding: 12px; }
.sidebar button { background: transparent; border: none; box-shadow: none;
  border-radius: 9px; padding: 7px 10px; }
.sidebar button:hover { background: rgba(37,99,235,0.28); }
.card { background: rgba(255,255,255,0.78); border-radius: 14px; padding: 14px;
  box-shadow: 0 10px 28px rgba(0,0,0,0.22); }
window.dockwin, window.barwin { background: transparent; box-shadow: none; }
window.appwin { border-radius: 16px; box-shadow: 0 24px 60px rgba(0,0,0,0.5); }
"""

GLASS_FILE = HOME + '/.config/veyrion/glass'
def glass_mode():
    try: return open(GLASS_FILE).read().strip()
    except Exception: return 'clear'
def set_glass(mode):
    os.makedirs(os.path.dirname(GLASS_FILE), exist_ok=True)
    open(GLASS_FILE, 'w').write(mode)
    spawn('notify-send VeyrionOS "Glass applies to new windows"')
TINTED_CSS = b"""
.glass { background: linear-gradient(to bottom, rgba(64,52,110,0.66), rgba(40,34,78,0.55)); }
.dock { background: linear-gradient(to bottom, rgba(196,181,253,0.42), rgba(147,197,253,0.26)); }
.panel { background: linear-gradient(to bottom, rgba(58,50,92,0.94), rgba(38,34,64,0.96)); }
"""
def load_css():
    p = Gtk.CssProvider(); extra = b''
    if os.path.exists(HOME + '/.config/veyrion/reduce-transparency'):
        extra += b'.glass,.dock,.panel { background: #23232e; }'
    if os.path.exists(HOME + '/.config/veyrion/high-contrast'):
        extra += b'window { color: #000; } .panel { background: #000; color: #fff; border: 2px solid #fff; }'
    p.load_from_data(CSS + (TINTED_CSS if glass_mode() == 'tinted' else b'') + extra)
    disp = Gdk.Display.get_default()
    if disp is not None:
        Gtk.StyleContext.add_provider_for_display(
            disp, p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

def icon(name, size=44):
    img = Gtk.Image.new_from_file(f'{SHARE}/icons/{name}.svg')
    img.set_pixel_size(size); return img

def layer(win, edge, exclusive=-1, keyboard=False):
    if not HAVE_LAYER: return
    LayerShell.init_for_window(win)
    LayerShell.set_layer(win, LayerShell.Layer.TOP)
    LayerShell.set_anchor(win, edge, True)
    if edge in (LayerShell.Edge.TOP, LayerShell.Edge.BOTTOM):
        LayerShell.set_anchor(win, LayerShell.Edge.LEFT, True)
        LayerShell.set_anchor(win, LayerShell.Edge.RIGHT, True)
    if exclusive >= 0:
        LayerShell.set_exclusive_zone(win, exclusive)
    if keyboard:
        LayerShell.set_keyboard_mode(win, LayerShell.KeyboardMode.ON_DEMAND)

def spawn(cmd):
    if cmd:
        subprocess.Popen(cmd, shell=isinstance(cmd, str),
                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

def desktop_apps():
    out = []
    for d in ('/usr/share/applications', f'{HOME}/.local/share/applications'):
        for f in sorted(glob.glob(d + '/*.desktop')):
            cp = configparser.ConfigParser(interpolation=None)
            try: cp.read(f)
            except Exception: continue
            if 'Desktop Entry' not in cp: continue
            e = cp['Desktop Entry']
            if e.get('NoDisplay', '').lower() == 'true': continue
            out.append((e.get('Name', os.path.basename(f)), e.get('Exec', ''),
                        e.get('Icon', 'veyrion')))
    return out

class Shell(Gtk.Application):
    def __init__(self):
        super().__init__(application_id='os.veyrion.shell.' + LANG)
        self.running = set(); self.active = 'VeyrionOS'
        self.spot = None; self.pad = None; self.ctrl = None
    def do_activate(self):
        load_css()
        if RTL: Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
        self.wallpaper(); self.menubar(); self.dock()
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR1,
                             lambda: (self.toggle_spotlight(), True)[1])
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGUSR2,
                             lambda: (self.toggle_launchpad(), True)[1])
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGWINCH,
                             lambda: (self.toggle_control(), True)[1])
    def wallpaper(self):
        w = Gtk.ApplicationWindow(application=self)
        if HAVE_LAYER:
            LayerShell.init_for_window(w)
            LayerShell.set_layer(w, LayerShell.Layer.BACKGROUND)
            for e in (LayerShell.Edge.TOP, LayerShell.Edge.BOTTOM,
                      LayerShell.Edge.LEFT, LayerShell.Edge.RIGHT):
                LayerShell.set_anchor(w, e, True)
            LayerShell.set_exclusive_zone(w, -1)
        pic = Gtk.Picture.new_for_filename(f'{SHARE}/wallpaper.svg')
        pic.set_content_fit(Gtk.ContentFit.COVER); w.set_child(pic); w.present()
    def menubar(self):
        w = Gtk.ApplicationWindow(application=self)
        if HAVE_LAYER: layer(w, LayerShell.Edge.TOP, exclusive=30)
        bar = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=4)
        bar.add_css_class('glass'); bar.add_css_class('menubar')
        logo = Gtk.Button(); _lb = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        _lb.append(icon('veyrion', 20)); _lb.append(Gtk.Label(label='VeyrionOS')); logo.set_child(_lb)
        logo.connect('clicked', lambda *_: self.toggle_control())
        bar.append(logo)
        self.active_lbl = Gtk.Button(label=self.active); bar.append(self.active_lbl)
        for m in ('File', 'Edit', 'View', 'Window', 'Help'):
            bar.append(Gtk.Button(label=m))
        sp = Gtk.Box(); sp.set_hexpand(True); bar.append(sp)
        self.net_lbl = Gtk.Button(label='Wi-Fi'); bar.append(self.net_lbl)
        self.bat_lbl = Gtk.Button(label='100%'); bar.append(self.bat_lbl)
        cc = Gtk.Button(label='◉'); cc.connect('clicked', lambda *_: self.toggle_control())
        bar.append(cc)
        sp2 = Gtk.Button(label='⌕'); sp2.connect('clicked', lambda *_: self.toggle_spotlight())
        bar.append(sp2)
        self.clock = Gtk.Button(label=''); self.clock.connect('clicked', lambda *_: spawn('veyrion-notifications')); bar.append(self.clock)
        w.add_css_class('barwin'); w.set_child(bar); w.present(); self.bar_win = w
        self.tick(); GLib.timeout_add_seconds(5, self.tick)
    def tick(self):
        self.clock.set_label(time.strftime('%a %d %b  %H:%M'))
        try:
            cap = open('/sys/class/power_supply/BAT0/capacity').read().strip()
            self.bat_lbl.set_label(cap + '%')
        except Exception:
            self.bat_lbl.set_label('AC')
        try:
            r = subprocess.run(['ip', '-o', 'addr', 'show', 'scope', 'global'],
                               capture_output=True, text=True, timeout=2)
            self.net_lbl.set_label('Online' if r.stdout.strip() else 'Offline')
        except Exception:
            pass
        return True
    def dock(self):
        w = Gtk.ApplicationWindow(application=self)
        if HAVE_LAYER:
            LayerShell.init_for_window(w)
            LayerShell.set_layer(w, LayerShell.Layer.TOP)
            LayerShell.set_anchor(w, LayerShell.Edge.BOTTOM, True)
            LayerShell.set_anchor(w, LayerShell.Edge.LEFT, True)
            LayerShell.set_anchor(w, LayerShell.Edge.RIGHT, True)
            LayerShell.set_margin(w, LayerShell.Edge.BOTTOM, 10)
            LayerShell.set_exclusive_zone(w, 0)
        box = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        box.add_css_class('dock'); box.set_halign(Gtk.Align.CENTER); self.dock_box = box; self.dock_btns = {}
        for key, ic, cmd in APPS:
            b = Gtk.Button(); vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
            img = icon(ic, 48); vb.append(img)
            dot = Gtk.Label(label='●'); dot.add_css_class('dot'); dot.set_opacity(0)
            vb.append(dot); b.set_child(vb); b.set_tooltip_text(tr(key))
            b.connect('clicked', self.launch, key, cmd)
            ctl = Gtk.EventControllerMotion()
            ctl.connect('enter', lambda c, x, y, k=key: self.dock_magnify(k))
            ctl.connect('leave', lambda c: self.dock_magnify(None))
            b.add_controller(ctl)
            box.append(b); self.dock_btns[key] = (img, dot)
        sep = Gtk.Separator(orientation=Gtk.Orientation.VERTICAL); box.append(sep)
        tb = Gtk.Button(); tb.set_child(icon('trash', 48)); tb.set_tooltip_text('Trash')
        tb.connect('clicked', lambda *_: spawn('veyrion-files ' + HOME + '/.local/share/Trash'))
        box.append(tb)
        w.add_css_class('dockwin'); w.set_child(box); w.present()
    def dock_magnify(self, hover):
        keys = [k for k, _i, _c in APPS]
        for k, (img, _dot) in self.dock_btns.items():
            if hover is None:
                img.set_pixel_size(48)
            else:
                d = abs(keys.index(k) - keys.index(hover))
                img.set_pixel_size({0: 68, 1: 58}.get(d, 48))
    def bounce(self, key):
        img = self.dock_btns[key][0]; sizes = [58, 68, 56, 64, 52, 48]; state = [0]
        def step():
            if state[0] >= len(sizes):
                img.set_pixel_size(48); return False
            img.set_pixel_size(sizes[state[0]]); state[0] += 1; return True
        GLib.timeout_add(90, step)
    def launch(self, _b, key, cmd):
        self.active = tr(key); self.active_lbl.set_label(self.active)
        if key == 'launchpad':
            self.toggle_launchpad(); return
        self.running.add(key); self.dock_btns[key][1].set_opacity(1)
        self.bounce(key); spawn(cmd)
    def panel_window(self, width=640):
        w = Gtk.ApplicationWindow(application=self)
        w.set_default_size(width, -1)
        if HAVE_LAYER:
            LayerShell.init_for_window(w)
            LayerShell.set_layer(w, LayerShell.Layer.OVERLAY)
            LayerShell.set_keyboard_mode(w, LayerShell.KeyboardMode.ON_DEMAND)
        return w
    def toggle_spotlight(self):
        if self.spot and self.spot.is_visible():
            self.spot.hide(); return
        if not self.spot:
            w = self.panel_window(640); box = Gtk.Box(
                orientation=Gtk.Orientation.VERTICAL, spacing=8)
            box.add_css_class('panel')
            e = Gtk.SearchEntry(); e.set_placeholder_text(tr('search_apps'))
            box.append(e); self.spot_list = Gtk.Box(
                orientation=Gtk.Orientation.VERTICAL, spacing=2); box.append(self.spot_list)
            e.connect('search-changed', self.spot_filter)
            w.set_child(box); self.spot = w; self.spot_entry = e
        self.spot_filter(self.spot_entry); self.spot.present(); self.spot_entry.grab_focus()
    def spot_filter(self, entry):
        q = entry.get_text().lower()
        child = self.spot_list.get_first_child()
        while child:
            nxt = child.get_next_sibling(); self.spot_list.remove(child); child = nxt
        n = 0
        for name, cmd, _ic in desktop_apps():
            if q and q not in name.lower(): continue
            b = Gtk.Button(label=name); b.set_halign(Gtk.Align.START)
            b.connect('clicked', lambda _b, c=cmd: (spawn(c.split('%')[0].strip()), self.spot.hide()))
            self.spot_list.append(b); n += 1
            if n >= 8: break
        if q:
            for f in glob.glob(HOME + '/**/*' + q + '*', recursive=True)[:5]:
                b = Gtk.Button(label=f); b.set_halign(Gtk.Align.START)
                b.connect('clicked', lambda _b, p=f: (spawn('veyrion-files ' + os.path.dirname(p)), self.spot.hide()))
                self.spot_list.append(b)
    def toggle_launchpad(self):
        if self.pad and self.pad.is_visible():
            self.pad.hide(); return
        if not self.pad:
            w = self.panel_window(820); box = Gtk.Box(
                orientation=Gtk.Orientation.VERTICAL, spacing=12)
            box.add_css_class('panel')
            t = Gtk.Label(label=tr('launchpad')); t.add_css_class('title-2'); box.append(t)
            grid = Gtk.FlowBox(); grid.set_max_children_per_line(6)
            grid.set_selection_mode(Gtk.SelectionMode.NONE)
            for key, ic, cmd in APPS:
                if key == 'launchpad': continue
                b = Gtk.Button(); b.add_css_class('appbtn')
                vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
                vb.append(icon(ic, 64)); vb.append(Gtk.Label(label=tr(key)))
                b.set_child(vb)
                b.connect('clicked', lambda _b, k=key, c=cmd: (self.pad.hide(), self.launch(_b, k, c)))
                grid.append(b)
            core = {'veyrion-files','veyrion-settings','veyrion-editor','veyrion-store','veyrion-installer'}
            for name, cmd, ic in sorted(desktop_apps()):
                if cmd.split()[0] in core or cmd.startswith('foot') or name in ('Waydroid','Xwayland') or 'waydroid' in cmd: continue
                b = Gtk.Button(); b.add_css_class('appbtn')
                vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
                icfile = f'{SHARE}/icons/{ic}.svg'
                vb.append(icon(ic if os.path.isfile(icfile) else 'veyrion', 64))
                lbl = Gtk.Label(label=name); lbl.set_max_width_chars(16)
                lbl.set_ellipsize(Pango.EllipsizeMode.END); vb.append(lbl)
                b.set_child(vb)
                b.connect('clicked', lambda _b, c=cmd: (self.pad.hide(), spawn(c.split('%')[0].strip())))
                grid.append(b)
            sc = Gtk.ScrolledWindow(); sc.set_child(grid)
            sc.set_size_request(780, 520); box.append(sc)
            w.set_child(box); self.pad = w
        self.pad.present()
    def toggle_control(self):
        if self.ctrl and self.ctrl.is_visible():
            self.ctrl.hide(); return
        if not self.ctrl:
            w = self.panel_window(360); box = Gtk.Box(
                orientation=Gtk.Orientation.VERTICAL, spacing=10)
            box.add_css_class('panel')
            box.append(Gtk.Label(label=tr('control')))
            dark = Gtk.Button(label=tr('dark'))
            dark.connect('clicked', lambda *_: set_dark(True)); box.append(dark)
            light = Gtk.Button(label=tr('light'))
            light.connect('clicked', lambda *_: set_dark(False)); box.append(light)
            vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 5)
            vol.set_value(70)
            vol.connect('value-changed', lambda s: spawn(
                f'wpctl set-volume @DEFAULT_AUDIO_SINK@ {int(s.get_value())}%'))
            box.append(Gtk.Label(label=tr('volume'))); box.append(vol)
            box.append(Gtk.Label(label=tr('network') + ': ' + self.net_lbl.get_label()))
            wifi = Gtk.Button(label='Wi-Fi settings')
            wifi.connect('clicked', lambda *_: (self.ctrl.hide(), spawn('veyrion-settings')))
            box.append(wifi)
            box.append(Gtk.Label(label='Brightness'))
            bri = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 100, 5)
            bri.set_value(80)
            bri.connect('value-changed', lambda sc: spawn(
                f'brightnessctl set {int(sc.get_value())}%'))
            box.append(bri)
            box.append(Gtk.Label(label='Battery: ' + self.bat_lbl.get_label()))
            saver = Gtk.Button(label='Battery Saver')
            saver.connect('clicked', lambda *_: (self.ctrl.hide(), spawn('veyrion-battery')))
            box.append(saver)
            notif = Gtk.Button(label='Notification Center')
            notif.connect('clicked', lambda *_: (self.ctrl.hide(), spawn('veyrion-notifications')))
            box.append(notif)
            mission = Gtk.Button(label='Mission Control')
            mission.connect('clicked', lambda *_: (self.ctrl.hide(), spawn('veyrion-mission')))
            box.append(mission)
            lk = Gtk.Button(label=tr('lock'))
            lk.connect('clicked', lambda *_: (self.ctrl.hide(), spawn('veyrion-lock')))
            box.append(lk)
            w.set_child(box); self.ctrl = w
        self.ctrl.present()

def set_dark(dark):
    os.makedirs(f'{HOME}/.config/gtk-4.0', exist_ok=True)
    with open(f'{HOME}/.config/gtk-4.0/settings.ini', 'w') as f:
        f.write('[Settings]\ngtk-application-prefer-dark-theme=%d\n' % (1 if dark else 0))
    spawn('notify-send VeyrionOS "Theme applies to new windows"')

class AppWin(Gtk.Application):
    title = 'VeyrionOS'
    def do_activate(self):
        load_css()
        if RTL: Gtk.Widget.set_default_direction(Gtk.TextDirection.RTL)
        w = Gtk.ApplicationWindow(application=self, title=self.title)
        w.add_css_class('appwin'); w.set_default_size(900, 600)
        self.build(w); w.present()
    def build(self, w): pass

class Files(AppWin):
    title = 'Files'
    def build(self, w):
        self.path = sys.argv[2] if len(sys.argv) > 2 else HOME
        root = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        side.add_css_class('sidebar'); side.set_size_request(190, -1)
        for label, p in [(tr('home'), HOME), (tr('desktop'), HOME + '/Desktop'),
                         (tr('documents'), HOME + '/Documents'),
                         (tr('downloads'), HOME + '/Downloads'),
                         (tr('applications'), '/usr/share/applications')]:
            b = Gtk.Button(label=label); b.set_halign(Gtk.Align.START)
            b.connect('clicked', lambda _b, p=p: self.go(p)); side.append(b)
        root.append(side)
        main = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        up = Gtk.Button(label='↑'); up.connect('clicked', lambda *_: self.go(os.path.dirname(self.path)))
        head.append(up); self.path_lbl = Gtk.Label(label=self.path); head.append(self.path_lbl)
        main.append(head)
        self.grid = Gtk.FlowBox(); self.grid.set_max_children_per_line(6)
        self.grid.set_selection_mode(Gtk.SelectionMode.NONE)
        sc = Gtk.ScrolledWindow(); sc.set_child(self.grid); sc.set_vexpand(True); sc.set_hexpand(True)
        main.append(sc); root.append(main)
        prev = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        prev.add_css_class('sidebar'); prev.set_size_request(240, -1)
        prev.append(Gtk.Label(label=tr('preview')))
        self.prev_img = Gtk.Picture(); self.prev_img.set_size_request(220, 160)
        self.prev_img.set_content_fit(Gtk.ContentFit.CONTAIN); prev.append(self.prev_img)
        self.prev_lbl = Gtk.Label(label=''); self.prev_lbl.set_wrap(True)
        self.prev_lbl.set_max_width_chars(30); prev.append(self.prev_lbl)
        self.prev_open = Gtk.Button(label=tr('open')); self.prev_file = None
        self.prev_open.connect('clicked', lambda *_: spawn('veyrion-editor ' + self.prev_file) if self.prev_file else None)
        prev.append(self.prev_open); root.append(prev)
        w.set_child(root); self.go(self.path)
    def preview(self, path):
        self.prev_file = path
        self.prev_lbl.set_label(os.path.basename(path))
        if path.lower().endswith(('.png', '.jpg', '.jpeg', '.svg', '.webp', '.gif')):
            self.prev_img.set_filename(path)
        else:
            self.prev_img.set_filename(None)
            try:
                txt = open(path, errors='replace').read(1200)
                self.prev_lbl.set_label(os.path.basename(path) + '\n\n' + txt)
            except Exception:
                pass
    def go(self, path):
        if not os.path.isdir(path): path = HOME
        self.path = path; self.path_lbl.set_label(path)
        child = self.grid.get_first_child()
        while child:
            nxt = child.get_next_sibling(); self.grid.remove(child); child = nxt
        try: names = sorted(os.listdir(path))
        except Exception: names = []
        for name in names:
            if name.startswith('.'): continue
            full = os.path.join(path, name)
            b = Gtk.Button(); vb = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
            if full.lower().endswith(('.png','.jpg','.jpeg','.webp','.gif','.bmp')):
                thumb = Gtk.Picture.new_for_filename(full)
                thumb.set_size_request(72, 54); thumb.set_content_fit(Gtk.ContentFit.COVER)
                vb.append(thumb)
            else:
                vb.append(icon('files' if os.path.isdir(full) else 'editor', 48))
            lbl = Gtk.Label(label=name); lbl.set_max_width_chars(14)
            lbl.set_ellipsize(Pango.EllipsizeMode.END); vb.append(lbl)
            b.set_child(vb)
            b.connect('clicked', lambda _b, p=full: self.go(p) if os.path.isdir(p)
                      else self.preview(p))
            self.grid.append(b)

class Settings(AppWin):
    title = 'Settings'
    def build(self, w):
        root = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL)
        side = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2)
        side.add_css_class('sidebar'); side.set_size_request(210, -1)
        self.stack = Gtk.Stack(); self.stack.set_hexpand(True)
        pages = {}
        # Appearance
        pg = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        pg.set_margin_top(20); pg.set_margin_start(20)
        pg.append(Gtk.Label(label=tr('appearance')))
        d = Gtk.Button(label=tr('dark')); d.connect('clicked', lambda *_: set_dark(True)); pg.append(d)
        l = Gtk.Button(label=tr('light')); l.connect('clicked', lambda *_: set_dark(False)); pg.append(l)
        cg = Gtk.Button(label=tr('clear_glass')); cg.connect('clicked', lambda *_: set_glass('clear')); pg.append(cg)
        tg = Gtk.Button(label=tr('tinted_glass')); tg.connect('clicked', lambda *_: set_glass('tinted')); pg.append(tg)
        pages[tr('appearance')] = pg
        # Network
        pg = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        pg.set_margin_top(20); pg.set_margin_start(20)
        pg.append(Gtk.Label(label=tr('network')))
        self.net_info = Gtk.Label(label='…'); pg.append(self.net_info)
        r = Gtk.Button(label='Refresh'); r.connect('clicked', lambda *_: self.refresh_net()); pg.append(r)
        pages[tr('network')] = pg; self.refresh_net()
        # Sound
        pg = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        pg.set_margin_top(20); pg.set_margin_start(20)
        pg.append(Gtk.Label(label=tr('sound')))
        vol = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 100, 5); vol.set_value(70)
        vol.connect('value-changed', lambda s: spawn(
            f'wpctl set-volume @DEFAULT_AUDIO_SINK@ {int(s.get_value())}%'))
        pg.append(vol); pages[tr('sound')] = pg

        # Wi-Fi (iwd)
        pg = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        pg.set_margin_top(20); pg.set_margin_start(20)
        pg.append(Gtk.Label(label='Wi-Fi'))
        self.wifi_info = Gtk.Label(label='…'); self.wifi_info.set_wrap(True)
        pg.append(self.wifi_info)
        scan = Gtk.Button(label='Scan networks')
        scan.connect('clicked', lambda *_: self.wifi_scan()); pg.append(scan)
        self.wifi_ssid = Gtk.Entry(); self.wifi_ssid.set_placeholder_text('Network name (SSID)')
        pg.append(self.wifi_ssid)
        self.wifi_pw = Gtk.Entry(); self.wifi_pw.set_visibility(False)
        self.wifi_pw.set_placeholder_text(tr('password')); pg.append(self.wifi_pw)
        conn = Gtk.Button(label='Connect')
        conn.connect('clicked', lambda *_: self.wifi_connect()); pg.append(conn)
        pages['Wi-Fi'] = pg; self.wifi_scan()
        # Bluetooth
        pg = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        pg.set_margin_top(20); pg.set_margin_start(20)
        pg.append(Gtk.Label(label='Bluetooth'))
        self.bt_info = Gtk.Label(label='…'); self.bt_info.set_wrap(True); pg.append(self.bt_info)
        btr = Gtk.Button(label='Refresh / scan 5s')
        btr.connect('clicked', lambda *_: self.bt_refresh()); pg.append(btr)
        pages['Bluetooth'] = pg; self.bt_refresh()
        # Power & brightness
        pg = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        pg.set_margin_top(20); pg.set_margin_start(20)
        pg.append(Gtk.Label(label='Power & Brightness'))
        self.pwr_info = Gtk.Label(label='…'); pg.append(self.pwr_info)
        bri = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 10, 100, 5)
        bri.set_value(80)
        bri.connect('value-changed', lambda sc: spawn(
            f'brightnessctl set {int(sc.get_value())}%'))
        pg.append(Gtk.Label(label='Brightness')); pg.append(bri)
        saver = Gtk.Button(label='Battery Saver')
        saver.connect('clicked', lambda *_: spawn('veyrion-battery')); pg.append(saver)
        pages['Power'] = pg; self.pwr_refresh()
        # Accessibility
        pg = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        pg.set_margin_top(20); pg.set_margin_start(20)
        pg.append(Gtk.Label(label='Accessibility'))
        for label, key in [('Large text', 'large-text'),
                           ('High contrast', 'high-contrast'),
                           ('Reduce transparency', 'reduce-transparency')]:
            cb = Gtk.CheckButton(label=label)
            cb.set_active(os.path.exists(f'{HOME}/.config/veyrion/{key}'))
            cb.connect('toggled', lambda b, k=key: self.a11y(k, b.get_active()))
            pg.append(cb)
        orca = Gtk.Button(label='Screen reader (Orca)')
        orca.connect('clicked', lambda *_: spawn('orca')); pg.append(orca)
        mag = Gtk.Button(label='Magnifier (scale 1.5x via wlr-randr if available)')
        mag.connect('clicked', lambda *_: spawn(
            'sh -c "wlr-randr --output $(wlr-randr | head -1 | cut -d\" \" -f1) --scale 1.5"'))
        pg.append(mag)
        pages['Accessibility'] = pg
        # About
        pg = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10)
        pg.set_margin_top(20); pg.set_margin_start(20)
        pg.append(icon('veyrion', 96)); pg.append(Gtk.Label(label='VeyrionOS 0.4'))
        try: rel = open('/etc/os-release').read()
        except Exception: rel = ''
        pg.append(Gtk.Label(label=rel)); pages[tr('about')] = pg
        groups = [(tr('personal'), [tr('appearance'), 'Accessibility']),
                  (tr('connectivity'), [tr('network'), 'Wi-Fi', 'Bluetooth']),
                  (tr('system'), [tr('sound'), 'Power', tr('about')])]
        for gname, names in groups:
            hdr = Gtk.Label(label=gname); hdr.set_halign(Gtk.Align.START)
            hdr.set_margin_top(12); side.append(hdr)
            for name in names:
                self.stack.add_named(pages[name], name)
                b = Gtk.Button(label=name); b.set_halign(Gtk.Align.START)
                b.connect('clicked', lambda _b, n=name: self.stack.set_visible_child_name(n))
                side.append(b)
        root.append(side); root.append(self.stack); w.set_child(root)

    def wifi_scan(self):
        try:
            subprocess.run(['iwctl', 'station', 'wlan0', 'scan'],
                           capture_output=True, timeout=8)
            r = subprocess.run(['iwctl', 'station', 'wlan0', 'get-networks'],
                               capture_output=True, text=True, timeout=8)
            dev = subprocess.run(['iwctl', 'device', 'list'],
                                 capture_output=True, text=True, timeout=8)
            self.wifi_info.set_label((dev.stdout + r.stdout).strip()
                                     or 'No Wi-Fi device detected')
        except Exception as e:
            self.wifi_info.set_label('Wi-Fi unavailable: ' + str(e))
    def wifi_connect(self):
        ssid = self.wifi_ssid.get_text().strip(); pw = self.wifi_pw.get_text()
        if not ssid: return
        spawn(['sh', '-c', 'iwctl --passphrase "$1" station wlan0 connect "$2"',
               'sh', pw, ssid])
        self.wifi_info.set_label('Connecting to ' + ssid + '…')
    def bt_refresh(self):
        try:
            r = subprocess.run(['sh', '-c',
                'bluetoothctl show 2>&1 | head -8; bluetoothctl devices 2>&1 | head -10'],
                capture_output=True, text=True, timeout=10)
            self.bt_info.set_label(r.stdout.strip() or 'No Bluetooth adapter')
        except Exception as e:
            self.bt_info.set_label('Bluetooth unavailable: ' + str(e))
    def pwr_refresh(self):
        try:
            cap = open('/sys/class/power_supply/BAT0/capacity').read().strip()
            st = open('/sys/class/power_supply/BAT0/status').read().strip()
            self.pwr_info.set_label(f'Battery {cap}% ({st})')
        except Exception:
            self.pwr_info.set_label('AC power / no battery detected')
    def a11y(self, key, on):
        os.makedirs(f'{HOME}/.config/veyrion', exist_ok=True)
        path = f'{HOME}/.config/veyrion/{key}'
        if on:
            open(path, 'w').write('1')
        else:
            try: os.unlink(path)
            except Exception: pass
        if key == 'large-text':
            os.makedirs(f'{HOME}/.config/gtk-4.0', exist_ok=True)
            with open(f'{HOME}/.config/gtk-4.0/settings.ini', 'a') as f:
                f.write('[Settings]\ngtk-font-name=DejaVu Sans %d\n'
                        % (14 if on else 11))
        spawn('notify-send VeyrionOS "Accessibility setting saved; applies to new windows"')
    def refresh_net(self):
        try:
            r = subprocess.run(['ip', '-brief', 'addr'], capture_output=True, text=True, timeout=3)
            self.net_info.set_label(r.stdout or 'No network')
        except Exception as e:
            self.net_info.set_label(str(e))

class Editor(AppWin):
    title = 'Text Editor'
    def build(self, w):
        self.file = sys.argv[2] if len(sys.argv) > 2 else None
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        head = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=6)
        save = Gtk.Button(label=tr('save')); save.connect('clicked', lambda *_: self.save())
        head.append(save); self.lbl = Gtk.Label(label=self.file or 'Untitled'); head.append(self.lbl)
        box.append(head)
        self.view = Gtk.TextView(); self.view.set_monospace(True)
        if self.file and os.path.isfile(self.file):
            try: self.view.get_buffer().set_text(open(self.file, errors='replace').read())
            except Exception: pass
        sc = Gtk.ScrolledWindow(); sc.set_child(self.view); sc.set_vexpand(True)
        box.append(sc); w.set_child(box)
    def save(self):
        if not self.file:
            self.file = HOME + '/Documents/untitled.txt'
            os.makedirs(os.path.dirname(self.file), exist_ok=True)
        buf = self.view.get_buffer()
        text = buf.get_text(buf.get_start_iter(), buf.get_end_iter(), True)
        open(self.file, 'w').write(text); self.lbl.set_label(self.file + ' ✓')

class Store(AppWin):
    title = 'Veyrion Store'
    def build(self, w):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8)
        box.set_margin_top(16); box.set_margin_start(16); box.set_margin_end(16)
        box.append(Gtk.Label(label='Veyrion Store — source: Veyrion (apk)'))
        e = Gtk.SearchEntry(); e.set_placeholder_text(tr('search_apps'))
        e.connect('search-changed', self.search); box.append(e)
        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        sc = Gtk.ScrolledWindow(); sc.set_child(self.list); sc.set_vexpand(True)
        box.append(sc); w.set_child(box); self.entry = e; self.search(e)
    def search(self, entry):
        q = entry.get_text().strip()
        child = self.list.get_first_child()
        while child:
            nxt = child.get_next_sibling(); self.list.remove(child); child = nxt
        try:
            r = subprocess.run(['vpkg', 'search', q] if q else ['vpkg', 'featured'],
                               capture_output=True, text=True, timeout=20)
            lines = r.stdout.strip().splitlines()[:30]
        except Exception as ex:
            lines = [str(ex)]
        for line in lines:
            pkg = line.split()[0] if line.split() else line
            row = Gtk.Box(orientation=Gtk.Orientation.HORIZONTAL, spacing=8)
            lbl = Gtk.Label(label=line); lbl.set_hexpand(True); lbl.set_halign(Gtk.Align.START)
            row.append(lbl)
            b = Gtk.Button(label=tr('install'))
            b.connect('clicked', lambda _b, p=pkg: spawn(f'foot -e sh -c "doas vpkg install {p}; echo Done; read x"'))
            row.append(b); self.list.append(row)

class Lock(Gtk.Application):
    def do_activate(self):
        load_css()
        w = Gtk.ApplicationWindow(application=self)
        if HAVE_LAYER:
            LayerShell.init_for_window(w)
            LayerShell.set_layer(w, LayerShell.Layer.OVERLAY)
            for e in (LayerShell.Edge.TOP, LayerShell.Edge.BOTTOM,
                      LayerShell.Edge.LEFT, LayerShell.Edge.RIGHT):
                LayerShell.set_anchor(w, e, True)
            LayerShell.set_keyboard_mode(w, LayerShell.KeyboardMode.EXCLUSIVE)
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=14)
        box.set_halign(Gtk.Align.CENTER); box.set_valign(Gtk.Align.CENTER)
        box.append(icon('veyrion', 96))
        box.append(Gtk.Label(label=time.strftime('%H:%M')))
        box.append(Gtk.Label(label='Ahmed'))
        self.pw = Gtk.Entry(); self.pw.set_visibility(False); self.pw.set_placeholder_text(tr('password'))
        self.pw.connect('activate', lambda *_: self.try_unlock(w))
        box.append(self.pw)
        b = Gtk.Button(label=tr('unlock')); b.connect('clicked', lambda *_: self.try_unlock(w))
        box.append(b); self.msg = Gtk.Label(label=''); box.append(self.msg)
        w.set_child(box); w.present(); self.pw.grab_focus()
    def try_unlock(self, w):
        import pty, select
        pw = self.pw.get_text()
        pid, fd = pty.fork()
        if pid == 0:
            os.execvp('su', ['su', 'ahmed', '-c', 'true'])
        ok = False; buf = b''
        try:
            for _ in range(30):
                r, _, _ = select.select([fd], [], [], 0.2)
                if r:
                    try: data = os.read(fd, 1024)
                    except OSError: break
                    if not data: break
                    buf += data
                    if b'assword' in buf:
                        os.write(fd, (pw + '\n').encode()); buf = b''
                wpid, status = os.waitpid(pid, os.WNOHANG)
                if wpid:
                    ok = os.WEXITSTATUS(status) == 0; break
        except Exception:
            pass
        if ok:
            self.quit()
        else:
            self.msg.set_label('Incorrect password'); self.pw.set_text('')

if __name__ == '__main__':
    mode = sys.argv[1] if len(sys.argv) > 1 else 'shell'
    app = {'shell': Shell, 'files': Files, 'settings': Settings,
           'editor': Editor, 'store': Store, 'lock': Lock}[mode]()
    app.run([sys.argv[0]])
