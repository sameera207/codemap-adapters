"""The imports in each file, as the adapter contract's edges."""
import ast
import os
import warnings

from .modules import Modules


def parse(root, file):
    with open(os.path.join(root, file), "rb") as f:
        source = f.read()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")  # the project's own, such as invalid escapes
        return ast.parse(source)


def _type_checking(test):
    return getattr(test, "id", getattr(test, "attr", None)) == "TYPE_CHECKING"


def _nodes(tree):
    """Every node in source order, and whether it's only for type checkers (under `if TYPE_CHECKING:`)."""
    stack = [(tree, False)]
    while stack:
        node, typing = stack.pop()
        yield node, typing
        body = set(map(id, node.body)) if isinstance(node, ast.If) and _type_checking(node.test) else ()
        stack.extend((c, typing or id(c) in body) for c in reversed(list(ast.iter_child_nodes(node))))


def _dynamic_name(call):
    """The module in `import_module("a.b")` or `__import__("a.b")`; None if it isn't a fixed, absolute name."""
    called = getattr(call.func, "id", getattr(call.func, "attr", None))
    if called not in ("import_module", "__import__") or not call.args:
        return None
    name = getattr(call.args[0], "value", None)
    return name if isinstance(name, str) and name and not name.startswith(".") else None


def extract(root, files, project_files, report):
    """Edges from `files`; `report` gets a line for each file or import that couldn't be read."""
    modules = Modules(root, project_files)
    edges = []
    for file in files:
        try:
            tree = parse(root, file)
        except (OSError, SyntaxError, ValueError, RecursionError) as e:
            report(f"skipped: {file}: {e}")
            continue
        seen = set()

        def add(line, kind, to=None, package=None):
            if to != file and (line, kind, to, package) not in seen:
                seen.add((line, kind, to, package))
                edges.append({"from": file, "to": to, "kind": kind, "line": line} if to else {"from": file, "package": package, "kind": "package", "line": line})

        def absolute(line, kind, name):
            found = modules.absolute(file, name)
            if len(found) > 1:
                report(f"ambiguous: {file}:{line} {name} could be {' or '.join(sorted(found))}")
            elif found:
                add(line, kind, *found)
            else:
                add(line, "package", package=name.split(".")[0])

        for node, typing in _nodes(tree):
            kind = "type-import" if typing else "import"
            if isinstance(node, ast.Import):
                for alias in node.names:
                    absolute(node.lineno, kind, alias.name)
            elif isinstance(node, ast.ImportFrom):
                for alias in node.names:
                    # `from a import b` loads a/b.py if there is one, else b is something in a.
                    name = ".".join(p for p in (node.module, alias.name if alias.name != "*" else None) if p)
                    if not node.level:
                        absolute(node.lineno, kind, name)
                        continue
                    to = modules.relative(file, node.level, name)
                    if to:
                        add(node.lineno, kind, to)
                    else:
                        report(f"unresolved: {file}:{node.lineno} {'.' * node.level}{name}")
            elif isinstance(node, ast.Call):
                name = _dynamic_name(node)
                if name:
                    absolute(node.lineno, "dynamic-import", name)
    return edges
