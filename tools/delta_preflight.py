from __future__ import annotations

import argparse
import ast
import os
import tempfile
import re
import subprocess
import sys
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]

RUNTIME_IMPORT_RE = re.compile(
    r"from\s+gui\.(persistent_app_a[\w.]+)\s+import\s+run_gui(?:\s+as\s+\w+)?"
)


def _git_lines(*args: str) -> list[str]:
    proc = subprocess.run(
        ["git", *args], cwd=ROOT, text=True, encoding="utf-8",
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or "git command failed")
    return [line for line in proc.stdout.split("\0") if line]


def changed_paths(base: str) -> list[Path]:
    names = set(_git_lines("diff", "--name-only", "-z", base, "--"))
    names.update(_git_lines("ls-files", "-z", "--others", "--exclude-standard"))
    return sorted(ROOT / name for name in names)


def active_runtime_module(main_text: str) -> str | None:
    """Find the last real top-level unaliased runtime import, not string text."""
    tree = ast.parse(main_text)
    active = None
    for node in tree.body:
        if not isinstance(node, ast.ImportFrom) or node.level:
            continue
        module = node.module or ""
        for alias in node.names:
            if (alias.name == "run_gui" and alias.asname in (None, "run_gui")):
                active = (module.removeprefix("gui.")
                          if re.fullmatch(r"gui\.persistent_app_a[\w.]+", module)
                          else None)
    return active


def _display(path: Path) -> str:
    try:
        return str(path.relative_to(ROOT))
    except ValueError:
        return str(path)


# Provenance of a simple expression: repository-relative path, complete file
# text, or an open file handle. A binding is never inferred from its name alone.
_Binding = tuple[str, str]


def _binding(node: ast.AST | None, env: dict[str, _Binding]) -> _Binding | None:
    if isinstance(node, ast.Name):
        return env.get(node.id)
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        return env.get(f"{node.value.id}.{node.attr}")
    if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Div):
        parent = _binding(node.left, env)
        if (parent and parent[0] == "path" and isinstance(node.right, ast.Constant)
                and isinstance(node.right.value, str)):
            part = node.right.value.replace("\\", "/")
            rel = PurePosixPath(part)
            if part and not rel.is_absolute() and ".." not in rel.parts and ":" not in part:
                return "path", (PurePosixPath(parent[1]) / rel).as_posix()
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
        receiver = _binding(node.func.value, env)
        if receiver:
            kind, path = receiver
            if kind == "path" and node.func.attr == "read_text":
                return "text", path
            if kind == "path" and node.func.attr == "open":
                # Only a text-mode handle can supply a literal string contract.
                mode = node.args[0] if node.args else next(
                    (kw.value for kw in node.keywords if kw.arg == "mode"), None)
                if mode is None or (isinstance(mode, ast.Constant)
                        and isinstance(mode.value, str) and mode.value in ("r", "rt")):
                    return "handle", path
            if kind == "handle" and node.func.attr == "read" and not node.args and not node.keywords:
                return "text", path
    return None


def _target_name(node: ast.AST) -> str | None:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
        return f"{node.value.id}.{node.attr}"
    return None


def _set_binding(target: ast.AST, value: _Binding | None, env: dict[str, _Binding]) -> None:
    name = _target_name(target)
    if name:
        if value is None:
            env.pop(name, None)
        else:
            env[name] = value
    elif isinstance(target, (ast.Tuple, ast.List)):
        for item in target.elts:
            _set_binding(item, None, env)


def _root_expression(node: ast.AST | None) -> bool:
    # Recognise the repository-root convention used by tests, not arbitrary
    # temporary directories or variables that happen to be named ROOT.
    if not isinstance(node, ast.Subscript) or not isinstance(node.value, ast.Attribute):
        return False
    if node.value.attr != "parents" or not isinstance(node.slice, ast.Constant):
        return False
    if node.slice.value != 1:
        return False
    value = node.value.value
    if (isinstance(value, ast.Call) and isinstance(value.func, ast.Attribute)
            and value.func.attr == "resolve" and not value.args and not value.keywords):
        value = value.func.value
    return (isinstance(value, ast.Call) and isinstance(value.func, ast.Name)
            and value.func.id == "Path" and len(value.args) == 1
            and isinstance(value.args[0], ast.Name) and value.args[0].id == "__file__")


def _assertin_call(node: ast.AST) -> tuple[str, ast.AST] | None:
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == "assertIn" and len(node.args) >= 2
            and isinstance(node.args[0], ast.Constant) and isinstance(node.args[0].value, str)):
        return node.args[0].value, node.args[1]
    return None


