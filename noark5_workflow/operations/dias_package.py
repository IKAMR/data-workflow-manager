"""Shared EPP SIP/AIC packer for explicit folders and the existing Noark 5 operation.

No Source or Work writes; a package is published only after verification.
"""
from __future__ import annotations

import getpass
import hashlib
import json
import mimetypes
import os
import shutil
import stat
import tarfile
import tempfile
from datetime import date, datetime
from pathlib import Path, PurePosixPath
from uuid import uuid4

from noark5_workflow.core.context import OperationContext
from noark5_workflow.core.identity import UserIdentity
from noark5_workflow.core.operation import BaseOperation, ExecutionTarget, OperationDefinition
from noark5_workflow.core.result import OperationResult
from noark5_workflow.sources.noark5_extraction import Noark5Extraction
from noark5_workflow.operations import dias_epp as epp

DEFAULT_PARAMS = {
    "submission_agreement": "", "label": "", "system": "", "system_version": "",
    "archivist_type": "NOARK-5", "period_start": "", "period_end": "", "owner_org": "",
    "archivist_org": "", "submitter_org": "", "submitter_person": "", "producer_org": "",
    "producer_person": "", "producer_software": "", "creator": "", "preserver": "",
    "output_dir": "", "extra_files": "[]",
}
_REQUIRED_META = ("label", "system", "system_version", "submission_agreement",
                  "archivist_type", "period_start", "period_end", "owner_org",
                  "archivist_org", "submitter_org", "submitter_person", "producer_org",
                  "producer_person", "producer_software", "creator", "preserver")
_ALLOWED_EXTRA_ROOTS = ("content", "administrative_metadata", "descriptive_metadata")
_RESERVED_EXTRA_DESTS = {"mets.xml", "log.xml", "mets.xsd",
                         "administrative_metadata/premis.xml",
                         "administrative_metadata/dias_premis.xsd"}
_BASE_DIRS = ("content", "administrative_metadata",
              "administrative_metadata/repository_operations", "descriptive_metadata")


def _ts():
    return datetime.now().astimezone().isoformat(timespec="seconds")


def _cancel(ctx):
    if ctx.cancelled():
        raise RuntimeError("Operasjonen ble avbrutt.")


def _stat_regular(path, directory=False):
    """Do not silently follow symlinks/reparse points or special files."""
    s = path.lstat()
    if (stat.S_ISLNK(s.st_mode) or getattr(s, "st_file_attributes", 0) & 0x400
            or not (stat.S_ISDIR(s.st_mode) if directory else stat.S_ISREG(s.st_mode))):
        raise ValueError("Ikke ordinær fil/mappe (lenke/reparse/særfil): " + str(path))
    return s


def _walk(root):
    root = Path(root)
    _stat_regular(root, directory=True)
    def onerror(exc):
        raise exc
    for base, dirs, files in os.walk(root, followlinks=False, onerror=onerror):
        dirs.sort(key=str.casefold)
        files.sort(key=str.casefold)
        parent = Path(base)
        for name in dirs:
            p = parent / name
            _stat_regular(p, directory=True)
            yield p, True
        for name in files:
            p = parent / name
            _stat_regular(p)
            yield p, False


def _iter_files(root):
    return (p for p, is_dir in _walk(root) if not is_dir)


def _iter_dirs(root):
    return (p for p, is_dir in _walk(root) if is_dir)


def _valid_rel(rel):
    # A portable path. No absolute paths, traversal, drive names or ambiguous
    # Windows trailing-dot/space aliases; keep genuine Unicode/spaces within names.
    parts = rel.split("/")
    if (not rel or any(not p or p in (".", "..") or p.endswith((" ", ".")) or
                       any(c in p for c in '\\:*?"<>|') or
                       any(ord(c) < 32 for c in p) for p in parts)):
        raise ValueError("Ugyldig relativ pakkesti: " + rel)
    return rel


