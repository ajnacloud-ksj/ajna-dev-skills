"""Build the UI starting files of an eval case from the Ajna UI template.

The UI template is not public, so the eval cases do not carry copies of it. A maintainer with
access runs the cases with AJNA_UI_TEMPLATE set to a local checkout of ajna-app-ui-template
(its main branch). place-files.sh calls this script after it copies the case's own files.

    python3 tools/ui_fixture.py <case>/ui-fixture.json <app folder>

ui-fixture.json:
    {"entity": "plants",                      # copy the template's items feature, renamed
     "edits": [{"file": "ui/src/...", "old": "...", "new": "..."}]}   # exact, each old once
"""
import json, os, re, sys

RENAMES = (("ITEMS", "PLANTS"), ("ITEM", "PLANT"), ("Items", "Plants"), ("Item", "Plant"),
           ("items", "plants"), ("item", "plant"))
SOURCES = ("src/features/items", "src/pages/items")


def library_names(text):
    """Names imported from packages (not @/ or relative) that contain 'item': keep them."""
    names = set()
    for m in re.finditer(r"import\s*(?:type\s*)?\{([^}]*)\}\s*from\s*\"(?!@/|\.)[^\"]+\"", text):
        names.update(n for n in re.findall(r"[A-Za-z_][A-Za-z0-9_]*", m.group(1)) if "item" in n.lower())
    return names


def rename(text, keep=()):
    tokens = {}
    for i, name in enumerate(sorted(keep, key=len, reverse=True)):
        tokens[f"\x00{i}\x00"] = name
        text = text.replace(name, f"\x00{i}\x00")
    for a, b in RENAMES:
        text = text.replace(a, b)
    for tok, name in tokens.items():
        text = text.replace(tok, name)
    return text


def main(spec_path, app):
    template = os.environ.get("AJNA_UI_TEMPLATE")
    if not template or not os.path.isdir(os.path.join(template, "src")):
        sys.exit("Set AJNA_UI_TEMPLATE to a local checkout of ajna-app-ui-template (main).")
    spec = json.load(open(spec_path))
    if spec.get("entity") == "plants":
        for src in SOURCES:
            for dirpath, _, files in os.walk(os.path.join(template, src)):
                for name in files:
                    if ".test." in name:
                        continue
                    rel = os.path.relpath(os.path.join(dirpath, name), template)
                    text = open(os.path.join(template, rel)).read()
                    out = os.path.join(app, "ui", rename(rel))
                    os.makedirs(os.path.dirname(out), exist_ok=True)
                    open(out, "w").write(rename(text, library_names(text)))
    for edit in spec.get("edits", []):
        path = os.path.join(app, edit["file"])
        if not os.path.exists(path):
            src = os.path.join(template, edit["file"].removeprefix("ui/"))
            os.makedirs(os.path.dirname(path), exist_ok=True)
            open(path, "w").write(open(src).read())
        text = open(path).read()
        if text.count(edit["old"]) != 1:
            sys.exit(f"{edit['file']}: the text to change is not there exactly once")
        open(path, "w").write(text.replace(edit["old"], edit["new"]))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
