#!/usr/bin/env python3
"""Music Player — Veyrion Utilities. Original VeyrionOS app; Arabic/English GTK4 UI.
Logic is importable without GTK so it can be tested headlessly.
"""

import os, random
AUDIO_EXTENSIONS = {'.mp3','.flac','.ogg','.opus','.wav','.m4a','.aac','.wma'}
COVER_NAMES = ('cover.jpg','cover.png','folder.jpg','folder.png','album.jpg','album.png','front.jpg','front.png')
def is_audio(path):
    return os.path.splitext(path)[1].lower() in AUDIO_EXTENSIONS
def audio_in_folder(folder):
    return sorted(os.path.join(folder,name) for name in os.listdir(folder)
                  if is_audio(name) and os.path.isfile(os.path.join(folder,name)))
def find_cover_art(track_path):
    folder=os.path.dirname(os.path.abspath(track_path))
    for name in COVER_NAMES:
        candidate=os.path.join(folder,name)
        if os.path.isfile(candidate): return candidate
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            if os.path.splitext(name)[1].lower() in ('.jpg','.jpeg','.png'):
                return os.path.join(folder,name)
    return None
def extract_id3_cover(path):
    """Return embedded ID3v2 APIC image bytes, or None. Minimal parser, no deps."""
    try:
        with open(path,'rb') as handle: data=handle.read(2*1024*1024)
    except OSError:
        return None
    if len(data)<10 or data[:3]!=b'ID3': return None
    major=data[3]
    size=((data[6]&0x7f)<<21)|((data[7]&0x7f)<<14)|((data[8]&0x7f)<<7)|(data[9]&0x7f)
    pos=10; end=min(len(data),10+size)
    while pos+10<=end:
        frame=data[pos:pos+4]
        if frame.strip(b'\x00')==b'': break
        raw=data[pos+4:pos+8]
        if major==4:
            frame_size=((raw[0]&0x7f)<<21)|((raw[1]&0x7f)<<14)|((raw[2]&0x7f)<<7)|(raw[3]&0x7f)
        else:
            frame_size=int.from_bytes(raw,'big')
        body=data[pos+10:pos+10+frame_size]
        if frame==b'APIC' and len(body)>3:
            encoding=body[0]
            mime_end=body.find(b'\x00',1)
            if mime_end<0: return None
            rest=body[mime_end+2:]  # picture type byte follows MIME terminator
            if encoding in (1,2):
                desc_end=rest.find(b'\x00\x00')
                if desc_end<0: return None
                return rest[desc_end+2:] or None
            desc_end=rest.find(b'\x00')
            if desc_end<0: return None
            return rest[desc_end+1:] or None
        pos += 10+frame_size
    return None

class Playlist:
    def __init__(self, tracks, shuffle=False, repeat=False, rng=None):
        self.tracks=list(tracks); self.index=0 if self.tracks else -1
        self.shuffle=shuffle; self.repeat=repeat; self.rng=rng or random.Random()
        self.history=[]
    @property
    def current(self):
        return self.tracks[self.index] if 0 <= self.index < len(self.tracks) else None
    def next(self):
        if not self.tracks: return None
        self.history.append(self.index)
        if self.shuffle and len(self.tracks)>1:
            choices=[i for i in range(len(self.tracks)) if i != self.index]
            self.index=self.rng.choice(choices)
        elif self.index+1 < len(self.tracks): self.index+=1
        elif self.repeat: self.index=0
        else: self.index=len(self.tracks)-1
        return self.current
    def previous(self):
        if not self.tracks: return None
        if self.history: self.index=self.history.pop()
        elif self.index>0: self.index-=1
        elif self.repeat: self.index=len(self.tracks)-1
        return self.current
    def toggle_shuffle(self): self.shuffle=not self.shuffle; return self.shuffle
    def toggle_repeat(self): self.repeat=not self.repeat; return self.repeat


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
    from gi.repository import Gio, GLib
    playlist=[Playlist([])]; stream=[None]; playing=[False]
    path=Gtk.Entry(text=os.environ.get('VEYRION_OPEN_PATH',''), placeholder_text=tr('Music file or folder path','مسار ملف موسيقى أو مجلد'))
    cover=Gtk.Picture(); cover.set_size_request(240,240); cover.set_can_shrink(True)
    status=Gtk.Label(label=tr('Open music to build a playlist.','افتح موسيقى لبناء قائمة تشغيل.'))
    view=Gtk.TextView(); view.set_editable(False)
    scroll=Gtk.ScrolledWindow(); scroll.set_child(view); scroll.set_vexpand(True)
    def refresh():
        lines=[]
        for i,track in enumerate(playlist[0].tracks):
            lines.append(('▶ ' if i==playlist[0].index else '   ')+os.path.basename(track))
        view.get_buffer().set_text('\n'.join(lines))
        current=playlist[0].current
        if current:
            status.set_text(os.path.basename(current))
            art=find_cover_art(current)
            if art: cover.set_filename(art)
            else:
                embedded=extract_id3_cover(current)
                if embedded:
                    cache=os.path.join(os.path.expanduser('~/.cache'),'veyrion-music-cover')
                    os.makedirs(os.path.dirname(cache),exist_ok=True)
                    with open(cache,'wb') as handle: handle.write(embedded)
                    cover.set_filename(cache)
    def load_current(autoplay=False):
        current=playlist[0].current
        if not current: return
        stream[0]=Gtk.MediaFile.new_for_file(Gio.File.new_for_path(current))
        if autoplay: stream[0].play(); playing[0]=True
        refresh()
    def open_path(*_):
        try:
            target=os.path.expanduser(path.get_text())
            if os.path.isdir(target): tracks=audio_in_folder(target)
            else:
                folder=os.path.dirname(os.path.abspath(target)); tracks=audio_in_folder(folder)
            playlist[0]=Playlist(tracks,shuffle=playlist[0].shuffle,repeat=playlist[0].repeat)
            if os.path.isfile(target) and os.path.abspath(target) in tracks:
                playlist[0].index=tracks.index(os.path.abspath(target))
            load_current()
        except Exception as exc: status.set_text(str(exc))
    def toggle(*_):
        if stream[0] is None: load_current()
        if stream[0] is not None:
            playing[0]=not playing[0]
            if playing[0]: stream[0].play()
            else: stream[0].pause()
    row=Gtk.Box(spacing=8)
    buttons=[(tr('Open','فتح'),open_path),
             (tr('Previous','السابق'),lambda *_:(playlist[0].previous(),load_current(playing[0]))),
             (tr('Play/Pause','تشغيل/إيقاف'),toggle),
             (tr('Next','التالي'),lambda *_:(playlist[0].next(),load_current(playing[0]))),
             (tr('Shuffle','خلط'),lambda b:b.set_label(tr('Shuffle: ','الخلط: ')+(tr('on','يعمل') if playlist[0].toggle_shuffle() else tr('off','متوقف')))),
             (tr('Repeat','تكرار'),lambda b:b.set_label(tr('Repeat: ','التكرار: ')+(tr('on','يعمل') if playlist[0].toggle_repeat() else tr('off','متوقف'))))]
    for label,handler in buttons:
        button=Gtk.Button(label=label); button.connect('clicked',handler); row.append(button)
    for widget in (path,cover,status,row,scroll): box.append(widget)
    if path.get_text(): open_path()

def main():
    if '--version' in sys.argv:
        print('veyrion-music-player 0.1.0'); return 0
    return run_app('org.veyrion.music.player', 'Music Player', 'مشغل الموسيقى', build_ui, width=760, height=640)
if __name__ == '__main__':
    raise SystemExit(main())
