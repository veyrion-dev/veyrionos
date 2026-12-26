#!/usr/bin/env python3
"""Headless logic tests for Veyrion Utilities (no GTK/display required)."""
import hashlib
import importlib.util
import os
import string
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
APPS = os.path.join(ROOT, "apps")

def load(slug):
    path = os.path.join(APPS, "veyrion-%s.py" % slug)
    spec = importlib.util.spec_from_file_location("veyrion_" + slug.replace("-", "_"), path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module

class CalculatorTests(unittest.TestCase):
    def test_arithmetic_and_functions(self):
        calc = load("calculator")
        self.assertEqual(calc.evaluate("(12+8)*3"), 60)
        self.assertEqual(calc.evaluate("2**10"), 1024)
        self.assertAlmostEqual(calc.evaluate("sqrt(81)+pi"), 9 + 3.141592653589793)
        self.assertEqual(calc.format_result(60.0), "60")
    def test_rejects_code(self):
        calc = load("calculator")
        with self.assertRaises(Exception):
            calc.evaluate("__import__('os').system('echo unsafe')")

class ConverterTests(unittest.TestCase):
    def test_conversions(self):
        conv = load("unit-converter")
        self.assertAlmostEqual(conv.convert(1, "length", "mi", "km"), 1.609344)
        self.assertAlmostEqual(conv.convert(100, "temperature", "C", "F"), 212)
        self.assertAlmostEqual(conv.convert(32, "temperature", "F", "K"), 273.15)
        self.assertAlmostEqual(conv.convert(1, "data", "GiB", "MiB"), 1024)
        self.assertAlmostEqual(conv.convert(90, "speed", "km/h", "m/s"), 25)

class PasswordTests(unittest.TestCase):
    def test_password_shape_and_entropy(self):
        gen = load("password-generator")
        password = gen.generate_password(32, True, True, True, True)
        self.assertEqual(len(password), 32)
        self.assertTrue(any(c in string.ascii_lowercase for c in password))
        self.assertTrue(any(c in string.ascii_uppercase for c in password))
        self.assertTrue(any(c in string.digits for c in password))
        self.assertGreater(gen.entropy_bits(20, 70), 120)
        with self.assertRaises(ValueError):
            gen.generate_password(20, False, False, False, False)

class HashTests(unittest.TestCase):
    def test_known_file_and_text(self):
        hasher = load("file-hash")
        expected = hashlib.sha256(b"VeyrionOS").hexdigest()
        self.assertEqual(hasher.hash_text("VeyrionOS"), expected)
        with tempfile.NamedTemporaryFile(delete=False) as handle:
            handle.write(b"VeyrionOS")
            path = handle.name
        try:
            self.assertEqual(hasher.hash_file(path, "sha256"), expected)
            self.assertTrue(hasher.hashes_match(expected.upper(), expected))
            self.assertFalse(hasher.hashes_match(expected, "0" * 64))
        finally:
            os.unlink(path)

class ColorTests(unittest.TestCase):
    def test_color_round_trip(self):
        color = load("color-picker")
        self.assertEqual(color.parse_hex("#7C3AED"), (124, 58, 237))
        self.assertEqual(color.rgb_to_hex(124, 58, 237), "#7C3AED")
        h, s, l = color.rgb_to_hsl(255, 0, 0)
        self.assertEqual((h, s, l), (0, 100, 50))
        self.assertEqual(color.hsl_to_rgb(0, 100, 50), (255, 0, 0))
        self.assertEqual(color.describe_color(124, 58, 237)["css_rgb"], "rgb(124, 58, 237)")

class RenameTests(unittest.TestCase):
    def test_preview_and_apply_in_temp_dir(self):
        rename = load("bulk-rename")
        plans = rename.planned_names(["a.txt", "b.txt"], "{name}-{n}", 5)
        self.assertEqual(plans, [("a.txt", "a-5.txt"), ("b.txt", "b-6.txt")])
        with tempfile.TemporaryDirectory() as folder:
            for name in ("old-one.txt", "old-two.txt"):
                open(os.path.join(folder, name), "w").close()
            rename.rename_files(folder, "photo-{n}", 1)
            self.assertEqual(sorted(os.listdir(folder)), ["photo-1.txt", "photo-2.txt"])
        with self.assertRaises(ValueError):
            rename.planned_names(["a.txt", "b.txt"], "same")

class DiskTests(unittest.TestCase):
    def test_scan_and_human_size(self):
        disk = load("disk-analyzer")
        self.assertEqual(disk.human_size(1500), "1.5 KB")
        with tempfile.TemporaryDirectory() as folder:
            with open(os.path.join(folder, "small.bin"), "wb") as handle:
                handle.write(b"x" * 10)
            with open(os.path.join(folder, "large.bin"), "wb") as handle:
                handle.write(b"x" * 100)
            results = disk.scan_directory(folder)
            self.assertEqual(results[0][0], 100)
            self.assertTrue(results[0][1].endswith("large.bin"))
            self.assertEqual(disk.directory_total(folder), 110)

class TimerTests(unittest.TestCase):
    def test_stopwatch_and_countdown_with_fake_clock(self):
        timer = load("timer-stopwatch")
        now = [100.0]
        clock = lambda: now[0]
        watch = timer.Stopwatch(clock)
        watch.start(); now[0] += 65.5
        self.assertAlmostEqual(watch.lap(), 65.5)
        watch.pause(); now[0] += 100
        self.assertAlmostEqual(watch.now(), 65.5)
        self.assertEqual(timer.format_duration(3661.25), "01:01:01.25")
        countdown = timer.Countdown(10, clock)
        countdown.start(); now[0] += 4
        self.assertAlmostEqual(countdown.now(), 6)
        now[0] += 10
        self.assertTrue(countdown.finished())

class FontTests(unittest.TestCase):
    def test_parse_and_filter(self):
        fonts = load("font-viewer")
        parsed = fonts.parse_fc_list("/a.ttf: Noto Sans Arabic,Noto Sans:style=Regular\n/b.ttf: DejaVu Sans:style=Book\n")
        self.assertIn("Noto Sans Arabic", parsed)
        self.assertEqual(fonts.filter_fonts(parsed, "arabic"), ["Noto Sans Arabic"])
        self.assertTrue(fonts.list_fonts())

class CharacterTests(unittest.TestCase):
    def test_search_and_info(self):
        chars = load("character-map")
        self.assertIn("★", chars.search_characters("black star"))
        self.assertIn("ب", chars.search_characters(""))
        info = chars.character_info("★")
        self.assertEqual(info["codepoint"], "U+2605")
        self.assertIn("STAR", info["name"])

class PackageTests(unittest.TestCase):
    def test_all_tools_import_without_gtk_and_have_assets(self):
        slugs = ["calculator","unit-converter","password-generator","file-hash",
                 "color-picker","bulk-rename","disk-analyzer","timer-stopwatch",
                 "font-viewer","character-map","image-viewer","video-player","music-player"]
        for slug in slugs:
            module = load(slug)
            self.assertTrue(hasattr(module, "build_ui"), slug)
            self.assertTrue(os.access(os.path.join(APPS, "veyrion-%s.py" % slug), os.X_OK), slug)
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "desktop", "veyrion-%s.desktop" % slug)), slug)
            self.assertTrue(os.path.isfile(os.path.join(ROOT, "icons", "veyrion-%s.svg" % slug)), slug)


