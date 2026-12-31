"""Explicit, read-only SIP payload plan shared by the Qt entry points.

No scans at pack time can add unreviewed files. A draft is a local reference
list, not a preservation manifest or approval. File fingerprints are stat
snapshots, not an authenticity claim; the packer hashes the actual bytes.
"""
from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path, PurePosixPath
from uuid import UUID, uuid4

from .dias_package import _BASE_DIRS, _ALLOWED_EXTRA_ROOTS, _RESERVED_EXTRA_DESTS, _stat_regular, _valid_rel, _walk, _inside

GENERATED = ("mets.xml", "mets.xsd", "log.xml", "administrative_metadata/premis.xml",
             "administrative_metadata/DIAS_PREMIS.xsd")
REPO = "administrative_metadata/repository_operations"


def checked_path(path, *, directory=False):
    path = Path(os.path.abspath(path))
    # Check ancestors too, including junctions on Windows.
    for parent in reversed(path.parents):
        _stat_regular(parent, directory=True)
    s = _stat_regular(path, directory=directory)
    return path, s


def fingerprint(path):
    path, s = checked_path(path)
    return (s.st_size, s.st_mtime_ns, s.st_ino, s.st_dev)


@dataclass(frozen=True)
class Entry:
    dest: str
    source: str = ""
    directory: bool = False
    origin: str = "Manuelt"
    stamp: tuple = ()


