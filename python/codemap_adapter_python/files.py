"""Which Python files a project has."""
import os
import subprocess

SKIP = {"node_modules", "__pycache__", "venv", "env", "build", "dist", "site-packages"}


def list_files(root):
    """Every Python file in the project, relative to `root`: what git tracks or would, else a folder walk."""
    try:
        out = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            cwd=root, check=True, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        ).stdout
        names = {os.fsdecode(f) for f in out.split(b"\0") if f}
    except (OSError, subprocess.CalledProcessError):
        names = set(_walk(root))
    return sorted(f for f in names if is_source(root, f))


def is_source(root, file):
    return file.endswith(".py") and os.path.isfile(os.path.join(root, file))


def _walk(root):
    for folder, dirs, files in os.walk(root):
        dirs[:] = [d for d in dirs if d not in SKIP and not d.startswith(".")]
        for name in files:
            yield os.path.relpath(os.path.join(folder, name), root).replace(os.sep, "/")
