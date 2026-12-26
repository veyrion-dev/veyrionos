#!/usr/bin/env python3
"""Image Viewer — Veyrion Utilities. Original VeyrionOS app; Arabic/English GTK4 UI.
Logic is importable without GTK so it can be tested headlessly.
"""

import os
IMAGE_EXTENSIONS = {'.png','.jpg','.jpeg','.gif','.bmp','.webp','.svg','.tif','.tiff','.avif'}
def is_image(path):
    return os.path.splitext(path)[1].lower() in IMAGE_EXTENSIONS
def images_in_folder(folder):
    return sorted(os.path.join(folder, name) for name in os.listdir(folder)
                  if is_image(name) and os.path.isfile(os.path.join(folder, name)))
class ImageGallery:
    def __init__(self, images, index=0):
        self.images = list(images)
        self.index = min(max(index,0), len(self.images)-1) if self.images else 0
        self.zoom = 1.0; self.rotation = 0
    @property
    def current(self):
        return self.images[self.index] if self.images else None
    def next(self):
        if self.images: self.index = (self.index+1) % len(self.images); self.rotation = 0
        return self.current
    def previous(self):
        if self.images: self.index = (self.index-1) % len(self.images); self.rotation = 0
        return self.current
    def set_zoom(self, zoom):
        self.zoom = min(8.0, max(0.1, float(zoom))); return self.zoom
    def zoom_in(self): return self.set_zoom(self.zoom*1.25)
    def zoom_out(self): return self.set_zoom(self.zoom/1.25)
    def rotate(self, degrees=90):
        self.rotation = (self.rotation+degrees) % 360; return self.rotation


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
    from gi.repository import GLib
    try:
        import gi; gi.require_version('GdkPixbuf','2.0')
        from gi.repository import GdkPixbuf
    except Exception:
        GdkPixbuf = None
    gallery = [ImageGallery([])]; slideshow = [None]
    path = Gtk.Entry(text=os.environ.get('VEYRION_OPEN_PATH',''), placeholder_text=tr('Image or folder path','مسار صورة أو مجلد'))
    picture = Gtk.Picture(); picture.set_vexpand(True); picture.set_can_shrink(True)
    status = Gtk.Label(label=tr('Open an image or folder.','افتح صورة أو مجلدًا.'))
    def show():
        current = gallery[0].current
        if not current: return
        if GdkPixbuf is not None and gallery[0].rotation:
            try:
                pixbuf = GdkPixbuf.Pixbuf.new_from_file(current)
                rotations = {90:GdkPixbuf.PixbufRotation.CLOCKWISE,180:GdkPixbuf.PixbufRotation.UPSIDEDOWN,270:GdkPixbuf.PixbufRotation.COUNTERCLOCKWISE}
                picture.set_pixbuf(pixbuf.rotate_simple(rotations[gallery[0].rotation]))
            except Exception:
                picture.set_filename(current)
        else:
            picture.set_filename(current)
        picture.set_size_request(int(720*gallery[0].zoom), int(480*gallery[0].zoom))
        status.set_text('%d/%d  %s  %.0f%%' % (gallery[0].index+1,len(gallery[0].images),os.path.basename(current),gallery[0].zoom*100))
    def open_path(*_):
        try:
            target = os.path.expanduser(path.get_text())
            if os.path.isdir(target): images = images_in_folder(target); index = 0
            else:
                folder = os.path.dirname(os.path.abspath(target)); images = images_in_folder(folder)
                index = images.index(os.path.abspath(target)) if os.path.abspath(target) in images else 0
            gallery[0] = ImageGallery(images,index); show()
        except Exception as exc: status.set_text(str(exc))
    def toggle_slideshow(button):
        if slideshow[0] is not None:
            GLib.source_remove(slideshow[0]); slideshow[0]=None; button.set_label(tr('Slideshow','عرض شرائح'))
        else:
            def advance(): gallery[0].next(); show(); return True
            slideshow[0]=GLib.timeout_add_seconds(3,advance); button.set_label(tr('Stop slideshow','إيقاف العرض'))
    open_button=Gtk.Button(label=tr('Open','فتح')); open_button.connect('clicked',open_path)
    row=Gtk.Box(spacing=8)
    controls=[(tr('Previous','السابق'),lambda *_:(gallery[0].previous(),show())),
              (tr('Next','التالي'),lambda *_:(gallery[0].next(),show())),
              ('−',lambda *_:(gallery[0].zoom_out(),show())),
              ('+',lambda *_:(gallery[0].zoom_in(),show())),
              (tr('Rotate','تدوير'),lambda *_:(gallery[0].rotate(),show()))]
    for label,handler in controls:
        button=Gtk.Button(label=label); button.connect('clicked',handler); row.append(button)
    slide=Gtk.Button(label=tr('Slideshow','عرض شرائح')); slide.connect('clicked',toggle_slideshow); row.append(slide)
    scroll=Gtk.ScrolledWindow(); scroll.set_child(picture); scroll.set_vexpand(True)
    for widget in (path,open_button,scroll,row,status): box.append(widget)
    if path.get_text(): open_path()

def main():
    if '--version' in sys.argv:
        print('veyrion-image-viewer 0.1.0'); return 0
    return run_app('org.veyrion.image.viewer', 'Image Viewer', 'عارض الصور', build_ui, width=760, height=640)
if __name__ == '__main__':
    raise SystemExit(main())