class PackagePlan:
    def __init__(self):
        self.id = str(uuid4())
        self.entries = {p: Entry(p, directory=True, origin="Fast struktur") for p in _BASE_DIRS}
        self.guards = set()
        self.binding = ""

    def clone(self):
        other = PackagePlan()
        other.id, other.entries, other.guards, other.binding = (
            self.id, dict(self.entries), set(self.guards), self.binding)
        return other

    def _insert(self, entries):
        # All-or-nothing, including case-fold collisions and generated paths.
        proposed = dict(self.entries)
        occupied = {p.casefold(): p for p in proposed}
        def add(e):
            if not isinstance(e.dest, str):
                raise ValueError("Pakkestien må være tekst.")
            dest = _valid_rel(e.dest)
            if dest.split("/")[0] not in _ALLOWED_EXTRA_ROOTS or dest.casefold() in _RESERVED_EXTRA_DESTS:
                raise ValueError("Reservert eller ugyldig pakkesti: " + dest)
            for parent in reversed(PurePosixPath(dest).parents):
                if str(parent) != "." and str(parent) not in proposed:
                    add(Entry(str(parent), directory=True, origin="Mappe"))
                elif str(parent) in proposed and not proposed[str(parent)].directory:
                    raise ValueError("Fil brukes som mappe: " + str(parent))
            prev = occupied.get(dest.casefold())
            if prev:
                old = proposed[prev]
                if prev == dest and old.directory and e.directory:
                    return
                raise ValueError("Kolliderende pakkesti: " + dest)
            occupied[dest.casefold()] = dest
            proposed[dest] = e
        for entry in entries:
            add(entry)
        self.entries = proposed

    def add_file(self, source, dest, origin="Manuelt"):
        self.add_files([(source, dest)], origin=origin)

    def add_files(self, pairs, *, origin="Manuelt"):
        entries, guards = [], set()
        for source, dest in pairs:
            source, s = checked_path(source)
            entries.append(Entry(dest, str(source), False, origin,
                                 (s.st_size, s.st_mtime_ns, s.st_ino, s.st_dev)))
            guards.add(str(source.parent))
        self._insert(entries)
        self.guards.update(guards)

    def add_folder(self, source, dest, *, contents=False, origin="Importert"):
        source, _ = checked_path(source, directory=True)
        root = dest if contents else dest + "/" + source.name
        self._insert([Entry(root, directory=True, origin=origin)] + [
            Entry(root + "/" + p.relative_to(source).as_posix(), "" if is_dir else str(p),
                  is_dir, origin, () if is_dir else fingerprint(p))
            for p, is_dir in _walk(source)])
        self.guards.add(str(source))

    def import_sip(self, source):
        source, _ = checked_path(source, directory=True)
        candidate = self.clone()
        if not (source / "content").is_dir():
            raise ValueError("SIP-roten må inneholde content.")
        for name in _ALLOWED_EXTRA_ROOTS:
            p = source / name
            if p.exists() or p.is_symlink():
                candidate.add_folder(p, name, contents=True, origin="SIP-import")
        self.entries, self.guards = candidate.entries, candidate.guards

    def mkdir(self, dest):
        if dest in self.entries:
            raise ValueError("Pakkestien finnes allerede.")
        self._insert([Entry(dest, directory=True)])

    def remove(self, dest):
        if dest not in self.entries or dest in _BASE_DIRS:
            raise ValueError("Fast eller generert struktur kan ikke fjernes.")
        self.entries = {p: v for p, v in self.entries.items() if p != dest and not p.startswith(dest + "/")}

    def move(self, old, new):
        if old not in self.entries or old in _BASE_DIRS or new.startswith(old + "/"):
            raise ValueError("Kan ikke flytte fast struktur eller inn i seg selv.")
        if old == new:
            return
        from dataclasses import replace
        items = [replace(e, dest=new + p[len(old):]) for p, e in self.entries.items()
                 if p == old or p.startswith(old + "/")]
        copy = self.clone()
        copy.remove(old)
        copy._insert(items)
        self.entries = copy.entries

    def issues(self):
        result = {}
        for p, e in self.entries.items():
            if e.directory:
                continue
            try:
                if fingerprint(e.source) != e.stamp:
                    result[p] = "Endret siden valg"
            except (OSError, ValueError):
                result[p] = "Mangler / utrygg kilde"
        return result

    def accept_current(self, dest):
        from dataclasses import replace
        e = self.entries[dest]
        if e.directory:
            raise ValueError("Velg en kildefil.")
        self.entries[dest] = replace(e, stamp=fingerprint(e.source))

    def freeze(self, output, cancelled=None):
        out = Path(output).resolve()
        for g in self.guards:
            if _inside(out, Path(g).resolve()):
                raise ValueError("Utdatamappen kan ikke ligge i valgt kilde: " + g)
        files, dirs = {}, {}
        for p, e in self.entries.items():
            if cancelled and cancelled():
                raise RuntimeError("Operasjonen ble avbrutt.")
            if e.directory:
                dirs[p] = None
            else:
                if fingerprint(e.source) != e.stamp:
                    raise ValueError("Kildefil endret siden planvalg: " + p)
                if _inside(out, Path(e.source).parent.resolve()):
                    raise ValueError("Utdatamappen kan ikke ligge i valgt kilde.")
                files[p] = Path(e.source)
        count = sum(p.startswith("content/") for p in files)
        if not count:
            raise ValueError("Arkivinnholdet inneholder ingen filer.")
        return files, dirs, count

    def save(self, path, meta, output):
        path = Path(path)
        target = path.resolve()
        protected = set(self.guards) | {str(Path(e.source).parent) for e in self.entries.values() if e.source}
        if any(_inside(target, Path(g).resolve()) for g in protected):
            raise ValueError("Utkast må lagres utenfor valgte kilder.")
        record = {"format": "DWM-DIAS-plan", "version": 1, "id": self.id,
                  "binding": self.binding, "metadata": dict(meta), "output": str(output),
                  "guards": sorted(self.guards), "entries": [asdict(e) for e in self.entries.values()]}
        # Exclusive create: do not silently overwrite an existing draft or follow link.
        payload = json.dumps(record, ensure_ascii=False, indent=2)
        with path.open("x", encoding="utf-8") as f:
            f.write(payload)

    @classmethod
    def load(cls, path):
        record = json.loads(Path(path).read_text(encoding="utf-8"))
        if not isinstance(record, dict):
            raise ValueError("Ugyldig pakkeutkast.")
        if record.get("format") != "DWM-DIAS-plan" or record.get("version") != 1:
            raise ValueError("Ukjent pakkeutkastformat.")
        result = cls()
        result.id = str(UUID(record["id"]))
        result.binding = str(record.get("binding", ""))
        guards = record["guards"]
        if not isinstance(guards, list) or not all(isinstance(g, str) and Path(g).is_absolute() for g in guards):
            raise ValueError("Ugyldige kildevern i utkastet.")
        result.guards = set(guards)
        entries = []
        if not isinstance(record["entries"], list):
            raise ValueError("Ugyldig liste i pakkeutkast.")
        for raw in record["entries"]:
            if not isinstance(raw, dict):
                raise ValueError("Ugyldig planoppføring.")
            e = Entry(raw["dest"], raw["source"], raw["directory"], raw["origin"], tuple(raw["stamp"]))
            if not all(isinstance(v, str) for v in (e.dest, e.source, e.origin)) or not isinstance(e.directory, bool):
                raise ValueError("Ugyldig planoppføring.")
            if e.directory:
                if e.source or e.stamp:
                    raise ValueError("Ugyldig mappeoppføring.")
            elif not Path(e.source).is_absolute() or len(e.stamp) != 4 or not all(isinstance(v, int) for v in e.stamp):
                raise ValueError("Ugyldig kildefil i utkast.")
            entries.append(e)
        result._insert(entries)
        if not isinstance(record["metadata"], dict) or not isinstance(record["output"], str):
            raise ValueError("Ugyldige metadata i utkast.")
        return result, record["metadata"], record["output"]


