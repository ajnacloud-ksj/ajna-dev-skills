"""Checks for the public skills repository (Python standard library only).

Run:  python3 -m unittest discover -s tests -v

1. Every skills/<name>/SKILL.md has front matter with `name` (equal to its folder), a
   `description` and `metadata.min_sdk` (a version such as 8.3.0, or `any`).
2. Every SKILL.md stays under the line limit.
3. Every relative Markdown link points to a file that exists.
4. The plugin files are valid JSON and name the plugin.
5. No file holds private content: 12-digit numbers (account ids), cloud access key ids, cloud
   resource names, private keys, tokens, personal mail addresses, or internal names.

The patterns are built from parts, so this file does not match itself.
"""
from __future__ import annotations

import json
import re
import unittest
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
SKILLS = ROOT / "skills"
MAX_SKILL_LINES = 300
MAX_DESCRIPTION = 1024
TEXT_SUFFIXES = {".md", ".json", ".py", ".txt", ".yml", ".yaml", ".toml", ".cfg", ".ini", ""}
SKIP_DIRS = {".git", "__pycache__", ".claude", "node_modules"}

_NAME = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
_VERSION = re.compile(r"^(any|\d+\.\d+(\.\d+)?)$")
_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")

#: Mail domains that documentation may use (reserved for examples or tests).
_ALLOWED_MAIL_DOMAINS = {"example.com", "example.org", "example.net", "test.local",
                         "users.invalid", "anthropic.com"}


def _p(*parts: str) -> str:
    return "".join(parts)


#: (rule name, compiled pattern). Each match is a failure.
PRIVATE_PATTERNS: List[Tuple[str, "re.Pattern[str]"]] = [
    ("12-digit number (an account id?)", re.compile(r"(?<![\d.])\d{12}(?![\d.])")),
    ("cloud access key id", re.compile(_p("AK", "IA") + r"[0-9A-Z]{0,16}")),
    ("cloud resource name", re.compile(_p("arn", ":", "aws"), re.IGNORECASE)),
    ("personal mail domain", re.compile(_p("@", "gmail"), re.IGNORECASE)),
    ("private key", re.compile(_p("BEGIN ", r"[A-Z ]*", "PRIVATE ", "KEY"))),
    ("GitHub token", re.compile(_p("gh", "[pousr]", "_") + r"[A-Za-z0-9]{20,}")),
    ("GitHub token", re.compile(_p("github", "_pat_") + r"[A-Za-z0-9_]{20,}")),
    ("Slack token", re.compile(_p("xox", "[abprs]", "-") + r"[A-Za-z0-9-]{10,}")),
    ("internal name", re.compile("|".join([
        _p("tri", "viz"), _p("code", "artifact"), _p("code", "build"), _p("pul", "umi"),
        _p("first", "-org"), _p("can", "ary"), _p("ajna", r"\.", "cloud"),
        _p("samagra", r"\."), _p("varah", r"\."), _p("cock", "pit"),
        _p("developers", r"\."),
    ]), re.IGNORECASE)),
    ("storage detail", re.compile("|".join([
        _p("amazon", "aws"), _p(r"\bs", "3", r"\."), _p("buck", "et"), _p("bo", "to3"),
    ]), re.IGNORECASE)),
    ("customer name", re.compile("|".join([
        _p("pal", "oma"), _p("tak", "sha"), _p("hyd", "riya"), _p("plant", ".?", "manager"),
    ]), re.IGNORECASE)),
]

_MAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")


#: Rules that only forbid WORDS (names), not secrets. Eval graders under ``evals/`` must name
#: what they forbid (a storage word, a customer name), so these rules skip eval files; every secret rule
#: still applies there.
WORD_RULES = frozenset({"internal name", "storage detail", "customer name"})


def scan_text(text: str, *, eval_file: bool = False) -> List[str]:
    """Every private-content finding in ``text``, as ``"<rule>: <match>"``."""
    found = [f"{rule}: {m.group(0)}" for rule, pattern in PRIVATE_PATTERNS
             if not (eval_file and rule in WORD_RULES)
             for m in pattern.finditer(text)]
    for m in _MAIL.finditer(text):
        domain = m.group(1).lower()
        if domain not in _ALLOWED_MAIL_DOMAINS:
            found.append(f"mail address: {m.group(0)}")
    return found


