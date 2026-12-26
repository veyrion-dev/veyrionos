#!/usr/bin/env python3
"""Color Picker — Veyrion Utilities. Original VeyrionOS tool; Arabic/English GTK4 UI.
Logic is importable without GTK so it can be tested headlessly.
"""

import colorsys, re
def parse_hex(text):
    match = re.fullmatch(r'#?([0-9a-fA-F]{6})', text.strip())
    if not match: raise ValueError('Use #RRGGBB')
    value = match.group(1)
    return tuple(int(value[i:i+2], 16) for i in (0,2,4))
def rgb_to_hex(r,g,b):
    return '#%02X%02X%02X' % tuple(max(0,min(255,round(v))) for v in (r,g,b))
def rgb_to_hsl(r,g,b):
    h,l,s = colorsys.rgb_to_hls(r/255,g/255,b/255)
    return round(h*360), round(s*100), round(l*100)
def hsl_to_rgb(h,s,l):
    r,g,b = colorsys.hls_to_rgb((h%360)/360, l/100, s/100)
    return round(r*255), round(g*255), round(b*255)
def describe_color(r,g,b):
    h,s,l = rgb_to_hsl(r,g,b)
    return {'hex':rgb_to_hex(r,g,b),'rgb':(r,g,b),'hsl':(h,s,l),
            'css_rgb':'rgb(%d, %d, %d)'%(r,g,b),'css_hsl':'hsl(%d, %d%%, %d%%)'%(h,s,l)}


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
    sliders = []
    for label, initial in [('R',124),('G',58),('B',237)]:
        row = Gtk.Box(spacing=8); row.append(Gtk.Label(label=label))
        scale = Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL, 0, 255, 1)
        scale.set_value(initial); scale.set_hexpand(True); sliders.append(scale); row.append(scale); box.append(row)
    hex_entry = Gtk.Entry(text='#7C3AED')
    preview = Gtk.Label(); preview.set_markup('<span background="#7C3AED" foreground="#FFFFFF" size="xx-large">   Veyrion   </span>')
    output = Gtk.Label(label=''); output.set_selectable(True); output.add_css_class('mono')
    def refresh(*_):
        r,g,b = [int(s.get_value()) for s in sliders]; info = describe_color(r,g,b)
        hex_entry.set_text(info['hex'])
        preview.set_markup('<span background="%s" foreground="#FFFFFF" size="xx-large">   Veyrion   </span>' % info['hex'])
        output.set_text('%s\n%s\n%s' % (info['hex'], info['css_rgb'], info['css_hsl']))
    def from_hex(*_):
        try:
            for slider, value in zip(sliders, parse_hex(hex_entry.get_text())): slider.set_value(value)
            refresh()
        except Exception as exc: output.set_text(str(exc))
    for slider in sliders: slider.connect('value-changed', refresh)
    hex_entry.connect('activate', from_hex)
    copy = Gtk.Button(label=tr('Copy HEX','نسخ HEX')); copy.connect('clicked', lambda *_: copy_text(hex_entry.get_text()))
    for widget in (hex_entry, preview, output, copy): box.append(widget)
    refresh()

def main():
    if '--version' in sys.argv:
        print('veyrion-color-picker 0.1.0'); return 0
    return run_app('org.veyrion.color.picker', 'Color Picker', 'منتقي الألوان', build_ui)
if __name__ == '__main__':
    raise SystemExit(main())
