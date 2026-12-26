#!/usr/bin/env python3
"""Character Map — Veyrion Utilities. Original VeyrionOS tool; Arabic/English GTK4 UI.
Logic is importable without GTK so it can be tested headlessly.
"""

import unicodedata
CATEGORIES = {
 'Symbols': '★☆♥♠♣♦●○■□▲△▼▽◆◇✓✗✦✧',
 'Arrows': '←↑→↓↔↕⇐⇒⇑⇓↩↪⟵⟶',
 'Math': '±×÷≠≤≥∞√π∑∏∫∂∆∇∈∉⊂⊃∪∩',
 'Currency': '$€£¥₹₽₺₪د.إر.سج.م',
 'Arabic': 'ابتثجحخدذرزسشصضطظعغفقكلمنهويةؤئءآأإ',
 'Punctuation': '«»“”‘’—–…•·§¶©®™°',
}
def all_characters():
    seen = []
    for chars in CATEGORIES.values():
        for char in chars:
            if char not in seen: seen.append(char)
    return seen
def search_characters(query):
    query = query.strip().casefold()
    if not query: return all_characters()
    results = []
    for char in all_characters():
        name = unicodedata.name(char, '')
        if query in char.casefold() or query in name.casefold() or query in ('U+%04X' % ord(char)).casefold():
            results.append(char)
    return results
def character_info(char):
    return {'char':char,'codepoint':'U+%04X' % ord(char),'name':unicodedata.name(char,'Unknown')}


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
    search = Gtk.Entry(placeholder_text=tr('Search name or codepoint','ابحث بالاسم أو الرمز'))
    info = Gtk.Label(label=tr('Select a character to copy it.','اختر رمزًا لنسخه.'))
    grid = Gtk.Grid(column_spacing=6, row_spacing=6)
    scroll = Gtk.ScrolledWindow(); scroll.set_child(grid); scroll.set_vexpand(True)
    def refresh(*_):
        child = grid.get_first_child()
        while child is not None:
            nxt = child.get_next_sibling(); grid.remove(child); child = nxt
        for i,char in enumerate(search_characters(search.get_text())):
            button = Gtk.Button(label=char)
            def choose(_button, selected=char):
                details = character_info(selected); copy_text(selected)
                info.set_text('%s  %s  %s' % (selected, details['codepoint'], details['name']))
            button.connect('clicked', choose); grid.attach(button, i%8, i//8, 1, 1)
    search.connect('changed', refresh)
    for widget in (search, scroll, info): box.append(widget)
    refresh()

def main():
    if '--version' in sys.argv:
        print('veyrion-character-map 0.1.0'); return 0
    return run_app('org.veyrion.character.map', 'Character Map', 'خريطة الرموز', build_ui)
if __name__ == '__main__':
    raise SystemExit(main())
