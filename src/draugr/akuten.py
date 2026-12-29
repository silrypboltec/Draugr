"""Reads Akuma Tenshi (.AKUTEN) files by the rules of NaitreHUD's config.AKUTEN; see AKUTEN.md there."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

NAME = r"[A-Za-z_][A-Za-z0-9_.]*"
SPAN_RE = re.compile(rf"`[^`]+`|!:=(?P<ref>{NAME})=:!|!:=(?P<var>{NAME})=(?P<value>.*?)=:!|!:\.(?P<list>{NAME})=(?P<items>.*?)\.:!|(?P<bad>!:[=.].*)")
REF_RE = re.compile(rf"!:=(?P<ref>{NAME})=:!|\$(?P<short>[A-Za-z0-9_]+)|\$\{{(?P<braced>[A-Za-z0-9_]+)\}}")
BLOCK_RE = re.compile(rf"!:<[ \t]*(?P<name>{NAME}):(?P<kind>\S+)\s*")
MAX_DEPTH = 8
TIMEOUT = 2  # seconds


class AkutenError(Exception):
    pass


@dataclass
class Item:
    type: str  # "var", "list" or "function"
    value: str
    where: str  # file:line, for messages
    lang: str = ""


def _split(items: str) -> list[str]:
    return [item for part in items.split(",") if (item := part.strip())]


def _is_language(kind: str) -> bool:
    return kind in ("sh", "bash", "python", "py") or ("/" not in kind and shutil.which(kind) is not None)


class Document:
    def __init__(self, path: Path) -> None:
        self.items: dict[str, Item] = {}  # a later definition replaces an earlier one
        self.errors: list[str] = []
        self._outputs: dict[str, str | None] = {}
        self._read(path, 0)

    def error(self, where: str, message: object) -> None:
        self.errors.append(f"{where}: {message}")

    def _define(self, name: str, item: Item) -> None:
        self.items.pop(name, None)
        self.items[name] = item
        self._outputs.clear()

    def _read(self, path: Path, depth: int) -> None:
        lines = [line.rstrip("\r") for line in path.read_text(encoding="utf-8", errors="replace").split("\n")]
        code = False
        i = 0
        while i < len(lines):
            line, where = lines[i], f"{path}:{i + 1}"
            i += 1
            if line.startswith("```"):
                code = not code
            elif code or line.lstrip().startswith(";;"):
                continue
            elif not line.startswith("!:<"):
                self._scan(line, where, path, depth)
            elif not (block := BLOCK_RE.fullmatch(line)):
                self.error(where, "expected !:< name:kind")
            else:
                end = next((j for j in range(i, len(lines)) if lines[j].strip() == ">:!"), None)
                if end is None:
                    self.error(where, "no line with >:! ends this block")
                    continue
                if _is_language(block["kind"]):
                    self._define(block["name"], Item("function", "\n".join(lines[i:end]) + "\n", where, block["kind"]))
                else:
                    self.error(where, f"unknown kind of block \"{block['kind']}\"")
                i = end + 1

    def _scan(self, line: str, where: str, path: Path, depth: int) -> None:
        for m in SPAN_RE.finditer(line):
            if m["bad"]:
                self.error(where, f"expected !:=name=value=:! or !:.name=item, item.:!: {m['bad']}")
            elif name := m["var"] or m["list"]:
                item = Item("var", m["value"], where) if m["var"] else Item("list", m["items"], where)
                if name == "include":
                    self._include(item, path, depth)
                else:
                    self._define(name, item)

    def _include(self, item: Item, path: Path, depth: int) -> None:
        try:
            names = _split(self.expand(item.value))
        except AkutenError as err:
            self.error(item.where, err)
            return
        for name in names:
            file = path.parent / (Path.home() / name[2:] if name.startswith("~/") else name)
            if file.suffix.lower() != ".akuten":
                self.error(item.where, f"{file} is not an .AKUTEN file")
            elif depth >= MAX_DEPTH:
                self.error(item.where, f"too many files including each other: {name}")
            else:
                try:
                    self._read(file, depth + 1)
                except OSError as err:
                    self.error(item.where, f"cannot read {file}: {err.strerror}")

    def expand(self, text: str, depth: int = 0, keep: bool = False) -> str:
        """Replaces references by what they stand for. A $name that is not defined stays, it is most likely meant for the
        shell. With keep, functions do not run and stay references."""

        def replace(m: re.Match) -> str:
            name = m["ref"] or m["short"] or m["braced"]
            if depth >= MAX_DEPTH:
                return m[0]
            if (item := self.items.get(name)) is None:
                if m["ref"]:
                    raise AkutenError(f"nothing is called {name}")
                return m[0]
            if item.type == "function":
                return f"!:={name}=:!" if keep else self._output(name, item)
            if item.type == "list":
                return ", ".join(self._list(item, depth + 1, keep))
            return self.expand(item.value, depth + 1, keep)

        return REF_RE.sub(replace, text)

    def _list(self, item: Item, depth: int = 0, keep: bool = False) -> list[str]:
        out = []
        for name in _split(item.value):  # an item may be the name of a variable
            var = self.items.get(name)
            out.append(self.expand(var.value if var and var.type == "var" else name, depth, keep))
        return out

    def value(self, item: Item) -> str:
        return (", ".join(self._list(item)) if item.type == "list" else self.expand(item.value)).strip()

    def _output(self, name: str, function: Item) -> str:
        if name not in self._outputs:
            self._outputs[name] = self._run(function)
        output = self._outputs[name]
        if output is None:
            raise AkutenError(f"the function {name} failed or took over {TIMEOUT} seconds")
        return output

    def _run(self, function: Item) -> str | None:
        bash = function.lang in ("sh", "bash")
        env, code = dict(os.environ), function.value
        for name, item in self.items.items():
            if item.type == "var":
                env[name] = self.expand(item.value, keep=True)
            elif item.type == "list":
                items = self._list(item, keep=True)
                env[name] = "\n".join(items)
                if bash and "." not in name:
                    quoted = " ".join("'" + i.replace("'", "'\\''") + "'" for i in items)
                    code = f"{name}=({quoted})\n{code}"
        program = "bash" if bash else "python3" if function.lang in ("python", "py") else function.lang
        try:
            done = subprocess.run([program, "-"], input=code, env=env, stdout=subprocess.PIPE, text=True, timeout=TIMEOUT)
        except (OSError, ValueError, subprocess.TimeoutExpired) as err:
            print(f"draugr: {function.where}: {err}", file=sys.stderr)
            return None
        return done.stdout.rstrip() if done.returncode == 0 else None
