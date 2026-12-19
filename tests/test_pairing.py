"""Regression tests for stable bookmarks; no real secrets or devices are used."""
import os
import tempfile
import threading
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

import gradelink as gl
import pairing
import gradelink_usb as usb

class PairingTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)
        self.usb_path = pairing.token_path('usb', self.directory)
        self.wifi_path = pairing.token_path('wifi', self.directory)

    def test_persistent_private_mode_keys(self):
        a = pairing.load_or_create_token(self.usb_path)
        b = pairing.load_or_create_token(self.wifi_path)
        self.assertRegex(a, r'^[A-Za-z0-9_-]{32}$')
        self.assertRegex(b, r'^[A-Za-z0-9_-]{32}$')
        self.assertNotEqual(a, b)
        self.assertEqual(pairing.load_or_create_token(self.usb_path), a)
        self.assertEqual(pairing.load_or_create_token(self.wifi_path), b)
        with patch.dict(os.environ, {'LOCALAPPDATA': str(self.directory)}):
            self.assertEqual(pairing.token_path('usb'), self.directory/'GradeLink'/'pairing'/'usb.key')

    def test_missing_and_corrupt_keys(self):
        for raw in (b'', b'wrong', b'\xff'*32, b'a'*33):
            with self.subTest(raw=raw):
                self.usb_path.write_bytes(raw)
                token = pairing.load_or_create_token(self.usb_path)
                self.assertRegex(token, r'^[A-Za-z0-9_-]{32}$')
                self.assertEqual(self.usb_path.read_bytes(), token.encode('ascii'))

    def test_rotation_persists(self):
        original = pairing.load_or_create_token(self.usb_path)
        wifi = pairing.load_or_create_token(self.wifi_path)
        updated = pairing.rotate_token(self.usb_path)
        self.assertNotEqual(original, updated)
        self.assertEqual(pairing.load_or_create_token(self.usb_path), updated)
        self.assertEqual(pairing.load_or_create_token(self.wifi_path), wifi)

    def test_atomic_write_failure_preserves_existing(self):
        original = pairing.load_or_create_token(self.usb_path)
        with patch.object(pairing.os, 'replace', side_effect=PermissionError('simulated failure')):
            with self.assertRaises(PermissionError):
                pairing.rotate_token(self.usb_path)
            with self.assertRaises(PermissionError):
                pairing.load_or_create_token(self.wifi_path)
        self.assertEqual(pairing.load_or_create_token(self.usb_path), original)
        self.assertFalse(self.wifi_path.exists())
        self.assertEqual(list(self.directory.iterdir()), [self.usb_path])

    def test_stable_usb_url_and_reconnect(self):
        def desktop():
            return SimpleNamespace(ip='127.0.0.1', server=SimpleNamespace(
                server_port=8767, token=pairing.load_or_create_token(self.usb_path)), url=Mock())
        first, restarted = desktop(), desktop()
        gl.Desktop.update_link(first)
        gl.Desktop.update_link(restarted)
        link = first.url.set.call_args.args[0]
        self.assertTrue(link.startswith('http://127.0.0.1:8767/#'))
        self.assertEqual(restarted.url.set.call_args.args[0], link)
        for _ in range(2):
            with patch.object(usb, 'run', side_effect=['device','ABCD','', '', '']) as run:
                usb.connect('adb', link)
                self.assertIn(link, run.call_args.args)

    def test_desktop_rotation_and_cancel(self):
        old = pairing.load_or_create_token(self.usb_path)
        desktop = SimpleNamespace(
            usb_busy=False, usb_mode=True, root=Mock(), ctrl=SimpleNamespace(lock=threading.RLock()),
            server=SimpleNamespace(token=old, pairing_path=self.usb_path, preview=Mock()),
            disable=Mock(), update_link=Mock(), status=Mock()
        )
        with patch.object(gl.messagebox, 'askyesno', return_value=False):
            gl.Desktop.rotate(desktop)
        self.assertEqual(desktop.server.token, old)
        desktop.disable.assert_not_called()
        with patch.object(gl.messagebox, 'askyesno', return_value=True), patch.object(gl.messagebox, 'showerror'):
            with patch.object(gl, 'rotate_token', side_effect=PermissionError):
                gl.Desktop.rotate(desktop)
            self.assertEqual(desktop.server.token, old)
            desktop.update_link.assert_not_called()
            gl.Desktop.rotate(desktop)
        self.assertNotEqual(desktop.server.token, old)
        self.assertEqual(desktop.server.token, pairing.load_or_create_token(self.usb_path))
        desktop.disable.assert_called()
        desktop.server.preview.stop.assert_called()
        desktop.update_link.assert_called_once()

if __name__ == '__main__':
    unittest.main()
