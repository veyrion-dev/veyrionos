#!/usr/bin/env python3
"""Timer & Stopwatch — Veyrion Utilities. Original VeyrionOS tool; Arabic/English GTK4 UI.
Logic is importable without GTK so it can be tested headlessly.
"""

import time
def format_duration(seconds):
    seconds = max(0.0, float(seconds)); hours = int(seconds//3600)
    minutes = int((seconds%3600)//60); secs = seconds%60
    return '%02d:%02d:%05.2f' % (hours, minutes, secs)
class Stopwatch:
    def __init__(self, clock=time.monotonic):
        self.clock = clock; self.started = None; self.elapsed = 0.0; self.laps = []
    def start(self):
        if self.started is None: self.started = self.clock()
    def pause(self):
        if self.started is not None:
            self.elapsed += self.clock()-self.started; self.started = None
    def reset(self): self.started = None; self.elapsed = 0.0; self.laps = []
    def now(self): return self.elapsed + (self.clock()-self.started if self.started is not None else 0.0)
    def lap(self):
        value = self.now(); self.laps.append(value); return value
class Countdown:
    def __init__(self, duration, clock=time.monotonic):
        self.duration = float(duration); self.clock = clock; self.started = None; self.remaining = float(duration)
    def start(self):
        if self.started is None: self.started = self.clock()
    def pause(self):
        self.remaining = self.now(); self.started = None
    def now(self):
        if self.started is None: return max(0.0, self.remaining)
        return max(0.0, self.remaining-(self.clock()-self.started))
    def finished(self): return self.now() <= 0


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
    watch = Stopwatch(); countdown = [Countdown(300)]
    display = Gtk.Label(label=format_duration(0)); display.add_css_class('title')
    laps = Gtk.Label(label='')
    minutes = Gtk.SpinButton.new_with_range(1, 1440, 1); minutes.set_value(5)
    mode = [tr('Stopwatch','ساعة إيقاف')]
    status = Gtk.Label(label=mode[0])
    def tick():
        value = watch.now() if mode[0] == tr('Stopwatch','ساعة إيقاف') else countdown[0].now()
        display.set_text(format_duration(value)); return True
    GLib.timeout_add(100, tick)
    row = Gtk.Box(spacing=8)
    start = Gtk.Button(label=tr('Start','ابدأ'))
    pause = Gtk.Button(label=tr('Pause','إيقاف مؤقت'))
    reset = Gtk.Button(label=tr('Reset','تصفير'))
    lap = Gtk.Button(label=tr('Lap','لفة'))
    def do_start(*_):
        if mode[0] == tr('Stopwatch','ساعة إيقاف'): watch.start()
        else:
            if countdown[0].finished(): countdown[0] = Countdown(minutes.get_value()*60)
            countdown[0].start()
    start.connect('clicked', do_start)
    pause.connect('clicked', lambda *_: watch.pause() if mode[0] == tr('Stopwatch','ساعة إيقاف') else countdown[0].pause())
    reset.connect('clicked', lambda *_: (watch.reset(), laps.set_text(''), countdown.__setitem__(0, Countdown(minutes.get_value()*60))))
    lap.connect('clicked', lambda *_: laps.set_text(laps.get_text() + format_duration(watch.lap()) + '\n'))
    for button in (start,pause,reset,lap): row.append(button)
    switch = Gtk.Button(label=tr('Switch timer/stopwatch','بدّل المؤقت/ساعة الإيقاف'))
    def do_switch(*_):
        mode[0] = tr('Timer','المؤقت') if mode[0] == tr('Stopwatch','ساعة إيقاف') else tr('Stopwatch','ساعة إيقاف')
        status.set_text(mode[0])
    switch.connect('clicked', do_switch)
    for widget in (status, display, minutes, row, switch, laps): box.append(widget)

def main():
    if '--version' in sys.argv:
        print('veyrion-timer-stopwatch 0.1.0'); return 0
    return run_app('org.veyrion.timer.stopwatch', 'Timer & Stopwatch', 'المؤقت وساعة الإيقاف', build_ui)
if __name__ == '__main__':
    raise SystemExit(main())
