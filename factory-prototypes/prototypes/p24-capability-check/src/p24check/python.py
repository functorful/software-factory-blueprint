"""The Python part of the check (0265 decision 5): where a source uses one of the five capabilities. Reads, never runs.

The local model was given this module twice and used its whole answer on deliberation both times; the reviewer wrote it.
"""

import ast
import warnings

NETWORK, PROCESS, FILES, DYNAMIC, CREDENTIALS = "network", "process", "files", "dynamic-code", "credentials"
IMPORT, CALL, ATTRIBUTE, DYNAMIC_HOW = "import", "call", "attribute", "dynamic"
MODULE, UNPARSABLE = "<module>", "unparsable"

# A dotted name, or any name below it, has the capability. The longest entry that fits wins.
NAMES = {
    **dict.fromkeys(("socket", "ssl", "http", "urllib.request", "ftplib", "smtplib", "poplib", "imaplib", "telnetlib", "xmlrpc",
                     "socketserver", "asyncio.open_connection", "asyncio.start_server", "requests", "httpx", "aiohttp", "urllib3",
                     "websockets", "paramiko"), NETWORK),
    **dict.fromkeys(("subprocess", "multiprocessing", "pty", "os.system", "os.popen", "os.fork", "os.kill"), PROCESS),
    **dict.fromkeys(("open", "io.open", "io.FileIO", "shutil", "tempfile", "pathlib", "glob", "fileinput", "zipfile", "tarfile",
                     "sqlite3", "dbm", "shelve",
                     *(f"os.{name}" for name in ("open", "remove", "unlink", "rename", "replace", "mkdir", "makedirs", "rmdir",
                                                 "removedirs", "listdir", "scandir", "walk", "stat", "chmod", "chown", "link",
                                                 "symlink", "truncate", "utime")),
                     *(f"os.path.{name}" for name in ("exists", "isfile", "isdir", "getsize", "getmtime", "realpath",
                                                      "expanduser"))), FILES),
    **dict.fromkeys(("eval", "exec", "compile", "__import__", "importlib", "pickle", "marshal", "runpy", "code", "ctypes", "imp"),
                    DYNAMIC),
    **dict.fromkeys(("os.environ", "os.environb", "os.getenv", "os.putenv", "getpass", "keyring", "netrc"), CREDENTIALS),
}
PREFIXES = {"os.exec": PROCESS, "os.spawn": PROCESS, "os.posix_spawn": PROCESS}  # every name that starts so
BUILTINS = frozenset(name for name in NAMES if "." not in name and name in ("open", "eval", "exec", "compile", "__import__"))
COMPUTED_ATTRIBUTE = ("getattr", "setattr")
NAMESPACES = ("globals", "vars")


def capability(dotted: str) -> str:
    """The capability of a full dotted name, or `""`."""
    parts = dotted.split(".")
    for end in range(len(parts), 0, -1):
        found = NAMES.get(".".join(parts[:end]))
        if found:
            return found
    return next((found for prefix, found in PREFIXES.items() if dotted.startswith(prefix)), "")


