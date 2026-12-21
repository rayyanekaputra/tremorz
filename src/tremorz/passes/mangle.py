"""Level-1 pass: scope-aware renaming of function-local names.

Conservative by design ("when in doubt, don't rename"). A name is skipped if
it is:

- a builtin, or dunder-prefixed
- bound at module level (module names are handled by call-indirection at
  level 2, not by renaming)
- declared ``global``/``nonlocal`` anywhere in the file
- used as a call keyword argument name (``f(x=1)`` references the parameter
  *by string*)
- walrus-bound (``:=`` targets interact with comprehension scoping)
- referenced by string: ``getattr(obj, "name")`` or f-string ``=`` debug
  (``f"{x=}"`` prints the source text of the expression)
- bound in class scope (class bodies are not renamed at level 1)

Comprehension and lambda scopes are tracked. Renaming is a uniform map
(original name -> one new name) applied across all scopes, which preserves
shadowing relationships.
"""

from __future__ import annotations

import ast
import builtins
import re

_BUILTINS = set(dir(builtins))

_SCOPE_NODES = (
    ast.FunctionDef,
    ast.AsyncFunctionDef,
    ast.Lambda,
    ast.ClassDef,
    ast.ListComp,
    ast.SetComp,
    ast.DictComp,
    ast.GeneratorExp,
)
_NAMED_SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def _bindings(stmts: list[ast.stmt]) -> set[str]:
    """Names bound by these statements, without descending into nested scopes.
    (Nested def/class names bind in *this* scope, so they are recorded; their
    bodies are not scanned.)"""
    out: set[str] = set()

    def scan(n: ast.AST) -> None:
        if isinstance(n, _SCOPE_NODES):
            if isinstance(n, _NAMED_SCOPES):
                out.add(n.name)
            return
        if isinstance(n, ast.Name) and isinstance(n.ctx, (ast.Store, ast.Del)):
            out.add(n.id)
        elif isinstance(n, ast.arg):
            out.add(n.arg)
        elif isinstance(n, ast.alias):
            out.add(n.asname or n.name.split(".")[0])
        elif isinstance(n, ast.ExceptHandler) and n.name:
            out.add(n.name)
        elif isinstance(n, (ast.Global, ast.Nonlocal)):
            out.update(n.names)
        elif isinstance(n, ast.MatchAs) and n.name:
            out.add(n.name)
        elif isinstance(n, ast.MatchStar) and n.name:
            out.add(n.name)
        elif isinstance(n, ast.MatchMapping) and n.rest:
            out.add(n.rest)
        for child in ast.iter_child_nodes(n):
            scan(child)

    for stmt in stmts:
        scan(stmt)
    return out


class _Guards(ast.NodeVisitor):
    """File-wide safety guards: names that must never be renamed, plus every
    identifier used anywhere (for generated-name collision checks)."""

    def __init__(self) -> None:
        self.module_bindings: set[str] = set()
        self.declared: set[str] = set()  # global / nonlocal
        self.kwargs: set[str] = set()
        self.string_refs: set[str] = set()  # getattr / f-string '=' refs
        self.walrus: set[str] = set()
        self.identifiers: set[str] = set()

    def visit_Module(self, node: ast.Module) -> None:
        self.module_bindings = _bindings(node.body)
        self.generic_visit(node)

    def visit_Call(self, node: ast.Call) -> None:
        for kw in node.keywords:
            if kw.arg:
                self.kwargs.add(kw.arg)
        if isinstance(node.func, ast.Name) and node.func.id == "getattr":
            for arg in node.args:
                if isinstance(arg, ast.Constant) and isinstance(arg.value, str):
                    self.string_refs.add(arg.value)
        self.generic_visit(node)

    def visit_FormattedValue(self, node: ast.FormattedValue) -> None:
        if node.format_spec is not None:
            debug = False
            for sub in ast.walk(node.format_spec):
                if isinstance(sub, ast.Constant) and isinstance(sub.value, str):
                    self.string_refs.update(re.findall(r"(\w+)=", sub.value))
                    if "=" in sub.value:
                        debug = True
            if debug and isinstance(node.value, ast.Name):
                # f"{x=}" prints the source text of x; renaming x changes it
                self.string_refs.add(node.value.id)
        self.generic_visit(node)

    def visit_NamedExpr(self, node: ast.NamedExpr) -> None:
        if isinstance(node.target, ast.Name):
            self.walrus.add(node.target.id)
        self.generic_visit(node)

    def visit_Global(self, node: ast.Global) -> None:
        self.declared.update(node.names)

    def visit_Nonlocal(self, node: ast.Nonlocal) -> None:
        self.declared.update(node.names)

    def visit_Name(self, node: ast.Name) -> None:
        self.identifiers.add(node.id)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        self.identifiers.add(node.attr)

    def visit_arg(self, node: ast.arg) -> None:
        self.identifiers.add(node.arg)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        self.identifiers.add(node.name)
        self.generic_visit(node)

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        self.identifiers.add(node.name)
        self.generic_visit(node)