class ImageViewerTests(unittest.TestCase):
    def test_gallery_navigation_zoom_rotate(self):
        viewer = load("image-viewer")
        with tempfile.TemporaryDirectory() as folder:
            for name in ("b.jpg", "a.png", "note.txt"):
                open(os.path.join(folder, name), "wb").close()
            images = viewer.images_in_folder(folder)
            self.assertEqual([os.path.basename(p) for p in images], ["a.png", "b.jpg"])
            gallery = viewer.ImageGallery(images)
            self.assertTrue(gallery.next().endswith("b.jpg"))
            self.assertTrue(gallery.next().endswith("a.png"))  # wraps
            self.assertTrue(gallery.previous().endswith("b.jpg"))
            self.assertEqual(gallery.set_zoom(100), 8.0)
            self.assertEqual(gallery.rotate(), 90)
            self.assertEqual(gallery.rotate(270), 0)

class VideoPlayerTests(unittest.TestCase):
    def test_subtitle_discovery_and_playback_state(self):
        player = load("video-player")
        with tempfile.TemporaryDirectory() as folder:
            video = os.path.join(folder, "movie.mp4")
            open(video, "wb").close()
            for name in ("movie.srt", "movie.ar.vtt", "other.srt"):
                open(os.path.join(folder, name), "w").close()
            found = [os.path.basename(p) for p in player.find_subtitles(video)]
            self.assertEqual(found, ["movie.ar.vtt", "movie.srt"])
        state = player.PlaybackState(); state.duration = 120
        self.assertTrue(state.toggle()); self.assertTrue(state.playing)
        self.assertEqual(state.seek(999), 120)
        self.assertEqual(state.progress, 1.0)
        self.assertEqual(state.set_volume(2), 1.0)
        self.assertEqual(player.format_time(3661), "01:01:01")

class MusicPlayerTests(unittest.TestCase):
    def test_playlist_navigation_shuffle_repeat_cover(self):
        import random
        music = load("music-player")
        with tempfile.TemporaryDirectory() as folder:
            for name in ("b.mp3", "a.flac", "cover.jpg", "note.txt"):
                open(os.path.join(folder, name), "wb").close()
            tracks = music.audio_in_folder(folder)
            self.assertEqual([os.path.basename(p) for p in tracks], ["a.flac", "b.mp3"])
            self.assertTrue(music.find_cover_art(tracks[0]).endswith("cover.jpg"))
            playlist = music.Playlist(tracks, repeat=True, rng=random.Random(1))
            self.assertTrue(playlist.next().endswith("b.mp3"))
            self.assertTrue(playlist.next().endswith("a.flac"))  # repeat wraps
            self.assertTrue(playlist.previous().endswith("b.mp3"))  # history
            # synthetic ID3v2.3 APIC frame
            image=b'\xff\xd8fake-jpeg'
            body=b'\x00image/jpeg\x00\x03\x00'+image
            frame=b'APIC'+len(body).to_bytes(4,'big')+b'\x00\x00'+body
            header=b'ID3\x03\x00\x00'+bytes([(len(frame)>>21)&0x7f,(len(frame)>>14)&0x7f,(len(frame)>>7)&0x7f,len(frame)&0x7f])
            tagged=os.path.join(folder,'tagged.mp3')
            with open(tagged,'wb') as handle: handle.write(header+frame)
            self.assertEqual(music.extract_id3_cover(tagged),image)
            self.assertTrue(playlist.toggle_shuffle())
            current = playlist.current
            self.assertNotEqual(playlist.next(), current)

if __name__ == "__main__":
    unittest.main(verbosity=2)
