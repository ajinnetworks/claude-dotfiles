"""Set a default root-level `model` in ~/.codex/config.toml if none is set.

Usage: python3 codex-default-model.py <model> [config_path]

TOML rule: a key written after a [table] header belongs to that table, so a
plain append can land inside an existing table. This script inserts the key at
the very top of the file, which is always the root table, and only when the
root has no `model` yet. An unparseable file is left untouched (exit 2).
"""
import json
import pathlib
import sys
import tomllib

EXIT_OK, EXIT_USAGE, EXIT_UNPARSEABLE = 0, 1, 2


def main(argv: list[str]) -> int:
    if len(argv) not in (2, 3) or not argv[1]:
        print(__doc__.strip().splitlines()[2], file=sys.stderr)
        return EXIT_USAGE
    model = argv[1]
    path = pathlib.Path(argv[2]) if len(argv) == 3 else pathlib.Path.home() / ".codex" / "config.toml"

    text = path.read_text(encoding="utf-8") if path.exists() else ""
    try:
        config = tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        print(f"{path}: not valid TOML, left unchanged ({exc})", file=sys.stderr)
        return EXIT_UNPARSEABLE

    if "model" in config:
        print(f"{path}: root model already set ({config['model']!r})")
        return EXIT_OK

    line = f"model = {json_string(model)}\n"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(line + text, encoding="utf-8")
    assert tomllib.loads(path.read_text(encoding="utf-8")).get("model") == model
    print(f"{path}: root model set to {model!r}")
    return EXIT_OK


def json_string(value: str) -> str:
    """TOML basic strings share JSON's escaping for the characters that matter here."""
    return json.dumps(value, ensure_ascii=False)


if __name__ == "__main__":
    sys.exit(main(sys.argv))
