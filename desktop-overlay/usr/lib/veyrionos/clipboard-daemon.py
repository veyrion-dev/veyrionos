#!/usr/bin/env python3
"""Poll Wayland clipboard, keep text history (max 50)."""
import subprocess, time, json, os
HOME = os.path.expanduser('~')
F = HOME + '/.local/share/veyrion/clipboard.json'
os.makedirs(os.path.dirname(F), exist_ok=True)
last = ''
while True:
    try:
        r = subprocess.run(['wl-paste', '--no-newline'], capture_output=True,
                           text=True, timeout=3)
        txt = r.stdout.strip()
        if txt and txt != last and len(txt) < 10000:
            last = txt
            try: items = json.load(open(F))
            except Exception: items = []
            items = [txt] + [i for i in items if i != txt]
            json.dump(items[:50], open(F, 'w'))
    except Exception:
        pass
    time.sleep(2)
