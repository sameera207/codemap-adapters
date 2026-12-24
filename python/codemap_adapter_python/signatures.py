"""What a function takes, and a class's public methods."""
import ast

from .edges import parse

FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)


def _decorators(function):
    return {getattr(d, "id", getattr(d, "attr", None)) for d in function.decorator_list}


def _signature(name, function, bound=False):
    a = function.args
    positional = a.posonlyargs + a.args
    required = len(positional) - len(a.defaults)
    params = [{"name": p.arg, "kind": "req" if i < required else "opt"} for i, p in enumerate(positional)]
    if bound:
        params = params[1:]  # self or cls
    if a.vararg:
        params.append({"name": a.vararg.arg, "kind": "rest"})
    params += [{"name": p.arg, "kind": "key" if default else "keyreq"} for p, default in zip(a.kwonlyargs, a.kw_defaults)]
    if a.kwarg:
        params.append({"name": a.kwarg.arg, "kind": "keyrest"})
    return {"name": name, "params": params, "arity": sum(p["kind"] == "req" for p in params)}


def _statements(body):
    """A body's statements, including those under an `if` or `try` (version checks and optional imports)."""
    for node in body:
        yield node
        if isinstance(node, (ast.If, ast.Try)):
            for part in ("body", "handlers", "orelse", "finalbody"):
                yield from _statements(getattr(node, part, []))
        elif isinstance(node, ast.ExceptHandler):
            yield from _statements(node.body)


def _functions(body):
    # An @overload only describes the real definition that follows it.
    return [n for n in _statements(body) if isinstance(n, FUNCTIONS) and "overload" not in _decorators(n)]


def _method(function):
    return _signature(function.name, function, bound="staticmethod" not in _decorators(function))


def extract(root, file, symbol):
    """`charge`: a function, or a class's public methods with `__init__`; `Charge.call`: one method, public or not."""
    body = parse(root, file).body
    *owners, name = symbol.split(".")
    for owner in owners:
        body = next((n.body for n in _statements(body) if isinstance(n, ast.ClassDef) and n.name == owner), [])
    for node in _statements(body):
        if isinstance(node, ast.ClassDef) and node.name == name:
            return [_method(f) for f in _functions(node.body) if f.name == "__init__" or not f.name.startswith("_")]
    found = [f for f in _functions(body) if f.name == name]
    return [_method(f) if owners else _signature(name, f) for f in found]