def _normalise_extra_files(raw):
    try:
        items = json.loads(raw) if isinstance(raw, str) else list(raw or [])
    except (TypeError, ValueError) as exc:
        raise ValueError("Ugyldig liste over tilleggsinnhold.") from exc
    if not isinstance(items, list):
        raise ValueError("Tilleggsinnhold må være en liste.")
    result = []
    for item in items:
        if not isinstance(item, dict):
            raise ValueError("Ugyldig element i tilleggsinnhold.")
        kind = str(item.get("kind", "file"))
        src = str(item.get("src", "")).strip()
        dest = str(item.get("dest", "")).replace("\\", "/").rstrip("/")
        if kind not in ("file", "folder", "empty_folder") or (kind != "empty_folder" and not src):
            raise ValueError("Ugyldig type/kilde for tilleggsinnhold.")
        _valid_rel(dest)
        if dest.split("/")[0] not in _ALLOWED_EXTRA_ROOTS or dest.casefold() in _RESERVED_EXTRA_DESTS:
            raise ValueError("Ugyldig målsti for tilleggsinnhold: " + dest)
        result.append({"kind": kind, "src": src, "dest": dest})
    return result


def _validate_meta(meta):
    values = {**DEFAULT_PARAMS, **meta}
    for key in _REQUIRED_META:
        values[key] = str(values.get(key) or "").strip()
    missing = [key for key in _REQUIRED_META if not values[key]]
    if missing:
        raise ValueError("Manglende DIAS-parametere: " + ", ".join(missing))
    try:
        start, end = (date.fromisoformat(values[key]) for key in ("period_start", "period_end"))
        if start.isoformat() != values["period_start"] or end.isoformat() != values["period_end"]:
            raise ValueError
    except ValueError as exc:
        raise ValueError("Periode må oppgis som ÅÅÅÅ-MM-DD.") from exc
    if end < start:
        raise ValueError("Periodens slutt kan ikke være før start.")
    return values


def _inside(path, root):
    return path == root or root in path.parents


def _collect(source_root, extras, out_root, ctx):
    """Freeze one portable inventory of paths (including empty directories)."""
    dirs = {}
    files = {}
    occupied = {}

    def add_dir(rel):
        rel = _valid_rel(rel)
        for parent in reversed(PurePosixPath(rel).parents):
            if str(parent) != ".":
                add_single_dir(str(parent))
        add_single_dir(rel)

    def add_single_dir(rel):
        key = rel.casefold()
        existing = occupied.get(key)
        if existing and existing != ("dir", rel):
            raise ValueError("Kolliderende pakkesti: " + rel)
        occupied[key] = ("dir", rel)
        dirs[rel] = None

    def add_file(rel, path):
        rel = _valid_rel(rel)
        if rel.casefold() in _RESERVED_EXTRA_DESTS:
            raise ValueError("Kilden kolliderer med generert DIAS-fil: " + rel)
        parent = str(PurePosixPath(rel).parent)
        if parent != ".":
            add_dir(parent)
        key = rel.casefold()
        if key in occupied:
            raise ValueError("Kolliderende pakkesti: " + rel)
        occupied[key] = ("file", rel)
        files[rel] = path

    def folder(src, rel):
        _stat_regular(src, directory=True)
        if _inside(out_root, src.resolve()):
            raise ValueError("Utdatamappen kan ikke ligge i en valgt kildemappe.")
        add_dir(rel)
        for p, is_dir in _walk(src):
            _cancel(ctx)
            name = rel + "/" + p.relative_to(src).as_posix()
            if is_dir:
                if name.casefold() in _RESERVED_EXTRA_DESTS:
                    raise ValueError("Kildemappe kolliderer med generert DIAS-fil: " + name)
                add_dir(name)
            else:
                add_file(name, p)

    for name in _BASE_DIRS:
        add_dir(name)
    folder(source_root, "content")
    source_count = len(files)
    if not source_count:
        raise ValueError("Arkivinnholdet inneholder ingen filer.")
    for ef in extras:
        _cancel(ctx)
        dest = ef["dest"]
        if ef["kind"] == "empty_folder":
            add_dir(dest)
        elif ef["kind"] == "folder":
            folder(Path(ef["src"]), dest)
        else:
            path = Path(ef["src"])
            _stat_regular(path)
            add_file(dest, path)
    # Reject paths created as ancestors of user files, not merely exact file collisions.
    if any(key.casefold() in _RESERVED_EXTRA_DESTS for key in dirs):
        raise ValueError("En mappe kolliderer med generert DIAS-fil.")
    return files, dirs, source_count


