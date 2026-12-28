import os
import sqlite3
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from yt_essential import cli, gallery, login, ui
from yt_essential.engine import Plan, Session, output_template

INSTALLER = Path(__file__).resolve().parent.parent / 'install.sh'


class FileNames(unittest.TestCase):
    def test_id_and_quality_keep_downloads_apart(self):
        best = output_template(Plan(outdir=Path('.')))
        low = output_template(Plan(outdir=Path('.'), height=720))
        self.assertIn('%(id)', best)
        self.assertNotEqual(best, low)

    def test_audio_quality(self):
        a = output_template(Plan(outdir=Path('.'), kind='audio', audio_quality='192'))
        b = output_template(Plan(outdir=Path('.'), kind='audio', audio_quality='320'))
        self.assertNotEqual(a, b)

    def test_fragments_within_one_second(self):
        a = output_template(Plan(outdir=Path('.'), fragment=(10.2, 20)))
        b = output_template(Plan(outdir=Path('.'), fragment=(10.8, 20)))
        self.assertNotEqual(a, b)


class GalleryCount(unittest.TestCase):
    def test_fallback_urls_are_not_counted(self):
        out = 'https://a/1.jpg\n| https://a/1-small.jpg\nhttps://a/2.jpg\n'
        done = subprocess.CompletedProcess([], 0, stdout=out, stderr='')
        with mock.patch.object(gallery.subprocess, 'run', return_value=done):
            self.assertEqual(gallery.count_items('https://a')[0], 2)


class RussianLayout(unittest.TestCase):
    def test_hot_keys(self):
        self.assertEqual([ui.latin_key(k) for k in 'йгмщолнт'], list('quvojkyn'))
        self.assertEqual(ui.latin_key('Й'), 'Q')

    def test_other_keys(self):
        self.assertEqual(ui.latin_key('²'), 'other')       # isdigit() but not a number
        self.assertEqual(ui.latin_key('up'), 'up')
        self.assertIsNone(ui.latin_key(None))


class Login(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        env = mock.patch.dict(os.environ, {'YTES_CONFIG_DIR': tmp.name})
        env.start()
        self.addCleanup(env.stop)
        # the Windows CI console is cp1252 and cannot print the UI symbols
        quiet = mock.patch.object(ui, 'step')
        quiet.start()
        self.addCleanup(quiet.stop)

    def sign_in(self):
        login.profile_dir().mkdir()
        db = sqlite3.connect(login.profile_dir() / 'cookies.sqlite')
        db.execute('CREATE TABLE moz_cookies (name TEXT, host TEXT)')
        db.execute("INSERT INTO moz_cookies VALUES ('LOGIN_INFO', '.youtube.com')")
        db.commit()
        db.close()

    def test_used_only_for_youtube_when_signed_in(self):
        session = Session()
        self.assertFalse(cli.use_login(session, 'https://youtu.be/x'))
        self.sign_in()
        self.assertFalse(cli.use_login(session, 'https://notyoutube.com/x'))
        self.assertTrue(cli.use_login(session, 'https://www.youtube.com/watch?v=x'))
        self.assertFalse(cli.use_login(session, 'https://youtu.be/x'))      # no endless retry
        opts = session.base_opts(None)
        self.assertEqual(opts['cookiesfrombrowser'], ('firefox', str(login.profile_dir())))

    def test_logout(self):
        self.sign_in()
        self.assertEqual(login.run(['--logout']), 0)
        self.assertFalse(login.is_logged_in())


@unittest.skipUnless(os.name == 'posix', 'bash installer')
class Installer(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name)

    def run_installer(self, *args, **extra):
        env = {**os.environ, 'HOME': str(self.home), **extra}
        return subprocess.run(['bash', str(INSTALLER), *args], env=env, capture_output=True, text=True)

    def test_uninstall_keeps_foreign_files(self):
        keep = self.home / 'Documents' / 'important'
        keep.parent.mkdir()
        keep.write_text('x')
        (keep.parent / 'venv').mkdir()          # not a virtual environment
        r = self.run_installer('--uninstall', '--yes', YTES_HOME=str(keep.parent))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(keep.exists())
        self.assertTrue((keep.parent / 'venv').exists())

    def test_refresh_rewrites_only_service_files(self):
        root = self.home / '.yt-essential'
        root.mkdir()
        (root / 'essndelete.sh').write_text('old')
        r = self.run_installer('--refresh')
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn('main "$@"; exit', (root / 'essndelete.sh').read_text())
        self.assertTrue((self.home / '.local' / 'bin' / 'essndelete').exists())
        self.assertFalse((root / 'venv').exists())

    def fake_brew(self):
        bin_dir = self.home / 'fake'
        bin_dir.mkdir()
        brew = bin_dir / 'brew'
        brew.write_text('#!/bin/sh\necho "$@" >> "$HOME/brew.log"\n')
        brew.chmod(0o755)
        return f'{bin_dir}{os.pathsep}{os.environ["PATH"]}'

    def test_uninstall_removes_only_recorded_packages_and_keeps_downloads(self):
        video = self.home / 'Downloads' / 'yt-essential' / 'clip.mp4'
        video.parent.mkdir(parents=True)
        video.write_text('x')
        (self.home / '.yt-essential').mkdir()
        (self.home / '.yt-essential' / 'brew-packages').write_text('ffmpeg\n')
        rc = self.home / '.zshrc'
        rc.write_text('alias a=b\nexport PATH="/x:$PATH"  # yt-dlp essential\n')
        r = self.run_installer('--uninstall', '--yes', PATH=self.fake_brew())
        self.assertEqual(r.returncode, 0, r.stderr)
        log = (self.home / 'brew.log').read_text()
        self.assertIn('uninstall --formula ffmpeg', log)
        self.assertNotIn('uninstall --formula deno', log)
        self.assertEqual(rc.read_text(), 'alias a=b\n')
        self.assertTrue(video.exists())
        self.assertFalse((self.home / '.yt-essential').exists())


if __name__ == '__main__':
    unittest.main()
