#!/usr/bin/env python3
"""File Hash — Veyrion Utilities. Original VeyrionOS tool; Arabic/English GTK4 UI.
Logic is importable without GTK so it can be tested headlessly.
"""

import hashlib, hmac, os
ALGORITHMS = ('sha256','sha512','sha1','md5')
def hash_file(path, algorithm='sha256', chunk_size=1024*1024):
    if algorithm not in ALGORITHMS: raise ValueError('Unsupported algorithm')
    digest = hashlib.new(algorithm)
    with open(path, 'rb') as handle:
        while True:
            chunk = handle.read(chunk_size)
            if not chunk: break
            digest.update(chunk)
    return digest.hexdigest()
def hash_text(text, algorithm='sha256'):
    return hashlib.new(algorithm, text.encode()).hexdigest()
def hashes_match(actual, expected):
    return hmac.compare_digest(actual.strip().lower(), expected.strip().lower())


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
    path = Gtk.Entry(placeholder_text=tr('File path','مسار الملف'))
    algorithm = Gtk.DropDown.new_from_strings(list(ALGORITHMS))
    expected = Gtk.Entry(placeholder_text=tr('Expected hash (optional)','البصمة المتوقعة (اختياري)'))
    output = Gtk.Entry(); output.set_editable(False); output.add_css_class('mono')
    status = Gtk.Label(label='')
    def calculate(*_):
        try:
            digest = hash_file(os.path.expanduser(path.get_text()), ALGORITHMS[algorithm.get_selected()])
            output.set_text(digest)
            status.set_text('' if not expected.get_text() else (tr('Match ✓','متطابقة ✓') if hashes_match(digest, expected.get_text()) else tr('No match ✗','غير متطابقة ✗')))
        except Exception as exc: status.set_text(tr('Error: ','خطأ: ') + str(exc))
    button = Gtk.Button(label=tr('Calculate hash','احسب البصمة')); button.connect('clicked', calculate)
    copy = Gtk.Button(label=tr('Copy','نسخ')); copy.connect('clicked', lambda *_: copy_text(output.get_text()))
    for widget in (path, algorithm, expected, button, output, copy, status): box.append(widget)

def main():
    if '--version' in sys.argv:
        print('veyrion-file-hash 0.1.0'); return 0
    return run_app('org.veyrion.file.hash', 'File Hash', 'بصمة الملفات', build_ui)
if __name__ == '__main__':
    raise SystemExit(main())
