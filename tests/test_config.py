import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from draugr import config


class ConfigFile(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def load(self, text: str) -> tuple[config.Config, str]:
        file = self.dir / "config.AKUTEN"
        file.write_text(text)
        err = io.StringIO()
        with mock.patch.object(config, "CONFIG_FILE", file), contextlib.redirect_stderr(err):
            return config.load(), err.getvalue()

    def test_generated_file(self):
        cfg, err = self.load(config.DEFAULT_CONFIG)
        self.assertEqual(err, "")
        self.assertEqual((cfg.shake_reversals, cfg.shake_travel, cfg.shake_window_ms), (1, 10, 100))
        cfg.shake_reversals, cfg.shake_travel, cfg.shake_window_ms = 4, 40, 600
        self.assertEqual(cfg, config.Config())
        for name in config.OPTIONS | config.COLORS:
            self.assertRegex(config.DEFAULT_CONFIG, rf"(?m)^!:[=.]{name}=")

    def test_missing_file(self):
        with mock.patch.object(config, "CONFIG_FILE", self.dir / "none.AKUTEN"):
            self.assertEqual(config.load(), config.Config())

    def test_syntax(self):
        (self.dir / "more.AKUTEN").write_text("!:=panel.radius=9=:!\n")
        cfg, err = self.load(
            "Prose, `!:=panel.width=1=:!` !:=panel.width=400=:! and !:=shake.enable=No=:! in one line\r\n"
            ";; !:=panel.width=2=:!\n```\n!:=panel.width=3=:!\n```\n"
            "!:=mono=Fira Code=:!\n!:.fonts=mono, serif.:!\n!:=font.family=$fonts=:!\n"
            "!:=color.accent=${red}=:!\n!:=red=#ff0000=:!\n!:.color.text=!:=red=:!.:!\n"
            "!:.include=more.AKUTEN.:!\n!:=panel.edge=right=:!\n!:=panel.edge=left=:!\n"
        )
        self.assertEqual(err, "")
        self.assertEqual((cfg.width, cfg.shake, cfg.radius, cfg.edge), (400, False, 9, "left"))
        self.assertEqual((cfg.font, cfg.palette.accent, cfg.palette.fg), ("Fira Code, serif", "#ff0000", "#ff0000"))

    def test_functions(self):
        cfg, err = self.load(
            "!:.sizes=100, it's.:!\n!:=base=20=:!\n"
            '!:< size:sh\n  [ "${sizes[1]}" = "it\'s" ] && echo $((base + ${sizes[0]}))\n>:!\n'
            f"!:< unused:sh\n  touch {self.dir}/ran\n>:!\n"
            "!:< broken:sh\n  exit 1\n>:!\n"
            "!:=panel.width=$size=:!\n!:=panel.radius=$broken=:!\n"
        )
        self.assertEqual((cfg.width, cfg.radius), (120, 6))
        self.assertIn("the function broken failed", err)
        self.assertFalse((self.dir / "ran").exists())

    def test_mistakes_are_skipped(self):
        cfg, err = self.load(
            "!:=panel.width=wide=:!\n!:=color.accent=red=:!\n!:=panel.edge=top=:!\n!:=no.option=1=:!\n!:=panel.radius=2\n"
            "!:.include=config.AKUTEN.:!\n!:.color.text=!:=nobody=:!.:!\n!:< apps:keys\n  Alt + q -> close\n>:!\n!:=font.size=14=:!\n"
        )
        self.assertEqual(cfg, config.Config(font_size=14))
        for text in (":1: panel.width needs a whole number", ":2: color.accent needs a color", ":3: panel.edge needs right or left",
                     ":4: unknown option", ":5: expected", "nothing is called nobody", "including each other", 'unknown kind of block "keys"'):
            self.assertIn(text, err)


if __name__ == "__main__":
    unittest.main()
