"""python -m unittest discover tests   (with src on PYTHONPATH)"""

import contextlib
import io
import os
import socket
import tempfile
import threading
import unittest
from dataclasses import replace
from pathlib import Path
from unittest import mock

from draugr import install, mango, shake

MONITORS = b'{"monitors":[{"x":0,"y":0,"width":1920,"height":1080},{"x":1920,"y":200,"width":1280,"height":720}]}\n'


class Mango(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def serve(self, replies: dict[bytes, bytes]) -> str:
        path = str(self.dir / "sock")
        server = socket.socket(socket.AF_UNIX)
        self.addCleanup(server.close)
        server.bind(path)
        server.listen()

        def loop():
            with contextlib.suppress(OSError):
                while True:
                    conn, _ = server.accept()
                    with conn:
                        conn.sendall(replies.get(conn.recv(100), b'{"success":false,"error":"unknown command"}\n'))

        threading.Thread(target=loop, daemon=True).start()
        return path

    def test_cursor(self):
        path = self.serve({b"get cursorpos\n": b'{"x":2000.5,"y":500,"monitor":"B"}\n', b"get all-monitors\n": MONITORS})
        self.assertEqual(mango.cursor(path), (2000.5, 500, None))
        self.assertEqual(mango.cursor_y_on_monitor(path), 300)

    def test_no_cursor(self):
        self.assertIsNone(mango.cursor_y_on_monitor(self.serve({})))
        self.assertIsNone(mango.cursor(str(self.dir / "nothing")))

    def test_shake_button(self):
        for left, want in ((b',"left_button":true', True), (b',"left_button":false', False), (b"", None)):
            with self.subTest(left), tempfile.TemporaryDirectory(dir=self.dir) as d, mock.patch.object(self, "dir", Path(d)):
                path = self.serve({b"get cursorpos\n": b'{"x":1,"y":2' + left + b"}\n"})
                detector = shake.ShakeDetector(lambda *_: None)
                self.assertEqual(detector._poll_mango(path), (1, 2))
                self.assertIs(detector.button_down, want)

    def test_shake_unsupported(self):
        with mock.patch.dict(os.environ, {"MANGO_INSTANCE_SIGNATURE": self.serve({})}, clear=True):
            self.assertFalse(shake.ShakeDetector(lambda *_: None).start())

    def install(self, t: install.Target) -> str:
        t = replace(t, main=self.dir / t.main.name, snippet=self.dir / t.snippet.name)
        out = io.StringIO()
        with mock.patch.object(install, "target", return_value=t), \
                mock.patch.object(install, "write_default"), contextlib.redirect_stdout(out):
            self.assertEqual(install.run([]), 0)
        self.assertNotIn("{", t.snippet.read_text())
        return out.getvalue()

    def test_install_once(self):
        for t in (install.MANGO, install.NAITRE):
            main = self.dir / t.main.name
            main.write_text("mine")
            self.install(t)
            self.install(t)
            self.assertEqual(main.read_text(), f"mine\n\n{t.source_line}\n")

    def test_install_leaves_missing_config_missing(self):
        self.assertIn(install.NAITRE.source_line, self.install(install.NAITRE))
        self.assertFalse((self.dir / "config.AKUTEN").exists())

    def test_target(self):
        path = self.serve({})
        for env, want in (({}, install.HYPRLAND), ({"MANGO_INSTANCE_SIGNATURE": path}, install.MANGO),
                          ({"MANGO_INSTANCE_SIGNATURE": path, "NAITRE_INSTANCE_SIGNATURE": path}, install.NAITRE)):
            with mock.patch.dict(os.environ, env, clear=True):
                self.assertIs(install.target(), want)


if __name__ == "__main__":
    unittest.main()