def _sha256_file(path, ctx=None):
    with Path(path).open("rb") as stream:
        return epp.digest_stream(stream, ctx.cancelled if ctx else None)[0]


def _make_info(path, key, ctx):
    before = _stat_regular(path)
    with path.open("rb") as stream:
        digest, size = epp.digest_stream(stream, ctx.cancelled)
    after = _stat_regular(path)
    if (before.st_size, before.st_mtime_ns, before.st_ino) != (after.st_size, after.st_mtime_ns, after.st_ino) or size != before.st_size:
        raise ValueError("Kildefilen endret seg ved sjekksumberegning: " + str(path))
    mime = "text/xml" if path.suffix.lower() in (".xml", ".xsd") else (
        "application/x-tar" if path.suffix.lower() == ".tar" else
        ("application/zip" if path.suffix.lower() == ".siard" else
         mimetypes.guess_type(path.name)[0] or "application/octet-stream"))
    return {"sha256": digest, "size": size, "mime": mime,
            "mtime": datetime.fromtimestamp(before.st_mtime).astimezone().isoformat(timespec="seconds")}


def _actor(ctx):
    identity = UserIdentity.from_mapping(ctx.settings.get("_current_user_identity"))
    # Standalone desktop passes the frozen DWM profile; legacy CLI may have
    # only a local account. No hard-coded administrator/user.
    return (identity.username if identity else "") or getpass.getuser()


def _estimated(files):
    # Include TAR padding, long path entries, and per-file METS/PREMIS metadata.
    return 3 * 1024**2 + sum(_stat_regular(p).st_size + 8192 + 6 * len(rel.encode("utf-8"))
                             for rel, p in files.items())


