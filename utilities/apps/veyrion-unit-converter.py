#!/usr/bin/env python3
"""Unit Converter — Veyrion Utilities. Original VeyrionOS tool; Arabic/English GTK4 UI.
Logic is importable without GTK so it can be tested headlessly.
"""

UNITS = {
 'length': {'m':1.0,'km':1000.0,'cm':0.01,'mm':0.001,'mi':1609.344,'yd':0.9144,'ft':0.3048,'in':0.0254},
 'mass': {'kg':1.0,'g':0.001,'mg':1e-6,'t':1000.0,'lb':0.45359237,'oz':0.028349523125},
 'data': {'B':1.0,'KB':1000.0,'MB':1000.0**2,'GB':1000.0**3,'TB':1000.0**4,'KiB':1024.0,'MiB':1024.0**2,'GiB':1024.0**3},
 'time': {'s':1.0,'min':60.0,'h':3600.0,'day':86400.0,'week':604800.0},
 'speed': {'m/s':1.0,'km/h':1000/3600,'mph':0.44704,'kn':1852/3600},
 'area': {'m²':1.0,'km²':1e6,'ha':1e4,'acre':4046.8564224,'ft²':0.09290304},
 'volume': {'L':1.0,'mL':0.001,'m³':1000.0,'gal':3.785411784},
}
def convert(value, category, source, target):
    if category == 'temperature':
        celsius = {'C': value, 'F': (value-32)*5/9, 'K': value-273.15}[source]
        return {'C': celsius, 'F': celsius*9/5+32, 'K': celsius+273.15}[target]
    units = UNITS[category]
    return value * units[source] / units[target]
def categories():
    return list(UNITS) + ['temperature']
def units_for(category):
    return ['C','F','K'] if category == 'temperature' else list(UNITS[category])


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
    cats = categories()
    cat = Gtk.DropDown.new_from_strings(cats)
    value = Gtk.Entry(text='1')
    source = Gtk.DropDown.new_from_strings(units_for(cats[0]))
    target = Gtk.DropDown.new_from_strings(units_for(cats[0])); target.set_selected(1)
    result = Gtk.Label(label=''); result.add_css_class('result'); result.set_selectable(True)
    def refresh_units(*_):
        units = units_for(cats[cat.get_selected()])
        for drop in (source, target):
            drop.set_model(Gtk.StringList.new(units))
        target.set_selected(min(1, len(units)-1)); calculate()
    def calculate(*_):
        try:
            category = cats[cat.get_selected()]; units = units_for(category)
            converted = convert(float(value.get_text()), category, units[source.get_selected()], units[target.get_selected()])
            result.set_text('%.10g %s' % (converted, units[target.get_selected()]))
        except Exception as exc: result.set_text(tr('Error: ','خطأ: ') + str(exc))
    cat.connect('notify::selected', refresh_units)
    for widget in (cat, value, source, target): box.append(widget)
    button = Gtk.Button(label=tr('Convert','حوّل')); button.connect('clicked', calculate); box.append(button); box.append(result)
    calculate()

def main():
    if '--version' in sys.argv:
        print('veyrion-unit-converter 0.1.0'); return 0
    return run_app('org.veyrion.unit.converter', 'Unit Converter', 'محول الوحدات', build_ui)
if __name__ == '__main__':
    raise SystemExit(main())
