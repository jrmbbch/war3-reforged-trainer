"""Check that every backend interface text with an English version also has a French one.

Run with the project's Python from the repository root:

    python tools/check_ui_i18n_fr.py

Exits with status 1 and lists the Chinese source texts that have English but no French, the
French entries whose placeholders differ from the English text, and the Chinese exception
messages raised in war3_*.py and war3_services/*.py that error dialogs cannot translate whole:
a fixed message needs an exact entry in English and in French, a message built with an f-string
needs a template (its fields numbered {0}, {1}… in order of appearance).
"""
import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import war3_ui_i18n as i18n  # noqa: E402

PLACEHOLDER = re.compile(r"\{[^{}]*\}|%[sdf]")
CJK = re.compile("[一-鿿]")


def _template_key(node: ast.JoinedStr) -> str:
    """The template key of an f-string: its fixed text with each field replaced by {0}, {1}…"""

    parts, field = [], 0
    for value in node.values:
        if isinstance(value, ast.Constant):
            parts.append(value.value)
        else:
            parts.append("{%d}" % field)
            field += 1
    return "".join(parts)


def raised_messages() -> tuple[dict[str, str], dict[str, str]]:
    """Chinese literals used in raise statements: fixed texts and f-string templates, with a location."""

    fixed, templates = {}, {}

    def visit(node: ast.AST, where: str) -> None:
        if isinstance(node, ast.JoinedStr):
            key = _template_key(node)
            if CJK.search(key):
                templates.setdefault(key, f"{where}:{node.lineno}")
            return
        if isinstance(node, ast.Constant) and isinstance(node.value, str) and CJK.search(node.value):
            fixed.setdefault(node.value, f"{where}:{node.lineno}")
        for child in ast.iter_child_nodes(node):
            visit(child, where)

    files = sorted([*ROOT.glob("war3_*.py"), *ROOT.glob("war3_services/*.py")])
    for path in files:
        tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
        where = path.relative_to(ROOT).as_posix()
        for node in ast.walk(tree):
            if isinstance(node, ast.Raise) and node.exc is not None:
                visit(node.exc, where)
    return fixed, templates


def main() -> int:
    english = i18n._EN_TRANSLATIONS
    french = i18n._FR_TRANSLATIONS
    missing = [key for key in english if key not in french]
    extra = [key for key in french if key not in english]
    mismatched = [
        key for key in english
        if key in french and sorted(PLACEHOLDER.findall(english[key])) != sorted(PLACEHOLDER.findall(french[key]))
    ]
    en_templates, fr_templates = i18n._EN_ERROR_TEMPLATES, i18n._FR_ERROR_TEMPLATES
    mismatched += [
        key for key in en_templates
        if key in fr_templates and not (
            sorted(PLACEHOLDER.findall(key)) == sorted(PLACEHOLDER.findall(en_templates[key]))
            == sorted(PLACEHOLDER.findall(fr_templates[key])))
    ]
    extra += [key for key in fr_templates if key not in en_templates]
    fixed, templates = raised_messages()
    raised = [(f"Raised message without English ({where})", text) for text, where in fixed.items()
              if text not in english]
    raised += [(f"Raised message without French ({where})", text) for text, where in fixed.items()
               if text not in french]
    raised += [(f"Raised f-string without English template ({where})", key) for key, where in templates.items()
               if key not in en_templates]
    raised += [(f"Raised f-string without French template ({where})", key) for key, where in templates.items()
               if key not in fr_templates]
    for title, keys in (("Missing French", missing), ("French without English", extra),
                        ("Placeholders differ", mismatched)):
        for key in keys:
            print(f"{title}: {key!r}")
    for title, key in raised:
        print(f"{title}: {key!r}")
    if missing or extra or mismatched or raised:
        return 1
    print(f"backend French ok ({len(french)} texts, {len(i18n._FR_BY_ENGLISH)} English-keyed texts, "
          f"{len(fixed)} raised messages, {len(templates)} raised f-string templates)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
