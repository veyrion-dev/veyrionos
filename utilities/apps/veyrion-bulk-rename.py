#!/usr/bin/env python3
"""Bulk Rename — Veyrion Utilities. Original VeyrionOS tool; Arabic/English GTK4 UI.
Logic is importable without GTK so it can be tested headlessly.
"""

import os
def planned_names(files, pattern='{name}', start=1, find='', replace=''):
    plans = []
    for index, filename in enumerate(files):
        stem, ext = os.path.splitext(filename)
        new_stem = pattern.replace('{n}', str(start+index)).replace('{name}', stem)
        if find: new_stem = new_stem.replace(find, replace)
        new_name = new_stem + ('' if '{ext}' in pattern else ext)
        new_name = new_name.replace('{ext}', ext.lstrip('.'))
        if not new_name or '/' in new_name or new_name in ('.','..'):
            raise ValueError('Invalid new name: ' + new_name)
        plans.append((filename, new_name))
    targets = [new for _old,new in plans]
    if len(set(targets)) != len(targets): raise ValueError('Duplicate target names')
    return plans
def rename_files(directory, pattern='{name}', start=1, find='', replace=''):
    files = sorted(f for f in os.listdir(directory) if os.path.isfile(os.path.join(directory,f)))
    plans = planned_names(files, pattern, start, find, replace)
    existing = set(os.listdir(directory))
    for old,new in plans:
        if new in existing and new != old: raise FileExistsError('Target exists: ' + new)
    temporary = []
    for i,(old,new) in enumerate(plans):
        if old == new: continue
        temp = '.veyrion-rename-%d.tmp' % i
        os.rename(os.path.join(directory,old), os.path.join(directory,temp)); temporary.append((temp,new))
    for temp,new in temporary:
        os.rename(os.path.join(directory,temp), os.path.join(directory,new))
    return plans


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
    directory = Gtk.Entry(placeholder_text=tr('Folder path','مسار المجلد'))
    pattern = Gtk.Entry(text='{name}-{n}')
    find = Gtk.Entry(placeholder_text=tr('Find (optional)','ابحث (اختياري)'))
    replace = Gtk.Entry(placeholder_text=tr('Replace with','استبدل بـ'))
    view = Gtk.TextView(); view.set_editable(False); view.add_css_class('mono')
    scroll = Gtk.ScrolledWindow(); scroll.set_child(view); scroll.set_vexpand(True)
    def files():
        folder = os.path.expanduser(directory.get_text())
        return folder, sorted(f for f in os.listdir(folder) if os.path.isfile(os.path.join(folder,f)))
    def preview(*_):
        try:
            _folder, names = files(); plans = planned_names(names, pattern.get_text(), 1, find.get_text(), replace.get_text())
            view.get_buffer().set_text('\n'.join('%s  →  %s' % p for p in plans))
        except Exception as exc: view.get_buffer().set_text(str(exc))
    def apply(*_):
        try:
            folder,_names = files(); rename_files(folder, pattern.get_text(), 1, find.get_text(), replace.get_text()); preview()
        except Exception as exc: view.get_buffer().set_text(str(exc))
    hint = Gtk.Label(label=tr('Pattern: {name} original name, {n} number, {ext} extension','النمط: {name} الاسم الأصلي، {n} الرقم، {ext} الامتداد'))
    preview_button = Gtk.Button(label=tr('Preview','معاينة')); preview_button.connect('clicked', preview)
    apply_button = Gtk.Button(label=tr('Rename','إعادة تسمية')); apply_button.connect('clicked', apply)
    for widget in (directory, pattern, find, replace, hint, preview_button, apply_button, scroll): box.append(widget)

def main():
    if '--version' in sys.argv:
        print('veyrion-bulk-rename 0.1.0'); return 0
    return run_app('org.veyrion.bulk.rename', 'Bulk Rename', 'إعادة تسمية جماعية', build_ui)
if __name__ == '__main__':
    raise SystemExit(main())
