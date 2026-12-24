"""The commands of Codemap's adapter contract."""
import json
import os
import re
import sys

from . import VERSION, edges, signatures
from .files import is_source, list_files

USAGE = "usage: codemap-adapter-python <describe|edges|signatures> [--root <dir>]"


def _values(argv, name):
    if f"--{name}" not in argv:
        return None
    values = []
    for arg in argv[argv.index(f"--{name}") + 1:]:
        if arg.startswith("--"):
            break
        values.append(arg)
    return values


def _newer_python(root):
    """The project's own Python, if it's newer than this one: an older Python can't parse newer syntax."""
    for venv in (os.environ.get("VIRTUAL_ENV"), os.path.join(root, ".venv"), os.path.join(root, "venv")):
        python = venv and os.path.join(venv, "bin", "python")
        if not python or not os.access(python, os.X_OK):
            continue
        try:
            with open(os.path.join(venv, "pyvenv.cfg"), encoding="utf-8") as f:
                version = re.search(r"^version(?:_info)?\s*=\s*(\d+)\.(\d+)", f.read(), re.M)
        except OSError:
            continue
        if version and tuple(map(int, version.groups())) > sys.version_info[:2]:
            return python
    return None


def main(argv):
    if sys.version_info < (3, 9):
        print(f"codemap-adapter-python needs Python 3.9 or newer (this is {sys.version.split()[0]})", file=sys.stderr)
        return 1
    command = argv[0] if argv else None
    root = os.path.abspath((_values(argv, "root") or ["."])[0])

    if command in ("edges", "signatures") and "CODEMAP_PYTHON_CHOSEN" not in os.environ:
        python = _newer_python(root)
        if python:
            script = os.path.realpath(sys.argv[0])
            os.execve(python, [python, script, *argv], {**os.environ, "CODEMAP_PYTHON_CHOSEN": "1"})

    if command == "describe":
        out = {"contract": 1, "language": "python", "version": VERSION, "extensions": [".py"], "commands": ["edges", "signatures"]}
    elif command == "edges":
        project_files = list_files(root)
        wanted = _values(argv, "files")
        files = project_files if wanted is None else [f for f in wanted if is_source(root, f)]
        # A file asked for by name counts as the project's, even if git ignores it.
        out = edges.extract(root, files, sorted({*project_files, *files}), lambda line: print(line, file=sys.stderr))
    elif command == "signatures":
        file, symbol = _values(argv, "file"), _values(argv, "symbol")
        if not file or not symbol:
            print("usage: codemap-adapter-python signatures --file <f> --symbol <name>", file=sys.stderr)
            return 2
        out = signatures.extract(root, file[0], symbol[0])
    else:
        print(USAGE, file=sys.stderr)
        return 2
    print(json.dumps(out))
    return 0