def swm_suggestions(folder):
    """Only named, recognizable SWM outputs; never automatically choose a run."""
    folder, _ = checked_path(folder, directory=True)
    candidates = []
    for p in sorted(folder.iterdir(), key=lambda p: p.name.casefold()):
        low = p.name.casefold()
        if p.is_file() and not p.is_symlink():
            if low.endswith(".siard"):
                dest = "content/" + p.name
            elif low.endswith((".sha256", ".siardwf")):
                dest = "administrative_metadata/" + p.name
            elif (low.endswith(".log") or low.endswith("_premis.xml") or
                  low.endswith("_blob_konvertering.csv") or
                  low.endswith(".csv") and "blob_konvertering" in low or
                  low.endswith(".pdf") and ("_metadata_rapport" in low or "_workflow_rapport" in low)):
                dest = REPO + "/" + p.name
            elif low.endswith(".txt"):
                # Descriptive DBPTK export is not proven by extension; user explicitly chooses.
                dest = "descriptive_metadata/" + p.name
            else:
                continue
            checked_path(p)
            candidates.append((p, dest))
        elif low == "depotrapporter" and p.is_dir() and not p.is_symlink():
            checked_path(p, directory=True)
            for child in sorted(p.iterdir()):
                if child.suffix.lower() == ".pdf" and child.is_file() and not child.is_symlink():
                    checked_path(child)
                    candidates.append((child, REPO + "/" + child.name))
    return candidates


def siard_period(path):
    """Read only the SIARD header, bounded; return exact date interval or None."""
    import re
    import zipfile
    from datetime import datetime
    from lxml import etree
    path, _ = checked_path(path)
    with zipfile.ZipFile(path) as z:
        entry = z.getinfo("header/metadata.xml")
        if entry.file_size > 32 * 1024 * 1024:
            raise ValueError("SIARD-header for stor for periodeoppslag.")
        root = etree.fromstring(z.read(entry), parser=etree.XMLParser(resolve_entities=False, no_network=True, load_dtd=False))
    values = root.xpath("//*[local-name()='dataOriginTimespan']/text()")
    if len(values) != 1:
        return None
    dates = re.findall(r"\b(?:\d{4}-\d{2}-\d{2}|\d{2}\.\d{2}\.\d{4})\b", values[0])
    if len(dates) != 2:
        return None
    parsed = tuple(datetime.strptime(d, "%Y-%m-%d" if "-" in d else "%d.%m.%Y").date().isoformat() for d in dates)
    return parsed if parsed[0] <= parsed[1] else None
