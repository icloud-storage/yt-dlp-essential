import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from PIL import Image
from pypdf import PdfReader, PdfWriter

from yt_essential import convert, ui


def ffmpeg(*args):
    subprocess.run(['ffmpeg', '-v', 'error', '-y', *args], check=True)


class Convert(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name).resolve()
        for name in ('step', 'fail'):
            quiet = mock.patch.object(ui, name)
            quiet.start()
            self.addCleanup(quiet.stop)

    def run_to(self, target, *paths):
        def choose(title, options, default=1):
            return next(i for i, o in enumerate(options) if o.split()[0] in (target.upper(), target))
        with mock.patch.object(ui, 'choose', choose):
            return convert.run(list(paths))

    def test_dragged_paths(self):
        spaced = self.dir / 'my file.txt'
        spaced.write_text('x')
        escaped = str(spaced).replace(' ', '\\ ')
        for raw in (str(spaced), f'"{spaced}"', f"'{spaced}' ") + ((escaped,) if escaped.startswith('/') else ()):
            self.assertEqual(convert.parse_paths(raw), [spaced], raw)
        self.assertEqual(convert.parse_paths('youtube.com/watch?v=1'), [])

    def test_video_and_audio(self):
        video = self.dir / 'v.mp4'
        ffmpeg('-f', 'lavfi', '-i', 'testsrc=size=65x48:duration=1', '-f', 'lavfi', '-i', 'sine=duration=1',
               '-shortest', str(video))
        for target in ('mkv', 'mov', 'webm', 'mp3', 'm4a', 'flac', 'wav', 'opus', 'ogg'):
            with self.subTest(target):
                self.assertEqual(self.run_to(target, video), 0)
                self.assertGreater((self.dir / f'v.{target}').stat().st_size, 0)
        self.assertEqual(self.run_to('mp4', self.dir / 'v.webm'), 0)
        self.assertTrue((self.dir / 'v (2).mp4').is_file())          # the original is kept

    def test_audio_keeps_cover(self):
        cover, song = self.dir / 'c.jpg', self.dir / 's.mp3'
        Image.new('RGB', (32, 32), 'red').save(cover)
        ffmpeg('-f', 'lavfi', '-i', 'sine=duration=1', '-i', str(cover), '-map', '0', '-map', '1',
               '-c:v', 'copy', '-disposition:v', 'attached_pic', str(song))
        for target in ('m4a', 'flac'):
            with self.subTest(target):
                self.assertEqual(self.run_to(target, song), 0)
                self.assertEqual(convert.kind_of(self.dir / f's.{target}'), 'audio')
                streams = convert._streams(self.dir / f's.{target}')
                self.assertTrue(any(s['codec_type'] == 'video' for s in streams))

    def test_images(self):
        picture = self.dir / 'p.png'
        Image.new('RGBA', (20, 10), (0, 0, 0, 0)).save(picture)
        for target in ('jpg', 'webp', 'tiff', 'bmp', 'pdf'):
            with self.subTest(target):
                self.assertEqual(self.run_to(target, picture), 0)
                self.assertTrue((self.dir / f'p.{target}').is_file())
        with Image.open(self.dir / 'p.jpg') as jpg:
            self.assertGreater(jpg.getpixel((1, 1))[0], 250)          # transparent became white

    def test_merge_pdf_folder_in_natural_order(self):
        folder = self.dir / 'pages'
        folder.mkdir()
        for number in (1, 2, 10):
            writer = PdfWriter()
            writer.add_blank_page(width=100 + number, height=100)
            with open(folder / f'{number}.pdf', 'wb') as f:
                writer.write(f)
        self.assertEqual(self.run_to('Merge', folder), 0)
        widths = [int(p.mediabox.width) for p in PdfReader(self.dir / 'pages.pdf').pages]
        self.assertEqual(widths, [101, 102, 110])

    def test_default_order(self):
        names = ['b.pdf', '10 end.pdf', 'a.pdf', '2 middle.pdf', '1.pdf']
        ordered = sorted((Path(n) for n in names), key=convert.default_order)
        self.assertEqual([p.name for p in ordered], ['1.pdf', '2 middle.pdf', '10 end.pdf', 'a.pdf', 'b.pdf'])

    def test_manual_order(self):
        files = [Path('a'), Path('b'), Path('c')]
        self.assertEqual(convert.reorder(files, '3, 1,2'), [Path('c'), Path('a'), Path('b')])
        self.assertEqual(convert.reorder(files, '3'), [Path('c'), Path('a'), Path('b')])
        for wrong in ('4', '0', '1,1', 'x', '²'):
            self.assertIsNone(convert.reorder(files, wrong), wrong)

    def test_merge_in_manual_order(self):
        for number in (1, 2, 3):
            writer = PdfWriter()
            writer.add_blank_page(width=100 + number, height=100)
            with open(self.dir / f'{number}.pdf', 'wb') as f:
                writer.write(f)
        choices = iter([1, 0])                  # set the order, then merge
        with mock.patch.object(ui, 'choose', lambda *a: next(choices)), \
                mock.patch.object(ui, 'ask', return_value='3,1'), mock.patch.object(ui, 'say'):
            self.assertEqual(convert.run([self.dir / f'{n}.pdf' for n in (2, 1, 3)]), 0)
        widths = [int(p.mediabox.width) for p in PdfReader(self.dir / 'merged.pdf').pages]
        self.assertEqual(widths, [103, 101, 102])


if __name__ == '__main__':
    unittest.main()
