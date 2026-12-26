#!/usr/bin/env python3
"""Video Player — Veyrion Utilities. Original VeyrionOS app; Arabic/English GTK4 UI.
Logic is importable without GTK so it can be tested headlessly.
"""

import os
VIDEO_EXTENSIONS = {'.mp4','.mkv','.webm','.mov','.avi','.m4v','.ogv','.mpg','.mpeg'}
SUBTITLE_EXTENSIONS = ('.srt','.vtt','.ass','.ssa')
def is_video(path):
    return os.path.splitext(path)[1].lower() in VIDEO_EXTENSIONS
def find_subtitles(video_path):
    folder = os.path.dirname(os.path.abspath(video_path))
    stem = os.path.splitext(os.path.basename(video_path))[0]
    found = []
    if os.path.isdir(folder):
        for name in sorted(os.listdir(folder)):
            base, ext = os.path.splitext(name)
            if ext.lower() in SUBTITLE_EXTENSIONS and (base == stem or base.startswith(stem+'.')):
                found.append(os.path.join(folder,name))
    return found
def format_time(seconds):
    seconds = max(0,int(seconds or 0)); return '%02d:%02d:%02d' % (seconds//3600,(seconds%3600)//60,seconds%60)
class PlaybackState:
    def __init__(self):
        self.playing=False; self.position=0.0; self.duration=0.0; self.volume=1.0; self.muted=False
    def play(self): self.playing=True
    def pause(self): self.playing=False
    def toggle(self): self.playing=not self.playing; return self.playing
    def seek(self, seconds):
        self.position=min(max(0.0,float(seconds)), self.duration if self.duration else float(seconds)); return self.position
    def set_volume(self, volume):
        self.volume=min(1.0,max(0.0,float(volume))); self.muted=self.volume==0; return self.volume
    @property
    def progress(self):
        return self.position/self.duration if self.duration else 0.0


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
    state=PlaybackState(); stream=[None]
    path=Gtk.Entry(text=os.environ.get('VEYRION_OPEN_PATH',''), placeholder_text=tr('Video file path','مسار ملف الفيديو'))
    video=Gtk.Video(); video.set_vexpand(True); video.set_autoplay(False)
    status=Gtk.Label(label=tr('Open a video file.','افتح ملف فيديو.'))
    subtitle_status=Gtk.Label(label='')
    progress=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,1,0.001); progress.set_hexpand(True)
    volume=Gtk.Scale.new_with_range(Gtk.Orientation.HORIZONTAL,0,1,0.01); volume.set_value(1)
    seeking=[False]
    def open_video(*_):
        try:
            target=os.path.expanduser(path.get_text())
            media=Gtk.MediaFile.new_for_file(Gio.File.new_for_path(target)); stream[0]=media
            video.set_media_stream(media); media.set_volume(state.volume)
            subtitles=find_subtitles(target)
            subtitle_status.set_text((tr('Subtitles found: ','وُجدت ترجمات: ')+', '.join(os.path.basename(s) for s in subtitles)) if subtitles else tr('No sidecar subtitles found.','لا توجد ترجمات جانبية.'))
        except Exception as exc: status.set_text(str(exc))
    def toggle(*_):
        if stream[0] is None: open_video()
        if stream[0] is not None:
            if state.toggle(): stream[0].play()
            else: stream[0].pause()
    def tick():
        if stream[0] is not None and not seeking[0]:
            state.duration=stream[0].get_duration()/1000000 if stream[0].get_duration() else 0
            state.position=stream[0].get_timestamp()/1000000
            progress.set_value(state.progress)
            status.set_text('%s / %s' % (format_time(state.position),format_time(state.duration)))
        return True
    GLib.timeout_add(500,tick)
    def seek(scale):
        if stream[0] is not None and state.duration:
            seeking[0]=True; stream[0].seek(int(scale.get_value()*state.duration*1000000)); seeking[0]=False
    progress.connect('value-changed',seek)
    volume.connect('value-changed',lambda s:(state.set_volume(s.get_value()),stream[0] and stream[0].set_volume(state.volume)))
    row=Gtk.Box(spacing=8)
    open_button=Gtk.Button(label=tr('Open','فتح')); open_button.connect('clicked',open_video)
    play=Gtk.Button(label=tr('Play/Pause','تشغيل/إيقاف')); play.connect('clicked',toggle)
    full=Gtk.Button(label=tr('Fullscreen','ملء الشاشة')); full.connect('clicked',lambda *_:win.fullscreen())
    for button in (open_button,play,full): row.append(button)
    for widget in (path,video,progress,row,Gtk.Label(label=tr('Volume','الصوت')),volume,status,subtitle_status): box.append(widget)
    if path.get_text(): open_video()

def main():
    if '--version' in sys.argv:
        print('veyrion-video-player 0.1.0'); return 0
    return run_app('org.veyrion.video.player', 'Video Player', 'مشغل الفيديو', build_ui, width=760, height=640)
if __name__ == '__main__':
    raise SystemExit(main())
