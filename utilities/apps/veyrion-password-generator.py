#!/usr/bin/env python3
"""Password Generator — Veyrion Utilities. Original VeyrionOS tool; Arabic/English GTK4 UI.
Logic is importable without GTK so it can be tested headlessly.
"""

import math, secrets, string
def generate_password(length=20, lower=True, upper=True, digits=True, symbols=True):
    pools = []
    if lower: pools.append(string.ascii_lowercase)
    if upper: pools.append(string.ascii_uppercase)
    if digits: pools.append(string.digits)
    if symbols: pools.append('!@#$%^&*()-_=+[]{};:,.?')
    if not pools: raise ValueError('Select at least one character set')
    if length < len(pools): raise ValueError('Length is too short for selected sets')
    chars = [secrets.choice(pool) for pool in pools]
    alphabet = ''.join(pools)
    chars += [secrets.choice(alphabet) for _ in range(length-len(chars))]
    secrets.SystemRandom().shuffle(chars)
    return ''.join(chars)
def entropy_bits(length, alphabet_size):
    return length * math.log2(alphabet_size)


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
    length = Gtk.SpinButton.new_with_range(8, 128, 1); length.set_value(20)
    box.append(length)
    checks = []
    for label in [tr('Lowercase','أحرف صغيرة'), tr('Uppercase','أحرف كبيرة'), tr('Digits','أرقام'), tr('Symbols','رموز')]:
        check = Gtk.CheckButton(label=label); check.set_active(True); checks.append(check); box.append(check)
    output = Gtk.Entry(); output.set_editable(False); output.add_css_class('mono')
    info = Gtk.Label(label='')
    def generate(*_):
        try:
            password = generate_password(int(length.get_value()), *[c.get_active() for c in checks])
            output.set_text(password)
            info.set_text(tr('Generated locally with a secure random source.','تم التوليد محليًا بمصدر عشوائي آمن.'))
        except Exception as exc: info.set_text(str(exc))
    button = Gtk.Button(label=tr('Generate','ولّد')); button.connect('clicked', generate)
    copy = Gtk.Button(label=tr('Copy','نسخ')); copy.connect('clicked', lambda *_: copy_text(output.get_text()))
    box.append(button); box.append(output); box.append(copy); box.append(info); generate()

def main():
    if '--version' in sys.argv:
        print('veyrion-password-generator 0.1.0'); return 0
    return run_app('org.veyrion.password.generator', 'Password Generator', 'مولد كلمات السر', build_ui)
if __name__ == '__main__':
    raise SystemExit(main())
