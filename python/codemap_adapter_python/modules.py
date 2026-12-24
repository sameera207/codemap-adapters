"""From the name in an import to the file in the project it loads.

Python looks names up in sys.path, which depends on how the code is run. Nothing is run or imported here, so the
folders that are normally on it are worked out from the project's files instead.
"""
import os
import posixpath
import sys

PROJECT_FILES = ("pyproject.toml", "setup.py", "setup.cfg")


def _stdlib():
    names = getattr(sys, "stdlib_module_names", None)  # Python 3.10+
    if names:
        return names
    folder = os.path.dirname(os.__file__)
    found = {n.split(".")[0] for d in (folder, os.path.join(folder, "lib-dynload")) if os.path.isdir(d) for n in os.listdir(d)}
    return found | set(sys.builtin_module_names)


STDLIB = _stdlib()


def _parents(folder):
    """The folder and every one above it, up to the project's root (""), nearest first."""
    while folder:
        yield folder
        folder = posixpath.dirname(folder)
    yield ""


class Modules:
    def __init__(self, root, files):
        self.files = set(files)
        self.packages = {posixpath.dirname(f) for f in files if posixpath.basename(f) == "__init__.py"}
        folders = {d for f in files for d in _parents(posixpath.dirname(f))}
        # Folders a project puts on sys.path: its own, and the `src` in it.
        projects = {d for d in folders if any(os.path.isfile(os.path.join(root, d, p)) for p in PROJECT_FILES)} | {""}
        self.roots = projects | {posixpath.join(p, "src") for p in projects if posixpath.join(p, "src") in folders}
        # Any other folder with a package in it may be on sys.path as well (`app/` in a Dockerfile, say).
        self.likely = {posixpath.dirname(p) for p in self.packages if posixpath.dirname(p) not in self.packages} - self.roots

    def _file(self, base, parts):
        """The file for the longest start of `parts` that is a module under `base`, and how many parts that took."""
        for n in range(len(parts), 0, -1):
            path = posixpath.join(base, *parts[:n])
            for file in (path + "/__init__.py", path + ".py"):
                if file in self.files:
                    return file, n
        return None, 0

    def absolute(self, importer, name):
        """The file `import name` in `importer` loads: none if it isn't in the project, several if it can't be told which."""
        parts = name.split(".")
        # `import platform` is Python's, even in a project with a platform/; `import platform.billing` isn't.
        least = 2 if parts[0] in STDLIB else 1
        # The folders above the importer, short of those inside a package: a script's own folder comes first, as in Python.
        for base in _parents(posixpath.dirname(importer)):
            if base not in self.packages:
                file, n = self._file(base, parts)
                if n >= least:
                    return {file}
        near = self._nearest(importer, self.roots, parts, least)
        # A bare name that only matches some other folder's package is more likely a library.
        return near or self._nearest(importer, self.likely, parts, 2)

    def _nearest(self, importer, bases, parts, least):
        """The matches in the bases closest to the importer (in a monorepo, several projects may have an `app`)."""
        above = list(_parents(posixpath.dirname(importer)))
        best = {}
        for base in bases:
            file, n = self._file(base, parts)
            if n >= least:
                shared = next(i for i, d in enumerate(above) if d in _parents(base))
                best.setdefault((shared, -n), set()).add(file)
        if not best:
            return set()
        return best[min(best)]

    def relative(self, importer, level, name):
        """The file `from ..name import x` loads (`name` includes x), or None."""
        base = posixpath.dirname(importer)
        for _ in range(level - 1):
            if not base:
                return None
            base = posixpath.dirname(base)
        file, _ = self._file(base, name.split(".") if name else [])
        init = posixpath.join(base, "__init__.py")
        return file or (init if init in self.files else None)
