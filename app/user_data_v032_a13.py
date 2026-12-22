"""Single per-user storage root and restartable, non-destructive migration.

Only explicitly known DWM data locations are read. Never touch Source/Work,
external tool installations, or arbitrary user-selected directories.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import stat
import tempfile
from threading import RLock
from uuid import uuid4

PRODUCT = "DataWorkflowManager"
TEST_ROOT = "DWM_TEST_APPDATA_ROOT"
MIGRATION = "_migration"
_LOCK = RLock()
_DONE: set[Path] = set()


class MigrationError(RuntimeError):
    pass


def data_root(env=None, home=None) -> Path:
    env = os.environ if env is None else env
    home = Path.home() if home is None else Path(home)
    if env.get(TEST_ROOT):
        return Path(env[TEST_ROOT]) / "IKAMR" / PRODUCT
    if env.get("LOCALAPPDATA"):
        return Path(env["LOCALAPPDATA"]) / "IKAMR" / PRODUCT
    if os.name == "nt":
        return home / "AppData" / "Local" / "IKAMR" / PRODUCT
    return Path(env.get("XDG_DATA_HOME") or home / ".local" / "share") / "IKAMR" / PRODUCT


def legacy_roots(env=None, home=None):
    env = os.environ if env is None else env
    home = Path.home() if home is None else Path(home)
    root = data_root(env, home)
    if env.get(TEST_ROOT):
        local = Path(env[TEST_ROOT])
        roaming = local / "Roaming"
        candidates = [
            ("local-noark", local / "IKAMR" / "Noark5WorkflowManager"),
            ("local-dwm", local / "IKAMR" / "DWM"),
            ("local-unqualified", local / PRODUCT),
            ("roaming-unqualified", roaming / PRODUCT),
            ("roaming-dwm", roaming / "IKAMR" / "DWM"),
            ("roaming-noark", roaming / "IKAMR" / "Noark5WorkflowManager"),
            ("roaming-current", roaming / "IKAMR" / PRODUCT),
        ]
    elif env.get("LOCALAPPDATA") or os.name == "nt":
        local = root.parent.parent
        roaming = Path(env.get("APPDATA") or home / "AppData" / "Roaming")
        candidates = [
            ("local-noark", local / "IKAMR" / "Noark5WorkflowManager"),
            ("local-dwm", local / "IKAMR" / "DWM"),
            ("local-unqualified", local / PRODUCT),
            ("roaming-unqualified", roaming / PRODUCT),
            ("roaming-noark", roaming / "IKAMR" / "Noark5WorkflowManager"),
            ("roaming-dwm", roaming / "IKAMR" / "DWM"),
            ("roaming-current", roaming / "IKAMR" / PRODUCT),
        ]
    else:
        data = Path(env.get("XDG_DATA_HOME") or home / ".local" / "share")
        cfg = Path(env.get("XDG_CONFIG_HOME") or home / ".config")
        candidates = [
            ("xdg-noark", data / "noark5-workflow-manager"),
            ("home-noark", home / ".local/share/noark5-workflow-manager"),
            ("home-practice", home / ".local/share" / PRODUCT),
            ("xdg-tools", cfg / "IKAMR" / PRODUCT),
            ("home-tools", home / ".config/IKAMR" / PRODUCT),
            ("home-templates", home / ".config" / PRODUCT),
            ("home-diagnostics", home / ".local/state/IKAMR/DWM"),
            ("home-report-operations", home / ".local/state/ikamr-dwm"),
        ]
    result = []
    seen = {os.path.normcase(os.path.abspath(root))}
    for label, path in candidates:
        key = os.path.normcase(os.path.abspath(path))
        if key not in seen:
            seen.add(key)
            result.append((label, path))
    return result


def _safe(path: Path, *, directory=False):
    """Reject symlinks, Windows junctions/reparse points, special files."""
    st = path.lstat()
    if (stat.S_ISLNK(st.st_mode) or
            getattr(st, "st_file_attributes", 0) & getattr(stat, "FILE_ATTRIBUTE_REPARSE_POINT", 0x400)):
        raise MigrationError(f"Lenke/reparse-punkt kan ikke migreres: {path}")
    if not (stat.S_ISDIR(st.st_mode) if directory else stat.S_ISREG(st.st_mode)):
        raise MigrationError(f"Uventet filtype: {path}")
    return st


def _exists(path):
    return os.path.lexists(path)


def _mkdir(path: Path):
    # Parent above the designated data root is the user's OS-managed profile.
    if not _exists(path):
        path.mkdir(parents=True, exist_ok=True)
    _safe(path, directory=True)


def _inside(root: Path, rel: Path):
    current = root
    _safe(current, directory=True)
    for part in rel.parts[:-1]:
        current = current / part
        _mkdir(current)
    return root / rel


def _hash(path: Path):
    before = _safe(path)
    h = sha256()
    with path.open("rb") as fh:
        for block in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(block)
    after = _safe(path)
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (
            after.st_size, after.st_mtime_ns, after.st_ino):
        raise MigrationError(f"Fil endret under migrering: {path}")
    return h.hexdigest()


def _inventory(root: Path):
    _safe(root, directory=True)
    files, dirs = {}, []
    def walk(folder):
        for p in sorted(folder.iterdir(), key=lambda x: x.name.casefold()):
            rel = p.relative_to(root)
            if stat.S_ISDIR(p.lstat().st_mode):
                _safe(p, directory=True)
                dirs.append(rel)
                walk(p)
            else:
                files[rel] = _hash(p)
    walk(root)
    return files, dirs


def _write_json(path: Path, data):
    _mkdir(path.parent)
    fd, name = tempfile.mkstemp(prefix=".migration-", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            json.dump(data, fh, ensure_ascii=False, indent=2)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        if _exists(path):
            _safe(path)
        os.replace(name, path)
    finally:
        Path(name).unlink(missing_ok=True)


def _copy_new(source: Path, target: Path, digest: str):
    """Publish a verified byte copy only if no destination already exists."""
    if _exists(target):
        if _hash(target) == digest:
            return
        raise MigrationError(f"Målfilen finnes med annet innhold: {target}")
    fd, name = tempfile.mkstemp(prefix=".migration-", suffix=".tmp", dir=target.parent)
    os.close(fd)
    try:
        temp = Path(name)
        shutil.copy2(source, temp)
        if _hash(temp) != digest or _hash(source) != digest:
            raise MigrationError(f"Kopien kunne ikke verifiseres: {source}")
        # Hard-link publication is atomic and never replaces an existing file.
        # Both names point to the same verified temp file, not to legacy data.
        if os.name == "nt":
            os.rename(temp, target)  # Windows rename refuses existing destinations.
        else:
            os.link(temp, target)
        if _hash(target) != digest:
            raise MigrationError(f"Målfilen kunne ikke verifiseres: {target}")
    finally:
        Path(name).unlink(missing_ok=True)


@contextmanager
def migration_lock(root: Path):
    _mkdir(root)
    sub = root / MIGRATION
    _mkdir(sub)
    lock = sub / "lock"
    if _exists(lock):
        _safe(lock)
    with lock.open("a+b") as f:
        if not f.tell():
            f.write(b"0")
            f.flush()
        f.seek(0)
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(f.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl
            fcntl.flock(f.fileno(), fcntl.LOCK_EX)
        try:
            yield
        finally:
            f.seek(0)
            if os.name == "nt":
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)


def _merge_config(current, old):
    if not isinstance(current, dict) or not isinstance(old, dict):
        raise ValueError("Ugyldig konfigurasjonsformat")
    result = dict(current)
    for key, value in old.items():
        if key not in result:
            result[key] = value
        elif isinstance(result[key], dict) and isinstance(value, dict):
            result[key] = _merge_config(result[key], value)
    return result


def _merge_depot(target, source):
    from app.depot_profiles_v022_a1 import load_depot_profiles, save_depot_profiles, DepotProfileSet
    current = load_depot_profiles(path=target)
    old = load_depot_profiles(path=source)
    rows = {p.profile_id: p for p in current.custom_profiles}
    for item in old.custom_profiles:
        if item.profile_id in rows and rows[item.profile_id] != item:
            # Idempotent copy, never change the current active profile identity.
            from dataclasses import asdict
            key = sha256(json.dumps(asdict(item), sort_keys=True).encode()).hexdigest()[:32]
            suffix = " (migrert " + key[:8] + ")"
            item = replace(item, profile_id="depot-" + key,
                           profile_name=item.profile_name[:220-len(suffix)] + suffix)
        if item.profile_id in rows and rows[item.profile_id] != item:
            raise ValueError("Migrert depotprofil har kolliderende ID")
        rows[item.profile_id] = item
    proposed = DepotProfileSet(current.active_profile_id, tuple(rows.values()))
    if proposed != current:
        save_depot_profiles(proposed, path=target)
    if load_depot_profiles(path=target) != proposed:
        raise MigrationError("Sammenslått depotregister kunne ikke verifiseres")


def _merge_templates(target, source):
    current = json.loads(target.read_text(encoding="utf-8"))
    old = json.loads(source.read_text(encoding="utf-8"))
    if not isinstance(current, list) or not isinstance(old, list):
        raise ValueError("Ugyldig malliste")
    rows = list(current)
    for item in old:
        if item in rows:
            continue
        if not isinstance(item, dict) or not isinstance(item.get("name"), str):
            raise ValueError("Ugyldig mal")
        if any(isinstance(x, dict) and str(x.get("name", "")).casefold() == item["name"].casefold() for x in rows):
            suffix = " (migrert " + sha256(json.dumps(item, sort_keys=True).encode()).hexdigest()[:8] + ")"
            item = {**item, "name": item["name"][:120-len(suffix)] + suffix}
        if item not in rows:
            rows.append(item)
    if rows != current:
        _write_json(target, rows)


def _merge_report_profile(target, source):
    from app.reusable_profiles_v032_a11 import ReportProfiles, read
    row = read(source, "report")
    store = ReportProfiles(target.parent)
    suffix = " (migrert " + _hash(source)[:8] + ")"
    name = row["name"][:250-len(suffix)] + suffix
    new = store.path(store.key(name))
    if _exists(new):
        if read(new, "report")["data"] != row["data"]:
            raise ValueError("Migrert rapportprofil har kolliderende ID")
    else:
        store.save(name, row["data"])
    if read(new, "report")["data"] != row["data"]:
        raise MigrationError("Migrert rapportprofil kunne ikke verifiseres")


def _merge(root, source_root, tx, rel, digest):
    if rel.parts[0].casefold() == MIGRATION.casefold():
        return "backup-only"
    # A directory/file collision is preserved in backup, never overwritten.
    try:
        target = _inside(root, rel)
        source = source_root / rel
        if not _exists(target):
            _copy_new(source, target, digest)
            return "copied"
        if _hash(target) == digest:
            return "identical"
    except (MigrationError, NotADirectoryError, FileExistsError):
        # Unsafe targets are not followed. Only an ordinary name collision
        # may be treated as a conflict; otherwise fail visibly.
        raise
    original = tx / "previous" / rel
    _mkdir(tx / "previous")
    original = _inside(tx / "previous", rel)
    if not _exists(original):
        _copy_new(target, original, _hash(target))
    # Preserve both originals before any semantic merge. All other
    # collisions (including SQLite/identity/logs) stay intact in backup.
    try:
        if rel == Path("depot-profiles.json"):
            _merge_depot(target, source)
        elif rel == Path("config.json"):
            current = json.loads(target.read_text(encoding="utf-8"))
            old = json.loads(source.read_text(encoding="utf-8"))
            merged = _merge_config(current, old)
            if merged != current:
                _write_json(target, merged)
        elif rel == Path("noark5/experience/local_practice.json"):
            from app.noark_experience_v0114_a7 import _read
            kind = "dwm_noark5_local_practice"
            current = _read(target, kind, "overrides")
            old = _read(source, kind, "overrides")
            seen = {item["case_id"] for item in current["overrides"]}
            current["overrides"].extend(item for item in old["overrides"] if item["case_id"] not in seen)
            _write_json(target, current)
        elif len(rel.parts) == 2 and rel.parts[0] == "depot-profile-assets" and rel.stem == digest:
            # A valid content-addressed asset takes precedence over a corrupt
            # copy. The previous bytes have already been preserved.
            temp = target.with_name(".migration-logo-" + uuid4().hex)
            try:
                _copy_new(source, temp, digest)
                os.replace(temp, target)
            finally:
                temp.unlink(missing_ok=True)
        elif rel == Path("metadata_templates.json"):
            _merge_templates(target, source)
        elif len(rel.parts) == 2 and rel.parts[0] == "report-profiles" and rel.suffix == ".json":
            _merge_report_profile(target, source)
        else:
            return "conflict"
    except (ValueError, TypeError, KeyError, UnicodeError):
        return "conflict"
    return "merged"


def _complete(root: Path, tx: Path, info: dict):
    src = Path(info["source"])
    backup = tx / "source"
    if info["kind"] == "config":
        _mkdir(backup)
        if not _exists(backup / "config.json"):
            _copy_new(src, backup / "config.json", _hash(src))
    elif not _exists(backup):
        if not _exists(src):
            raise MigrationError(f"Migreringskilden mangler: {src}")
        if info["kind"] == "directory":
            _inventory(src)  # validate before relocating any directory
            # Same-volume rename keeps originals even if interrupted.
            # Cross-volume failure leaves old location untouched.
            try:
                os.rename(src, backup)
            except OSError as exc:
                raise MigrationError(f"Kunne ikke flytte eldre datamappe sikkert: {src}. Ingen sletting utført.") from exc
    files, dirs = _inventory(backup)
    # Preserve empty directories; assets first, profile registers last.
    for rel in dirs:
        if rel.parts[0].casefold() != MIGRATION.casefold():
            _mkdir(_inside(root, rel))
    results = []
    for rel, digest in sorted(files.items(), key=lambda entry: (entry[0].name == "depot-profiles.json", str(entry[0]))):
        result = _merge(root, backup, tx, rel, digest)
        results.append({"path": rel.as_posix(), "sha256": digest, "result": result})
    # All source bytes remain below the new root; no source file is deleted.
    if _inventory(backup)[0] != files:
        raise MigrationError("Sikkerhetskopien ble endret under migrering")
    info = {**info, "state": "complete", "files": results}
    _write_json(tx / "manifest.json", info)


def _new_transaction(root, transactions, label, source, kind):
    tx = transactions / (label + "-" + uuid4().hex)
    _mkdir(tx)
    info = {"state": "pending", "source": str(source.absolute()), "kind": kind}
    _write_json(tx / "manifest.json", info)
    _complete(root, tx, info)


def migrate(root=None, *, env=None, home=None, repo_config=None):
    """Explicit migration, repeatable after interruption; keep immutable originals.

    A source that cannot be atomically retired (e.g. cross-device or locked)
    is left untouched and causes a clear failure. Other already moved sources
    remain in their journalled backup, and are resumed on next start.
    """
    root = data_root(env, home) if root is None else Path(root)
    env = os.environ if env is None else env
    candidates = legacy_roots(env, home)
    with _LOCK, migration_lock(root):
        transactions = root / MIGRATION / "legacy"
        _mkdir(transactions)
        completed_configs = set()
        for tx in sorted(transactions.iterdir()):
            _safe(tx, directory=True)
            manifest = tx / "manifest.json"
            if not _exists(manifest):
                # Only possible before a transaction has moved any source.
                if _exists(tx / "source"):
                    raise MigrationError("Migrering mangler journal")
                continue
            _safe(manifest)
            info = json.loads(manifest.read_text(encoding="utf-8"))
            # A pending transaction may only resume from a known location.
            known = {str(p.absolute()) for _, p in candidates}
            if repo_config is not None:
                known.add(str(Path(repo_config).absolute()))
            if info["state"] != "complete":
                if info.get("source") not in known:
                    raise MigrationError("Ukjent migreringskilde i journal")
                _complete(root, tx, info)
            if info["kind"] == "config":
                completed_configs.add(info["source"])
        for label, source in candidates:
            if _exists(source):
                _new_transaction(root, transactions, label, source, "directory")
        if repo_config is not None:
            source = Path(repo_config)
            if _exists(source) and str(source.absolute()) not in completed_configs and source != root / "config.json":
                _new_transaction(root, transactions, "repo-config", source, "config")
    return root


def ensure_data_root(env=None, home=None):
    """Called at storage boundaries; once per process per effective root."""
    root = data_root(env, home)
    with _LOCK:
        if root not in _DONE:
            actual_env = os.environ if env is None else env
            repo = None if actual_env.get(TEST_ROOT) else Path(__file__).resolve().parents[1] / "config.json"
            migrate(root, env=env, home=home, repo_config=repo)
            _DONE.add(root)
    return root


def migration_summary(root):
    """Local UI counts only; never expose profile contents or raw diagnostics."""
    count = conflicts = merged = 0
    base = Path(root) / MIGRATION / "legacy"
    if base.is_dir():
        for path in base.glob("*/manifest.json"):
            info = json.loads(path.read_text(encoding="utf-8"))
            if info.get("state") == "complete":
                count += 1
                conflicts += sum(row["result"] in ("conflict", "backup-only") for row in info.get("files", []))
                merged += sum(row["result"] == "merged" for row in info.get("files", []))
    return count, conflicts, merged


def resolve_legacy_file_reference(root, value):
    """Rebase explicit DWM-owned file references, never arbitrary external paths."""
    if not isinstance(value, str) or not value:
        return value
    path = Path(value)
    if not path.is_absolute() or path.is_file():
        return value
    root = Path(root)
    for manifest in sorted((root / MIGRATION / "legacy").glob("*/manifest.json")):
        _safe(manifest)
        info = json.loads(manifest.read_text(encoding="utf-8"))
        if info.get("kind") != "directory" or info.get("state") != "complete":
            continue
        try:
            rel = path.relative_to(Path(info["source"]))
        except ValueError:
            continue
        if not rel.parts or ".." in rel.parts:
            continue
        row = next((row for row in info.get("files", []) if row["path"] == rel.as_posix()), None)
        if row is None:
            continue
        for candidate in (root / rel, manifest.parent / "source" / rel):
            if candidate.is_file() and _hash(candidate) == row["sha256"]:
                return str(candidate)
    return value
