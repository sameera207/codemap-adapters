# codemap-adapter-python

Codemap adapter for Python, built on `ast`, the parser in Python's standard library. It reads the code and never
runs or imports it. Install it with `codemap adapters install` in a project whose `.codemap/config.yaml` lists
`python@^0.1`.

```sh
codemap-adapter-python describe
codemap-adapter-python edges --root <dir> [--files <f...>]
codemap-adapter-python signatures --root <dir> --file <f> --symbol <name>
```

Needs Python 3.9+ as `python3`, and nothing else. An older Python can't parse newer syntax, so if the project has a
virtual environment (`VIRTUAL_ENV`, `.venv` or `venv`) with a newer Python, the adapter switches to that.

## What it reports

`edges`:

- `import` and `from … import`, absolute and relative, anywhere in a file. `from a import b` refers to `a/b.py` if
  there is one, otherwise to `a`.
- Imports under `if TYPE_CHECKING:`, as `type-import`.
- `import_module("a.b")` and `__import__("a.b")` with a fixed name, as `dynamic-import`.
- Anything outside the project, as a `package` edge with the name that's imported (`yaml`, not `PyYAML`). Only the
  first part of the name is given, so `google.cloud.storage` is `google`.

`signatures --symbol`: `charge` for a function, `Charge` for a class's public methods and `__init__`,
`Charge.call` for one method. `self` and `cls` are left out.

## Finding the file

Python looks imports up in `sys.path`, which depends on how the code is run. The adapter tries, in order:

1. The folders above the importing file that aren't packages, nearest first, starting with its own.
2. The project's root, folders with a `pyproject.toml`, `setup.py` or `setup.cfg`, and the `src` in each.
3. Any other folder with a package in it, if at least two parts of the name match (`tasks.email`).

Folders without an `__init__.py` work. In a monorepo where several projects have an `app`, the nearest one wins.

These are printed to stderr: files it can't parse (`skipped:`, the rest are still read), relative imports with no
file (`unresolved:`), and names that could be several files (`ambiguous:`).

**Not yet:** references in strings, such as Django's `ForeignKey("orders.Order")` and `INSTALLED_APPS`; `.pyi`
files; notebooks.

## Develop

```sh
pnpm --filter codemap-adapter-python test   # unit tests, then the conformance suite
```

### Why not import-linter's `grimp`?

It was the first choice. It fails for the whole project when one file has a syntax error, which is normal in the
middle of an edit, and it skips folders without an `__init__.py` inside a package. On Django, SQLAlchemy and Celery,
`ast` found the same imports.