class _Renamer:
    """Second walk: track scopes, rename Name nodes (and nested def/class
    names) that resolve to a function/lambda/comprehension-local binding."""

    def __init__(self, guards: _Guards, vocab: list[str] | None = None) -> None:
        self.g = guards
        self.vocab = vocab
        self.renames: dict[str, str] = {}
        self.counter = 0
        self.scopes: list[tuple[str, set[str]]] = [
            ("module", guards.module_bindings)
        ]

    # -- renaming machinery -------------------------------------------------

    def _renamable(self, name: str) -> bool:
        g = self.g
        return not (
            name in _BUILTINS
            or name in g.module_bindings
            or name in g.declared
            or name in g.kwargs
            or name in g.string_refs
            or name in g.walrus
            or name.startswith("__")
        )

    def _mapped(self, name: str) -> str:
        if name in self.renames:
            return self.renames[name]
        while True:
            idx = self.counter
            self.counter += 1
            candidate = self._candidate(idx)
            if candidate not in self.g.identifiers:
                break
        self.renames[name] = candidate
        return candidate

    def _candidate(self, idx: int) -> str:
        if not self.vocab:
            # single leading underscore: double underscores get private-mangled
            # inside class bodies
            return f"_t{idx + 1}"
        base = self.vocab[idx % len(self.vocab)]
        wrap = idx // len(self.vocab)
        return base if wrap == 0 else f"{base}{wrap + 1}"

    def _on_name(self, node: ast.Name) -> None:
        for kind, locals_ in reversed(self.scopes):
            if node.id in locals_:
                if kind not in ("module", "class") and self._renamable(node.id):
                    node.id = self._mapped(node.id)
                return

    def _rename_def_name(self, node: ast.FunctionDef | ast.ClassDef) -> None:
        """A nested def/class name binds in the *enclosing* scope; rename the
        definition only if that scope is a function/lambda/comp."""
        kind, locals_ = self.scopes[-1]
        if kind not in ("module", "class") and node.name in locals_:
            if self._renamable(node.name):
                node.name = self._mapped(node.name)

    # -- walking ------------------------------------------------------------

    def visit(self, node: ast.AST) -> None:
        if isinstance(node, ast.Name):
            self._on_name(node)
        elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            self._func(node)
        elif isinstance(node, ast.Lambda):
            self._lambda(node)
        elif isinstance(node, ast.ClassDef):
            self._class(node)
        elif isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            self._comp(node)
        elif isinstance(node, ast.ExceptHandler):
            self._except_handler(node)
        else:
            for child in ast.iter_child_nodes(node):
                self.visit(child)

    def _except_handler(self, node: ast.ExceptHandler) -> None:
        # `except E as name:` binds via a plain string, so the binding must be
        # renamed in lockstep with the Name occurrences
        if node.name:
            kind, locals_ = self.scopes[-1]
            if (
                kind not in ("module", "class")
                and node.name in locals_
                and self._renamable(node.name)
            ):
                node.name = self._mapped(node.name)
        for child in ast.iter_child_nodes(node):
            self.visit(child)

    def _visit_arg_scopes(self, a: ast.arguments, node: ast.AST) -> None:
        """Decorators, defaults, and annotations evaluate in the enclosing
        scope; visit them before pushing the new scope."""
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for d in node.decorator_list:
                self.visit(d)
            if node.returns is not None:
                self.visit(node.returns)
        for d in a.defaults:
            self.visit(d)
        for d in a.kw_defaults:
            if d is not None:
                self.visit(d)
        for x in a.posonlyargs + a.args + a.kwonlyargs:
            if x.annotation is not None:
                self.visit(x.annotation)
        if a.vararg is not None and a.vararg.annotation is not None:
            self.visit(a.vararg.annotation)
        if a.kwarg is not None and a.kwarg.annotation is not None:
            self.visit(a.kwarg.annotation)

    @staticmethod
    def _params(a: ast.arguments) -> set[str]:
        params = {x.arg for x in a.posonlyargs + a.args + a.kwonlyargs}
        if a.vararg is not None:
            params.add(a.vararg.arg)
        if a.kwarg is not None:
            params.add(a.kwarg.arg)
        return params

    def _func(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        self._rename_def_name(node)
        a = node.args
        self._visit_arg_scopes(a, node)
        locals_ = self._params(a) | _bindings(node.body)
        self.scopes.append(("function", locals_))
        for x in a.posonlyargs + a.args + a.kwonlyargs:
            self._rename_arg(x)
        if a.vararg is not None:
            self._rename_arg(a.vararg)
        if a.kwarg is not None:
            self._rename_arg(a.kwarg)
        for stmt in node.body:
            self.visit(stmt)
        self.scopes.pop()

    def _rename_arg(self, x: ast.arg) -> None:
        """Parameters bind by string; rename in lockstep with Name occurrences."""
        if self._renamable(x.arg):
            x.arg = self._mapped(x.arg)

    def _lambda(self, node: ast.Lambda) -> None:
        a = node.args
        self._visit_arg_scopes(a, node)
        self.scopes.append(("lambda", self._params(a)))
        for x in a.posonlyargs + a.args + a.kwonlyargs:
            self._rename_arg(x)
        if a.vararg is not None:
            self._rename_arg(a.vararg)
        if a.kwarg is not None:
            self._rename_arg(a.kwarg)
        self.visit(node.body)
        self.scopes.pop()

    def _class(self, node: ast.ClassDef) -> None:
        self._rename_def_name(node)
        for d in node.decorator_list:
            self.visit(d)
        for base in node.bases:
            self.visit(base)
        for kw in node.keywords:
            self.visit(kw.value)
        self.scopes.append(("class", _bindings(node.body)))
        for stmt in node.body:
            self.visit(stmt)
        self.scopes.pop()

    def _comp(self, node: ast.ListComp | ast.SetComp | ast.DictComp | ast.GeneratorExp) -> None:
        gens = node.generators
        # The first iterable evaluates in the enclosing scope.
        self.visit(gens[0].iter)
        targets: set[str] = set()
        for g in gens:
            targets |= _bindings([g.target])
        self.scopes.append(("comp", targets))
        self.visit(gens[0].target)
        for g in gens[1:]:
            self.visit(g.iter)
            self.visit(g.target)
        for g in gens:
            for cond in g.ifs:
                self.visit(cond)
        if isinstance(node, ast.DictComp):
            self.visit(node.key)
            self.visit(node.value)
        else:
            self.visit(node.elt)
        self.scopes.pop()


def rename_locals(tree: ast.Module, vocab: list[str] | None = None) -> ast.Module:
    guards = _Guards()
    guards.visit(tree)
    renamer = _Renamer(guards, vocab)
    renamer.visit(tree)
    return tree