class _Reader(ast.NodeVisitor):
    def __init__(self, path: str):
        self.path, self.rows = path, set()
        self.units: list[str] = []
        self.scopes: list[dict[str, str | None]] = [{}]  # a name -> the dotted name it stands for, or None when shadowed

    # names
    def bound(self, name: str) -> str | None:
        for scope in reversed(self.scopes):
            if name in scope:
                return scope[name]
        return name if name in BUILTINS else None

    def dotted(self, node: ast.AST) -> str | None:
        """The full dotted name an expression stands for, where the code says so."""
        if isinstance(node, ast.Name):
            return self.bound(node.id)
        if isinstance(node, ast.Attribute):
            base = self.dotted(node.value)
            return f"{base}.{node.attr}" if base else None
        if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == COMPUTED_ATTRIBUTE[0]
                and len(node.args) >= 2 and isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str)):
            base = self.dotted(node.args[0])
            return f"{base}.{node.args[1].value}" if base else None
        return None

    def row(self, found: str, node: ast.AST, how: str, target: str) -> None:
        self.rows.add((getattr(node, "lineno", 0), found, target, ".".join(self.units) or MODULE, how))

    # bindings
    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            if alias.asname:
                self.scopes[-1][alias.asname] = alias.name
            else:
                self.scopes[-1][alias.name.split(".")[0]] = alias.name.split(".")[0]
            if capability(alias.name):
                self.row(capability(alias.name), node, IMPORT, alias.name)

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        for alias in node.names:
            full = f"{node.module}.{alias.name}" if node.module and not node.level else None
            self.scopes[-1][alias.asname or alias.name] = full
            if full and capability(full):
                self.row(capability(full), node, IMPORT, full)

    def shadow(self, target: ast.AST) -> None:
        for node in ast.walk(target):
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                self.scopes[-1][node.id] = None

    def visit_Assign(self, node: ast.Assign) -> None:
        self.visit(node.value)
        alias = self.dotted(node.value) if isinstance(node.value, (ast.Name, ast.Attribute)) else None
        for target in node.targets:
            if isinstance(target, ast.Name) and alias and (capability(alias) or alias.split(".")[0] in self._modules()):
                self.scopes[-1][target.id] = alias
            else:
                self.shadow(target)
                if not isinstance(target, ast.Name):
                    self.visit(target)

    def _modules(self) -> set[str]:
        return {value.split(".")[0] for scope in self.scopes for value in scope.values() if value}

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if node.value:
            self.visit(node.value)
        self.shadow(node.target)

    def visit_For(self, node: ast.For) -> None:
        self.visit(node.iter)
        self.shadow(node.target)
        for child in node.body + node.orelse:
            self.visit(child)

    visit_AsyncFor = visit_For

    def visit_With(self, node: ast.With) -> None:
        for item in node.items:
            self.visit(item.context_expr)
            if item.optional_vars is not None:
                self.shadow(item.optional_vars)
        for child in node.body:
            self.visit(child)

    visit_AsyncWith = visit_With

    def visit_NamedExpr(self, node: ast.NamedExpr) -> None:
        self.visit(node.value)
        self.shadow(node.target)

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        if node.name:
            self.scopes[-1][node.name] = None
        self.generic_visit(node)

    # units
    def _function(self, node) -> None:
        for extra in node.decorator_list + node.args.defaults + [d for d in node.args.kw_defaults if d is not None]:
            self.visit(extra)
        self.scopes[-1][node.name] = None
        self.units.append(node.name)
        arguments = node.args
        names = arguments.posonlyargs + arguments.args + arguments.kwonlyargs + [a for a in (arguments.vararg, arguments.kwarg) if a]
        self.scopes.append({argument.arg: None for argument in names})
        for child in node.body:
            self.visit(child)
        self.scopes.pop()
        self.units.pop()

    visit_FunctionDef = visit_AsyncFunctionDef = _function

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for extra in node.decorator_list + node.bases + [keyword.value for keyword in node.keywords]:
            self.visit(extra)
        self.scopes[-1][node.name] = None
        self.units.append(node.name)
        self.scopes.append({})
        for child in node.body:
            self.visit(child)
        self.scopes.pop()
        self.units.pop()

    def visit_Lambda(self, node: ast.Lambda) -> None:
        arguments = node.args
        names = arguments.posonlyargs + arguments.args + arguments.kwonlyargs + [a for a in (arguments.vararg, arguments.kwarg) if a]
        self.scopes.append({argument.arg: None for argument in names})
        self.visit(node.body)
        self.scopes.pop()

    # uses
    def visit_Call(self, node: ast.Call) -> None:
        function = node.func
        if isinstance(function, ast.Name) and function.id in COMPUTED_ATTRIBUTE and self.bound(function.id) is None and len(node.args) >= 2:
            base = self.dotted(node.args[0])
            constant = isinstance(node.args[1], ast.Constant) and isinstance(node.args[1].value, str)
            if base and not constant:
                self.row(DYNAMIC, node, DYNAMIC_HOW, f"{function.id} {base}")
            for argument in node.args[1:]:
                self.visit(argument)
            if not base:
                self.visit(node.args[0])
            return
        full = self.dotted(function)
        if full and capability(full):
            first = node.args[0] if node.args else None
            text = f" {first.value}" if isinstance(first, ast.Constant) and isinstance(first.value, str) else ""
            self.row(capability(full), node, CALL, full + text)
        else:
            self.visit(function)
        for argument in node.args:
            self.visit(argument)
        for keyword in node.keywords:
            self.visit(keyword.value)

    def visit_Attribute(self, node: ast.Attribute) -> None:
        full = self.dotted(node)
        if full and capability(full):
            self.row(capability(full), node, ATTRIBUTE, full)
        else:
            self.visit(node.value)

    def visit_Name(self, node: ast.Name) -> None:
        full = self.bound(node.id) if isinstance(node.ctx, ast.Load) else None
        if full and capability(full):
            self.row(capability(full), node, ATTRIBUTE, full)

    def visit_Subscript(self, node: ast.Subscript) -> None:
        value = node.value
        if (isinstance(value, ast.Call) and isinstance(value.func, ast.Name) and value.func.id in NAMESPACES
                and self.bound(value.func.id) is None and not isinstance(node.slice, ast.Constant)
                and (value.func.id == NAMESPACES[0] or (value.args and self.dotted(value.args[0])))):
            self.row(DYNAMIC, node, DYNAMIC_HOW, value.func.id)
        self.generic_visit(node)


def uses(path: str, source: str) -> list[dict]:
    """One row for each use of a capability in a source: sorted, without duplicates, the same every time."""
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # old sources warn about escapes: not this check's business
            tree = ast.parse(source)
    except (SyntaxError, ValueError, RecursionError):
        return [{"capability": DYNAMIC, "file": path, "unit": MODULE, "line": 0, "how": DYNAMIC_HOW, "target": UNPARSABLE}]
    reader = _Reader(path)
    reader.visit(tree)
    seen, rows = set(), []
    for line, found, target, unit, how in sorted(reader.rows):
        if (line, found, target) not in seen:
            seen.add((line, found, target))
            rows.append({"capability": found, "file": path, "unit": unit, "line": line, "how": how, "target": target})
    return rows