def _literal_contracts(test_text: str) -> list[tuple[str, str, int]]:
    """Only return assertions with a statically proven file-text operand.

    Scopes and simple assignments are followed; transformed, combined, or
    dynamically selected text is left to executable tests. The scan is not a
    Python interpreter and must not manufacture blockers from uncertain paths.
    """
    tree = ast.parse(test_text)
    result: list[tuple[str, str, int]] = []

    def scan(statements: list[ast.stmt], env: dict[str, _Binding]) -> None:
        for stmt in statements:
            if isinstance(stmt, (ast.FunctionDef, ast.AsyncFunctionDef)):
                local = dict(env)
                for arg in (*stmt.args.posonlyargs, *stmt.args.args, *stmt.args.kwonlyargs):
                    local.pop(arg.arg, None)
                for arg in (stmt.args.vararg, stmt.args.kwarg):
                    if arg:
                        local.pop(arg.arg, None)
                # Python function-local assignments shadow outer bindings from
                # the beginning of that function. Avoid guessing such values.
                for node in ast.walk(stmt):
                    if isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
                        local.pop(node.id, None)
                scan(stmt.body, local)
                continue
            if isinstance(stmt, ast.ClassDef):
                scan(stmt.body, dict(env))
                continue
            if isinstance(stmt, (ast.Assign, ast.AnnAssign)):
                value = _binding(stmt.value, env)
                if _root_expression(stmt.value):
                    value = "path", "."
                targets = stmt.targets if isinstance(stmt, ast.Assign) else [stmt.target]
                for target in targets:
                    _set_binding(target, value, env)
                continue
            if isinstance(stmt, ast.AugAssign):
                _set_binding(stmt.target, None, env)
                continue
            if isinstance(stmt, ast.Delete):
                for target in stmt.targets:
                    _set_binding(target, None, env)
                continue
            if isinstance(stmt, ast.If):
                # Conditional assertions may be intentionally guarded. Their
                # runtime truth is decided by unittest, not this static scan.
                # Forget names written in either branch before later assertions.
                for node in ast.walk(stmt):
                    if isinstance(node, (ast.Name, ast.Attribute)) and isinstance(node.ctx, (ast.Store, ast.Del)):
                        _set_binding(node, None, env)
                continue
            if isinstance(stmt, (ast.For, ast.AsyncFor, ast.While, ast.Try, ast.TryStar, ast.Match)):
                # Dynamic loops, exception branches and match cases are covered
                # by targeted execution. Never bind a loop-selected file by guess.
                for node in ast.walk(stmt):
                    if isinstance(node, (ast.Name, ast.Attribute)) and isinstance(node.ctx, (ast.Store, ast.Del)):
                        _set_binding(node, None, env)
                continue
            if isinstance(stmt, (ast.With, ast.AsyncWith)):
                local = dict(env)
                handles = []
                for item in stmt.items:
                    value = _binding(item.context_expr, local)
                    handles.append(bool(value and value[0] == "handle"))
                    if item.optional_vars:
                        _set_binding(item.optional_vars, value, local)
                if all(handles):
                    scan(stmt.body, local)
                    env.clear()
                    env.update({name: value for name, value in local.items() if value[0] != "handle"})
                else:
                    # Arbitrary contexts may patch reads or expect exceptions.
                    for node in ast.walk(stmt):
                        if isinstance(node, (ast.Name, ast.Attribute)) and isinstance(node.ctx, (ast.Store, ast.Del)):
                            _set_binding(node, None, env)
                continue
            if isinstance(stmt, ast.Expr):
                contract = _assertin_call(stmt.value)
                if contract:
                    literal, operand = contract
                    target = _binding(operand, env)
                    if target and target[0] == "text":
                        result.append((target[1], literal, stmt.lineno))

    scan(tree.body, {})
    return result


def _assertin_literals(test_text: str) -> list[str]:
    try:
        tree = ast.parse(test_text)
    except SyntaxError:
        return []
    return [contract[0] for node in ast.walk(tree) if (contract := _assertin_call(node))]


def stale_runtime_expectations(main_text: str, test_files: list[Path]) -> list[str]:
    active = active_runtime_module(main_text)
    if not active:
        return ["main.py: fant ingen aktiv 'import run_gui'"]
    problems = []
    for test in test_files:
        for target, literal, line in _literal_contracts(test.read_text(encoding="utf-8")):
            # Historical imports are real compatibility contracts. A literal
            # assertion does not say that its module must be the final binding.
            if target == "main.py" and RUNTIME_IMPORT_RE.search(literal) and literal not in main_text:
                problems.append(f"{_display(test)}:{line} mangler runtime-kontrakt i main.py: "
                                f"{literal!r} (aktiv runtime: {active})")
    return problems


def broken_literal_contracts(changed: list[Path], test_files: list[Path]) -> list[str]:
    changed_by_rel = {path.relative_to(ROOT).as_posix(): path for path in changed}
    sources: dict[str, str | None] = {}
    problems: list[str] = []
    for test in test_files:
        for target, literal, line in _literal_contracts(test.read_text(encoding="utf-8")):
            path = changed_by_rel.get(target)
            if path is None:
                continue
            # Runtime imports against main.py are covered by the separate scan.
            if target == "main.py" and RUNTIME_IMPORT_RE.search(literal):
                continue
            if len(literal) < 18 or not any(marker in literal for marker in (
                "self.", "from ", "def ", "for ", "if ", "return ",
                "WorkflowApp", "run_gui", "_tooltips", "status_",
            )):
                continue
            if target not in sources:
                sources[target] = path.read_text(encoding="utf-8") if path.is_file() else None
            source = sources[target]
            if source is None or literal not in source:
                problems.append(f"{_display(test)}:{line} låser streng mot {target} "
                                f"som ikke lenger finnes: {literal!r}")
    return problems