def parse_front_matter(text: str) -> Optional[Dict[str, object]]:
    """The front matter of a SKILL.md as a dict (a small YAML subset: ``key: value`` and one
    nested map level). None when the file has no front matter."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return None
    try:
        end = lines.index("---", 1)
    except ValueError:
        return None
    data: Dict[str, object] = {}
    parent: Optional[str] = None
    for raw in lines[1:end]:
        if not raw.strip() or raw.lstrip().startswith("#"):
            continue
        indented = raw.startswith((" ", "\t"))
        key, _, value = raw.strip().partition(":")
        value = value.strip().strip('"').strip("'")
        if indented and parent is not None:
            nested = data.setdefault(parent, {})
            if isinstance(nested, dict):
                nested[key.strip()] = value
            continue
        parent = key.strip() if not value else None
        data[key.strip()] = value if value else {}
    return data


def text_files() -> List[Path]:
    out = []
    for path in sorted(ROOT.rglob("*")):
        if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
            continue
        if path.is_file() and path.suffix in TEXT_SUFFIXES:
            out.append(path)
    return out


def skill_files() -> List[Path]:
    return sorted(SKILLS.glob("*/SKILL.md"))


class ScannerSelfTest(unittest.TestCase):
    """The scanner catches what it must, and passes what it must."""

    def test_catches_private_patterns(self):
        samples = [
            "account " + "1234" + "5678" + "9012",
            _p("AK", "IA") + "ABCDEFGHIJKLMNOP",
            _p("arn", ":aws:", "iam::role/x"),
            "mail me at someone" + _p("@", "gmail") + ".com",
            "-----" + _p("BEGIN ", "RSA ", "PRIVATE ", "KEY") + "-----",
            _p("gh", "p_") + "a" * 30,
            "go to " + _p("tri", "viz") + ".example",
            "a person" + "@" + "company.io",
            "the " + _p("cock", "pit") + " screen",
            "files in a " + _p("buck", "et"),
            "https://x." + _p("s", "3.") + "example",
            "x." + _p("amazon", "aws") + ".com",
            "import " + _p("bo", "to3"),
            "customer " + _p("pal", "oma"),
            _p("Plant", " ", "Manager") + " app",
            _p("plant", "-", "manager") + "-backend",
            "built by " + _p("Tak", "sha"),
            _p("hyd", "riya") + " org",
            "https://" + _p("developers", ".") + "example",
        ]
        for sample in samples:
            with self.subTest(sample=sample):
                self.assertTrue(scan_text(sample), sample)

    def test_passes_clean_text(self):
        clean = ("Send mail to ops@example.com. Version 8.11.0. A 13-digit time "
                 "1735430400000 and a 10-digit one 1735430400. Co-Authored-By: Claude "
                 "<noreply@anthropic.com>")
        self.assertEqual(scan_text(clean), [])

    def test_eval_files_keep_secret_rules(self):
        self.assertEqual(scan_text("No " + _p("buck", "et") + " name", eval_file=True), [])
        self.assertTrue(scan_text(_p("AK", "IA") + "ABCDEFGHIJKLMNOP", eval_file=True))
        self.assertTrue(scan_text("No " + _p("buck", "et") + " name"))

    def test_front_matter_parser(self):
        text = ("---\nname: x-y\ndescription: Does x.\nmetadata:\n  min_sdk: \"8.3.0\"\n---\n"
                "# Body\n")
        fm = parse_front_matter(text)
        self.assertEqual(fm["name"], "x-y")
        self.assertEqual(fm["metadata"], {"min_sdk": "8.3.0"})
        self.assertIsNone(parse_front_matter("# no front matter\n"))


class SkillFilesTest(unittest.TestCase):

    def test_there_are_skills(self):
        self.assertTrue(skill_files(), "no skills/<name>/SKILL.md found")

    def test_front_matter(self):
        for path in skill_files():
            with self.subTest(skill=path.parent.name):
                fm = parse_front_matter(path.read_text(encoding="utf-8"))
                self.assertIsNotNone(fm, "no front matter")
                name = fm.get("name")
                self.assertIsInstance(name, str)
                self.assertRegex(name, _NAME)
                self.assertEqual(name, path.parent.name, "name must equal the folder name")
                desc = fm.get("description")
                self.assertIsInstance(desc, str)
                self.assertTrue(desc.strip(), "empty description")
                self.assertLessEqual(len(desc), MAX_DESCRIPTION)
                meta = fm.get("metadata")
                self.assertIsInstance(meta, dict, "metadata map missing")
                self.assertIn("min_sdk", meta)
                self.assertRegex(meta["min_sdk"], _VERSION)

    def test_skill_length(self):
        for path in skill_files():
            with self.subTest(skill=path.parent.name):
                lines = len(path.read_text(encoding="utf-8").splitlines())
                self.assertLessEqual(lines, MAX_SKILL_LINES,
                                     f"{lines} lines: move details to references/")

    def test_relative_links_resolve(self):
        for path in ROOT.rglob("*.md"):
            if any(part in SKIP_DIRS for part in path.relative_to(ROOT).parts):
                continue
            for target in _LINK.findall(path.read_text(encoding="utf-8")):
                if re.match(r"^[a-z]+:", target) or target.startswith("#"):
                    continue
                file_part = target.split("#", 1)[0]
                with self.subTest(file=str(path.relative_to(ROOT)), link=target):
                    self.assertTrue((path.parent / file_part).exists(), "broken link")


class PluginFilesTest(unittest.TestCase):

    def test_plugin_json(self):
        data = json.loads((ROOT / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(data["name"], "ajna-dev-skills")
        self.assertTrue(data.get("description"))

    def test_marketplace_json(self):
        data = json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text(
            encoding="utf-8"))
        self.assertEqual(data["name"], "ajna-dev-skills")
        self.assertEqual([p["name"] for p in data["plugins"]], ["ajna-dev-skills"])


class PublicContentTest(unittest.TestCase):

    def test_no_private_content(self):
        findings = []
        for path in text_files():
            eval_file = "evals" in path.relative_to(ROOT).parts
            for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
                for hit in scan_text(line, eval_file=eval_file):
                    findings.append(f"{path.relative_to(ROOT)}:{line_no}: {hit}")
        self.assertEqual(findings, [], "\n".join(findings))


if __name__ == "__main__":
    unittest.main()
