#!/usr/bin/env python3
"""Disk Analyzer — Veyrion Utilities. Original VeyrionOS tool; Arabic/English GTK4 UI.
Logic is importable without GTK so it can be tested headlessly.
"""

import os
def human_size(size):
    value = float(size)
    for unit in ('B','KB','MB','GB','TB','PB'):
        if abs(value) < 1000 or unit == 'PB': return '%.1f %s' % (value, unit)
        value /= 1000
    return '%.1f PB' % value
def scan_directory(path, limit=30):
    results = []
    for root, dirs, files in os.walk(path, followlinks=False):
        dirs[:] = [d for d in dirs if not os.path.islink(os.path.join(root,d))]
        for name in files:
            full = os.path.join(root,name)
            try:
                if not os.path.islink(full): results.append((os.path.getsize(full), full))
            except OSError: pass
    results.sort(reverse=True)
    return results[:limit]
def directory_total(path):
    return sum(size for size,_path in scan_directory(path, limit=10**9))


import os, sys
LANG = 'ar' if os.environ.get('VEYRION_LANG', os.environ.get('LANG','en')).startswith('ar') else 'en'
def tr(en, ar): return ar if LANG == 'ar' else en
CSS = b"""
window { font-family: "Noto Sans Arabic", "DejaVu Sans", sans-serif; }
.glass { background: rgba(28,30,46,0.88); color: #ffffff; }
.glass label { color: #ffffff; }
.glass entry, .glass textview, .glass dropdown, .glass spinbutton {
  border-radius: 12px; padding: 8px; }
.glass button { border-radius: 12px; padding: 8px 12px;
  background: rgba(255,255,255,0.14); color: #ffffff; border: 1px solid rgba(255,255,255,0.25); }
.glass button:hover { background: rgba(255,255,255,0.28); }
.title { font-size: 20px; font-weight: bold; }
.result { font-size: 17px; font-weight: bold; }
.mono { font-family: monospace; }
"""
def run_app(app_id, title_en, title_ar, build_ui, width=520, height=560):
    import gi
    gi.require_version('Gtk', '4.0')
    from gi.repository import Gtk, Gdk
    class App(Gtk.Application):
        def do_activate(self):
            provider = Gtk.CssProvider(); provider.load_from_data(CSS)
            display = Gdk.Display.get_default()
            if display is not None:
                Gtk.StyleContext.add_provider_for_display(display, provider, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)
            win = Gtk.ApplicationWindow(application=self, title=tr(title_en, title_ar))
            win.set_default_size(width, height)
            if LANG == 'ar':
                win.set_direction(Gtk.TextDirection.RTL)
            box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=12)
            box.set_margin_top(18); box.set_margin_bottom(18)
            box.set_margin_start(18); box.set_margin_end(18)
            box.add_css_class('glass')
            heading = Gtk.Label(label=tr(title_en, title_ar)); heading.add_css_class('title')
            heading.set_xalign(0 if LANG == 'en' else 1)
            box.append(heading)
            build_ui(Gtk, win, box)
            win.set_child(box); win.present()
    return App(application_id=app_id).run([sys.argv[0]])
def copy_text(text):
    import gi; gi.require_version('Gtk', '4.0')
    from gi.repository import Gdk
    display = Gdk.Display.get_default()
    if display is not None:
        display.get_clipboard().set(text)


def build_ui(Gtk, win, box):
    path = Gtk.Entry(text=os.path.expanduser('~'))
    view = Gtk.TextView(); view.set_editable(False); view.add_css_class('mono')
    scroll = Gtk.ScrolledWindow(); scroll.set_child(view); scroll.set_vexpand(True)
    def scan(*_):
        try:
            folder = os.path.expanduser(path.get_text()); results = scan_directory(folder)
            lines = [tr('Largest files:','أكبر الملفات:')] + ['%10s  %s' % (human_size(size), name) for size,name in results]
            view.get_buffer().set_text('\n'.join(lines))
        except Exception as exc: view.get_buffer().set_text(str(exc))
    button = Gtk.Button(label=tr('Scan','افحص')); button.connect('clicked', scan)
    for widget in (path, button, scroll): box.append(widget)

def main():
    if '--version' in sys.argv:
        print('veyrion-disk-analyzer 0.1.0'); return 0
    return run_app('org.veyrion.disk.analyzer', 'Disk Analyzer', 'محلل مساحة القرص', build_ui)
if __name__ == '__main__':
    raise SystemExit(main())
