#!/usr/bin/env python3
"""Font Viewer — Veyrion Utilities. Original VeyrionOS tool; Arabic/English GTK4 UI.
Logic is importable without GTK so it can be tested headlessly.
"""

import shutil, subprocess
FALLBACK_FONTS = ['DejaVu Sans','Noto Sans','Noto Sans Arabic','Liberation Sans','Liberation Serif','monospace','sans-serif','serif']
def parse_fc_list(output):
    families = set()
    for line in output.splitlines():
        if ':' not in line: continue
        family = line.split(':',1)[1].split(':')[0].strip()
        for name in family.split(','):
            if name.strip(): families.add(name.strip())
    return sorted(families, key=str.casefold)
def list_fonts():
    executable = shutil.which('fc-list')
    if executable:
        try:
            output = subprocess.run([executable, ':', 'family'], capture_output=True, text=True, timeout=10, check=True).stdout
            fonts = parse_fc_list(output)
            if fonts: return fonts
        except Exception: pass
    return list(FALLBACK_FONTS)
def filter_fonts(fonts, query):
    query = query.casefold().strip()
    return [font for font in fonts if query in font.casefold()]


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
    fonts = list_fonts()
    search = Gtk.Entry(placeholder_text=tr('Search fonts','ابحث في الخطوط'))
    preview_text = Gtk.Entry(text=tr('VeyrionOS — The quick brown fox','VeyrionOS — خط عربي جميل ١٢٣'))
    size = Gtk.SpinButton.new_with_range(10, 96, 1); size.set_value(32)
    preview = Gtk.Label(label=''); preview.set_wrap(True)
    view = Gtk.TextView(); view.set_editable(False)
    scroll = Gtk.ScrolledWindow(); scroll.set_child(view); scroll.set_vexpand(True)
    selected = [fonts[0] if fonts else 'sans-serif']
    def refresh(*_):
        matches = filter_fonts(fonts, search.get_text())
        view.get_buffer().set_text('\n'.join(matches[:300]))
        if matches: selected[0] = matches[0]
        preview.set_markup('<span font_family="%s" size="%d">%s</span>' % (selected[0], int(size.get_value())*1024, preview_text.get_text().replace('&','&amp;').replace('<','&lt;')))
    search.connect('changed', refresh); preview_text.connect('changed', refresh); size.connect('value-changed', refresh)
    for widget in (search, preview_text, size, preview, scroll): box.append(widget)
    refresh()

def main():
    if '--version' in sys.argv:
        print('veyrion-font-viewer 0.1.0'); return 0
    return run_app('org.veyrion.font.viewer', 'Font Viewer', 'عارض الخطوط', build_ui)
if __name__ == '__main__':
    raise SystemExit(main())
