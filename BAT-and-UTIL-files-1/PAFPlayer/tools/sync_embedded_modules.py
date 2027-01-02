"""Sync editable src/PAFPlayer_*.py feature modules into PAFPlayer.py's _PAF_BUNDLED_SOURCES."""
from __future__ import annotations

import ast
from pathlib import Path
import sys


def offset(text: str, lineno: int, column: int) -> int:
    lines = text.splitlines(keepends=True)
    line = lines[lineno - 1]
    character_column = len(line.encode("utf-8")[:column].decode("utf-8"))
    return sum(len(item) for item in lines[: lineno - 1]) + character_column


def sync_module(target_py: Path, module_name: str, source_path: Path) -> str:
    text = target_py.read_text(encoding="utf-8")
    tree = ast.parse(text, filename=str(target_py))
    value_node = None
    last_bundled_assign = None
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if (
                    isinstance(target, ast.Subscript)
                    and isinstance(target.value, ast.Name)
                    and target.value.id == "_PAF_BUNDLED_SOURCES"
                    and isinstance(target.slice, ast.Constant)
                    and isinstance(target.slice.value, str)
                ):
                    last_bundled_assign = node
                    if target.slice.value == module_name:
                        value_node = node.value
                        break
        if value_node is not None:
            break
    if value_node is None:
        for node in tree.body:
            if not isinstance(node, ast.Assign):
                continue
            if not any(isinstance(t, ast.Name) and t.id == "_PAF_BUNDLED_SOURCES" for t in node.targets):
                continue
            if not isinstance(node.value, ast.Dict):
                continue
            for key, value in zip(node.value.keys, node.value.values):
                if isinstance(key, ast.Constant) and key.value == module_name:
                    value_node = value
                    break
            if value_node is not None:
                break

    replacement = repr(source_path.read_text(encoding="utf-8"))
    if value_node is not None:
        start = offset(text, value_node.lineno, value_node.col_offset)
        end = offset(text, value_node.end_lineno, value_node.end_col_offset)
        updated = text[:start] + replacement + text[end:]
        target_py.write_text(updated, encoding="utf-8", newline="")
        return f"updated {module_name}"

    if last_bundled_assign is None:
        raise RuntimeError("Could not locate _PAF_BUNDLED_SOURCES assignments in " + str(target_py))
    insert_at = offset(text, last_bundled_assign.end_lineno, last_bundled_assign.end_col_offset)
    newline = "\r\n" if "\r\n" in text[:4096] else "\n"
    addition = f"{newline}{newline}_PAF_BUNDLED_SOURCES[{module_name!r}] = {replacement}"
    updated = text[:insert_at] + addition + text[insert_at:]
    target_py.write_text(updated, encoding="utf-8", newline="")
    return f"added {module_name}"


def main() -> int:
    root = Path(__file__).resolve().parents[1]
    target = root / "PAFPlayer.py"
    names = sys.argv[1:] or ["PAFPlayer_taglib", "PAFPlayer_playlist_window"]
    for name in names:
        src = root / "src" / f"{name}.py"
        if not src.is_file():
            raise SystemExit(f"Missing source module: {src}")
        status = sync_module(target, name, src)
        print(f"Synced {src.name} -> {target.name} ({status})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
