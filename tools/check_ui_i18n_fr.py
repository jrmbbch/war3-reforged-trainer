"""Check that every backend interface text with an English version also has a French one.

Run with the project's Python from the repository root:

    python tools/check_ui_i18n_fr.py

Exits with status 1 and lists the Chinese source texts that have English but no French, and
the French entries whose placeholders differ from the English text.
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import war3_ui_i18n as i18n  # noqa: E402

PLACEHOLDER = re.compile(r"\{[^{}]*\}|%[sdf]")


def main() -> int:
    english = i18n._EN_TRANSLATIONS
    french = i18n._FR_TRANSLATIONS
    missing = [key for key in english if key not in french]
    extra = [key for key in french if key not in english]
    mismatched = [
        key for key in english
        if key in french and sorted(PLACEHOLDER.findall(english[key])) != sorted(PLACEHOLDER.findall(french[key]))
    ]
    for title, keys in (("Missing French", missing), ("French without English", extra),
                        ("Placeholders differ", mismatched)):
        for key in keys:
            print(f"{title}: {key!r}")
    if missing or extra or mismatched:
        return 1
    print(f"backend French ok ({len(french)} texts, {len(i18n._FR_BY_ENGLISH)} English-keyed texts)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
