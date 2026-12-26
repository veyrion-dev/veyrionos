# Veyrion Utilities

Original small GTK4 utilities for VeyrionOS, in Arabic and English with a
glass identity. Each app is a standalone Python file; its logic can be
imported and tested without GTK or a display.

أدوات صغيرة أصلية لـVeyrionOS بواجهة GTK4 زجاجية بالعربية والإنجليزية.
كل تطبيق ملف Python مستقل، ومنطقه قابل للاختبار دون واجهة رسومية.

## Apps

| App | التطبيق | Command |
|---|---|---|
| Calculator | آلة حاسبة | `veyrion-calculator` |
| Unit Converter | محول الوحدات | `veyrion-unit-converter` |
| Password Generator | مولد كلمات السر | `veyrion-password-generator` |
| File Hash (SHA256 etc.) | بصمة الملفات | `veyrion-file-hash` |
| Color Picker | منتقي الألوان | `veyrion-color-picker` |
| Bulk Rename | إعادة تسمية جماعية | `veyrion-bulk-rename` |
| Disk Analyzer | محلل مساحة القرص | `veyrion-disk-analyzer` |
| Timer & Stopwatch | المؤقت وساعة الإيقاف | `veyrion-timer-stopwatch` |
| Font Viewer | عارض الخطوط | `veyrion-font-viewer` |
| Character Map | خريطة الرموز | `veyrion-character-map` |
| Image Viewer | عارض الصور | `veyrion-image-viewer` |
| Video Player | مشغل الفيديو | `veyrion-video-player` |
| Music Player | مشغل الموسيقى | `veyrion-music-player` |

Media notes: image viewer supports folder navigation, zoom, rotation and
slideshow. Video uses GTK4 `Gtk.Video`/`Gtk.MediaFile` (GStreamer backend
where available), with play/pause, seek bar, volume, fullscreen and sidecar
subtitle discovery (`.srt`/`.vtt`/`.ass` next to the video; rendering of
sidecar subtitles depends on the media backend and is not yet proven in a
graphical session). Music supports playlists, next/previous, shuffle,
repeat, folder cover art and embedded ID3 APIC cover extraction.

## Install (current user, no root)

```sh
./install.sh
veyrion-calculator
VEYRION_LANG=ar veyrion-calculator
```

Requirements: Python 3, PyGObject with GTK4. Font Viewer uses `fc-list`
when available. Video/music playback needs GTK4 media backends/GStreamer
plugins for the file formats used.

## Tests

```sh
python3 tests/test_utilities.py
```

See `TEST-RESULTS.md` for the recorded run and honest graphical-testing
limits.