def impacted_tests(changed: list[Path], test_files: list[Path]) -> list[Path]:
    rel_changed = [p.relative_to(ROOT).as_posix() for p in changed]
    tokens = set()
    for rel in rel_changed:
        p = Path(rel)
        tokens.add(p.name)
        tokens.add(p.stem)
        if p.name == "main.py":
            tokens.update({"run_gui", "persistent_app_", "runtime"})
        if p.name == "workflow_panel.py":
            tokens.update({"WorkflowPanel", "_tooltips", "status_provider", "workflow_panel"})
    impacted = []
    changed_set = set(changed)
    for test in test_files:
        text = test.read_text(encoding="utf-8")
        if test in changed_set or any(token and token in text for token in tokens):
            impacted.append(test)
    return impacted


def run_test_files(files: list[Path]) -> int:
    if not files:
        return 0
    modules = [file.relative_to(ROOT / "tests").with_suffix("").as_posix().replace("/", ".")
               for file in files]
    # Match tests/run_tests.py discovery: tests are top-level modules, and
    # sibling helpers such as version_assertions must be importable. Send names
    # over stdin to avoid Windows command-line length limits for large deltas.
    code = (
        "import sys, unittest\n"
        "from pathlib import Path\n"
        "sys.path.insert(0, str(Path.cwd() / 'tests'))\n"
        "names = sys.stdin.read().splitlines()\n"
        "suite = unittest.defaultTestLoader.loadTestsFromNames(names)\n"
        "result = unittest.TextTestRunner(verbosity=2).run(suite)\n"
        "raise SystemExit(0 if result.wasSuccessful() else 1)\n"
    )
    with tempfile.TemporaryDirectory(prefix="dwm-preflight-appdata-") as folder:
        env = {**os.environ, "DWM_TEST_APPDATA_ROOT": folder}
        proc = subprocess.run([sys.executable, "-c", code], cwd=ROOT,
                              input="\n".join(modules), text=True, env=env)
        return proc.returncode


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Mandatory regression preflight before an AI delta is delivered."
    )
    parser.add_argument("--base", default="HEAD", help="Git base/ref for the delta (default: HEAD)")
    parser.add_argument("--full", action="store_true", help="Run the complete test suite after targeted checks.")
    parser.add_argument("--scan-only", action="store_true", help="Only scan contracts; do not run tests.")
    args = parser.parse_args()

    try:
        changed = changed_paths(args.base)
        tests = sorted((ROOT / "tests").glob("test_*.py"))
        production_changed = [p for p in changed if p.suffix in {".py", ".json", ".bat", ".md"}
                              and "tests" not in p.relative_to(ROOT).parts
                              and "docs/test-results" not in p.relative_to(ROOT).as_posix()]
        print("=== DELTA PREFLIGHT ===")
        print(f"Base: {args.base}")
        print(f"Endrede filer: {len(changed)}")
        for path in changed:
            print(f"  - {path.relative_to(ROOT)}")

        blockers: list[str] = []
        main_path = ROOT / "main.py"
        if main_path.exists():
            main_text = main_path.read_text(encoding="utf-8")
            print(f"Aktiv historisk GUI-runtime i main.py: {active_runtime_module(main_text) or 'ukjent'}")
            blockers.extend(stale_runtime_expectations(main_text, tests))
        elif main_path in changed:
            blockers.append("main.py er fjernet; runtime-kontrakten må kontrolleres.")
        blockers.extend(broken_literal_contracts(production_changed, tests))

        if blockers:
            print("\n[BLOCK] Foreldede/brekkede eksisterende testkontrakter:")
            for problem in blockers:
                print(f"  - {problem}")
            print("\nDelta skal IKKE leveres før disse er rettet.")
            return 1

        impacted = impacted_tests([*production_changed, *[p for p in changed if p in tests]], tests)
        print(f"\nBerørte og nye/endrede tester: {len(impacted)}")
        for test in impacted:
            print(f"  - {test.relative_to(ROOT)}")
    except (RuntimeError, OSError, UnicodeError, SyntaxError, ValueError) as exc:
        print(f"[BLOCK] Kan ikke fullføre statisk delta-kontroll: {exc}")
        return 2

    if args.scan_only:
        print("\n[OK] Statisk delta-preflight bestått. Tester er IKKE kjørt.")
        return 0

    if impacted:
        print("\nKjører berørte tester...", flush=True)
        rc = run_test_files(impacted)
        if rc:
            print("\n[BLOCK] Berørte tester feilet. Delta skal IKKE leveres.")
            return rc

    if args.full:
        print("\nKjører full testsuite...", flush=True)
        proc = subprocess.run([sys.executable, "tests/run_tests.py"], cwd=ROOT)
        if proc.returncode:
            print("\n[BLOCK] Full testsuite feilet. Delta skal IKKE leveres.")
            return proc.returncode
    else:
        print("[MERK] Full testsuite er ikke kjørt av preflight.")

    print("\n[OK] Delta-preflight bestått.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