def _pack(source_root, out_root, meta, ctx, *, plan=None):
    meta = _validate_meta(meta)
    extras = _normalise_extra_files(meta.get("extra_files", "[]"))
    source_root = Path(source_root) if source_root is not None else None
    out_root = Path(out_root).resolve()
    # Do not mkdir until all supplied input/target relations are checked.
    if plan is None:
        files, dirs, source_count = _collect(source_root, extras, out_root, ctx)
    else:
        if extras:
            raise ValueError("En eksplisitt pakkeplan kan ikke blandes med ekstra tilleggsfiler.")
        files, dirs, source_count = plan.freeze(out_root, ctx.cancelled)
    epp.verify_schema_resources()
    estimated = _estimated(files)
    out_root.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(out_root).free < estimated:
        raise OSError("Ikke nok ledig plass i utdatamappen (inkludert metadata/TAR).")
    _cancel(ctx)
    actor = _actor(ctx)
    ip, aic = str(uuid4()), str(uuid4())
    created = _ts()
    # Private staging on the destination filesystem; publish by rename only.
    # No full payload copy; input files stream directly into TAR.
    stage = Path(tempfile.mkdtemp(prefix=".dwm-dias-", dir=out_root))
    aic_dir = stage / aic
    ip_dir = aic_dir / ip
    target = out_root / aic
    try:
        (ip_dir / "content").mkdir(parents=True)
        (ip_dir / "administrative_metadata" / "repository_operations").mkdir(parents=True)
        (ip_dir / "descriptive_metadata").mkdir()
        generated = stage / "metadata"
        (generated / "administrative_metadata").mkdir(parents=True)
        shutil.copyfile(epp.SCHEMAS / "mets.xsd", generated / "mets.xsd")
        shutil.copyfile(epp.SCHEMAS / "DIAS_PREMIS.xsd", generated / "administrative_metadata" / "DIAS_PREMIS.xsd")
        epp.write_log(generated / "log.xml", ip, aic, meta, created, actor, False)
        for rel in ("log.xml", "mets.xsd", "administrative_metadata/DIAS_PREMIS.xsd"):
            files[rel] = generated / rel
        info = {}
        ctx.log("Beregner SHA-256 for valgte kildefiler og pakkemetadata …")
        for i, (rel, path) in enumerate(files.items(), 1):
            _cancel(ctx)
            if plan is not None and rel in plan.entries:
                from .dias_plan import fingerprint
                if fingerprint(path) != plan.entries[rel].stamp:
                    raise ValueError("Kildefil endret siden planvalg: " + rel)
            info[rel] = _make_info(path, rel, ctx)
            if i == 1 or i % 100 == 0 or i == len(files):
                ctx.progress(0.30 * i / len(files), f"Sjekksummer {i}/{len(files)}")
        premis_rel = "administrative_metadata/premis.xml"
        epp.write_premis(generated / premis_rel, ip, info)
        epp.write_inner_mets(generated / "mets.xml", ip, meta, created, info,
                             _make_info(generated / premis_rel, premis_rel, ctx))
        files[premis_rel] = generated / premis_rel
        files["mets.xml"] = generated / "mets.xml"
        tar_path = ip_dir / "content" / (ip + ".tar")
        ctx.log("Skriver ukomprimert TAR uten mellomkopi av arkivinnholdet …")
        with tarfile.open(tar_path, "w", format=tarfile.PAX_FORMAT) as archive:
            for rel in ("", *sorted(dirs, key=lambda p: (p.count("/"), p.casefold()))):
                _cancel(ctx)
                entry = tarfile.TarInfo(ip + ("/" + rel if rel else ""))
                entry.type = tarfile.DIRTYPE
                entry.mode = 0o755
                entry.mtime = int(datetime.now().timestamp())
                archive.addfile(entry)
            for i, (rel, path) in enumerate(files.items(), 1):
                _cancel(ctx)
                _stat_regular(path)
                if plan is not None and rel in plan.entries:
                    from .dias_plan import fingerprint
                    if fingerprint(path) != plan.entries[rel].stamp:
                        raise ValueError("Kildefil endret siden planvalg: " + rel)
                entry = archive.gettarinfo(str(path), arcname=ip + "/" + rel)
                if not entry.isfile():
                    raise ValueError("Ikke ordinær TAR-fil: " + rel)
                with path.open("rb") as f:
                    # Cancellation also works while writing a single large file.
                    class Reader:
                        def read(self, size=-1):
                            _cancel(ctx)
                            return f.read(size)
                    archive.addfile(entry, Reader())
                if i == 1 or i % 100 == 0 or i == len(files):
                    ctx.progress(0.30 + 0.35 * i / len(files), f"Pakker {i}/{len(files)}")
        ctx.log("Skriver info.xml og ytre EPP-logg …")
        epp.write_info(aic_dir / "info.xml", ip, meta, created, _make_info(tar_path, ip + ".tar", ctx))
        epp.write_log(ip_dir / "log.xml", ip, aic, meta, _ts(), actor, True)
        ctx.log("Kontrollerer XSD, EPP-logg, filinventar og SHA-256 i faktisk TAR …")
        verified = epp.validate_epp_package(aic_dir, cancelled=ctx.cancelled,
                                            progress=lambda f, m: ctx.progress(0.68 + 0.31*f, m))
        _cancel(ctx)
        if target.exists():
            raise FileExistsError("Målmappen finnes allerede: " + str(target))
        aic_dir.rename(target)
        ctx.progress(1.0, "DIAS SIP/AIC ferdig og lokalt verifisert (ikke EPP-ingest)")
        return target, {"aic_path": str(target), "source_root": str(source_root or ""),
                        "file_count": len(info) - 3, "source_file_count": source_count,
                        "extra_file_count": len(extras), "estimated_bytes": estimated,
                        "verification": verified,
                        **({"plan_id": plan.id, "plan_payload_count": len(info) - 3}
                           if plan is not None else {})}
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def _build_package(source_root, out_root, meta, ctx, source_file_count):
    """Compatibility entry point for callers of the existing packer."""
    target, data = _pack(source_root, out_root, meta, ctx)
    return target, data["extra_file_count"]


def create_standalone_package(content_root, output_root, meta, *,
                              administrative_root=None, descriptive_root=None,
                              settings=None, progress=None, log=None, cancelled=None, plan=None):
    """Explicit independent package operation. No active job, no Work writes."""
    if (plan is None and not str(content_root or "").strip()) or not str(output_root or "").strip():
        raise ValueError("Velg både arkivinnhold og utdatamappe.")
    extras = _normalise_extra_files(meta.get("extra_files", "[]"))
    for path, dest in ((administrative_root, "administrative_metadata"),
                       (descriptive_root, "descriptive_metadata")):
        if path:
            extras.append({"kind": "folder", "src": str(path), "dest": dest})
    params = {**meta, "extra_files": extras}
    if plan is not None and (content_root or administrative_root or descriptive_root or extras):
        raise ValueError("Bruk enten eksplisitt pakkeplan eller kildemapper, ikke begge.")
    ctx = OperationContext(extraction_root=Path(content_root or output_root), settings=dict(settings or {}),
                           progress_cb=progress, log_cb=log, cancelled_cb=cancelled)
    _, data = _pack(Path(content_root) if content_root else None, Path(output_root), params, ctx, plan=plan)
    return data


class DiasPackageOperation(BaseOperation):
    premis_record = True
    premis_event_type = "Creation"
    premis_event_label = "DIAS SIP/AIC-pakking"
    definition = OperationDefinition(
        operation_id="dias_package", name="DIAS-pakking (SIP/AIC)",
        description="Pakker valgt Noark 5-uttrekk som KDRS/EPP DIAS SIP/AIC med lokal verifikasjon.",
        execution_target=ExecutionTarget.EITHER, category="SIP/AIC-Pakking", status_level=2,
    )

    def __init__(self):
        self.params = dict(DEFAULT_PARAMS)

    def configure(self, params):
        self.params = {**DEFAULT_PARAMS, **params}

    def can_run(self, ctx):
        extraction = ctx.source or Noark5Extraction.detect(ctx.extraction_root)
        if not extraction.is_noark5_candidate:
            return False, "Valgt mappe inneholder ikke arkivstruktur.xml."
        try:
            _validate_meta(self.params)
            _normalise_extra_files(self.params.get("extra_files", "[]"))
        except ValueError as exc:
            return False, str(exc)
        return True, ""

    def premis_output_dir(self, result, ctx):
        if result.ok and result.data.get("aic_path"):
            return Path(str(result.data["aic_path"])).parent
        configured = str(self.params.get("output_dir", "") or "").strip()
        return Path(configured) if configured else super().premis_output_dir(result, ctx)

    def premis_detail(self, result, ctx):
        if result.ok and result.data:
            return (f"DIAS-pakke opprettet: {Path(str(result.data.get('aic_path', ''))).name}; "
                    f"kilde={result.data.get('source_root', '')}; filer={result.data.get('file_count', '')}")
        return result.message or ""

    def run(self, ctx):
        extraction = ctx.source or Noark5Extraction.detect(ctx.extraction_root)
        arkivstruktur = extraction.metadata_files.get("arkivstruktur")
        source_root = Path(arkivstruktur).parent if arkivstruktur else extraction.root
        out_root = Path(str(self.params.get("output_dir", "")).strip() or source_root.parent)
        try:
            target, data = _pack(source_root, out_root, self.params, ctx)
        except Exception as exc:
            return OperationResult(False, f"DIAS-pakking feilet: {exc}")
        return OperationResult(True, f"DIAS-pakke opprettet: {target.name}", data=data, outputs=[str(target)])
