"""Migrate all DWM Qt preference namespaces, retaining exact namespace keys.

The ordinary QSettings constructors retain their old organization/application
names and therefore their behavior; only the storage format and path change.
"""
from __future__ import annotations

import json
from hashlib import sha256
import os
from pathlib import Path

from app.user_data_v032_a13 import (
    MIGRATION, TEST_ROOT, MigrationError, _mkdir, _safe, _exists, _write_json,
    ensure_data_root, migration_lock, resolve_legacy_file_reference,
)

ORGANIZATION = "IKAMR"
NAMESPACES = ("", "DWM-Qt", "Data Workflow Manager", "DataWorkflowManager")


SYSTEM_LABELS = "a8/system_profile_labels"


def merged_system_profiles(current, old):
    """Keep all usable named legacy system profiles in the existing lookup."""
    from noark5_workflow.reporting.report_process_v030_a23 import system_description_key
    if SYSTEM_LABELS not in old:
        return {}
    try:
        labels = json.loads(str(current.get(SYSTEM_LABELS, "{}")))
        legacy = json.loads(str(old[SYSTEM_LABELS]))
        if not isinstance(labels, dict) or not isinstance(legacy, dict):
            return {}
        if not all(isinstance(key, str) for key in (*labels, *legacy)):
            return {}
    except (ValueError, TypeError):
        return {}
    result = {}
    for label, flag in legacy.items():
        try:
            key = system_description_key(label)
        except ValueError:
            continue
        if key not in old:
            continue
        value = old[key]
        if key in current and current[key] != value:
            suffix = " (migrert " + sha256(str(value).encode("utf-8")).hexdigest()[:12] + ")"
            copy = label[:250-len(suffix)] + suffix
            copy_key = system_description_key(copy)
            if copy_key in current and current[copy_key] != value:
                continue   # exact legacy bytes remain in the snapshot
            result[copy_key] = value
            labels[copy] = flag
        else:
            if not any(name.casefold() == label.casefold() for name in labels):
                labels[label] = flag
    result[SYSTEM_LABELS] = json.dumps(labels, ensure_ascii=False)
    return result


def _same_value(left, right):
    """INI stores scalar numeric types textually; preserve logical value."""
    if left == right:
        return True
    for scalar, text in ((left, right), (right, left)):
        if isinstance(text, str):
            if isinstance(scalar, bool):
                if text.casefold() == str(scalar).casefold():
                    return True
            elif isinstance(scalar, (int, float)) and str(scalar) == text:
                return True
    return False


def configure_qt_storage(root=None, *, source_factory=None):
    from PySide6.QtCore import QSettings
    root = ensure_data_root() if root is None else Path(root)
    scope = QSettings.Scope.UserScope
    ini = QSettings.Format.IniFormat
    native = QSettings.Format.NativeFormat
    with migration_lock(root):
        location = root / "qt"
        _mkdir(location)
        _mkdir(location / ORGANIZATION)
        # Snapshot both previous formats BEFORE changing the QSettings path.
        # On Windows native is the registry; it is not deleted.
        backup = root / MIGRATION / "qt"
        _mkdir(backup)
        marker = backup / "manifest.json"
        if _exists(marker):
            _safe(marker)
            info = json.loads(marker.read_text(encoding="utf-8"))
        else:
            info = None
        if info is None:
            def old_settings(fmt, namespace):
                return QSettings(fmt, scope, ORGANIZATION, namespace)
            sources = source_factory or old_settings
            snapshots = []
            for index, namespace in enumerate(NAMESPACES):
                for label, fmt in (("native", native), ("ini", ini)):
                    path = backup / f"{index}-{label}.ini"
                    if _exists(path):
                        _safe(path)
                    snapshot = QSettings(str(path), ini)
                    snapshot.setFallbacksEnabled(False)
                    if source_factory is not None or not os.environ.get(TEST_ROOT):
                        source = sources(fmt, namespace)
                        source.setFallbacksEnabled(False)
                        source.sync()
                        if source.status() != QSettings.Status.NoError:
                            raise MigrationError("Kunne ikke lese tidligere Qt-innstillinger")
                        for key in source.allKeys():
                            if not snapshot.contains(key):
                                snapshot.setValue(key, source.value(key))
                        snapshot.sync()
                        if (snapshot.status() != QSettings.Status.NoError or
                                not set(source.allKeys()) <= set(snapshot.allKeys())):
                            raise MigrationError("Qt-sikkerhetskopi kunne ikke verifiseres")
                        for key in source.allKeys():
                            if not _same_value(snapshot.value(key), source.value(key)):
                                raise MigrationError("Qt-sikkerhetskopien avviker fra kilden")
                    snapshots.append((namespace, path))
        QSettings.setPath(ini, scope, str(location))
        QSettings.setDefaultFormat(ini)
        if info is None:
            copied = conflicts = 0
            for namespace, path in snapshots:
                source = QSettings(str(path), ini)
                source.setFallbacksEnabled(False)
                target = QSettings(ini, scope, ORGANIZATION, namespace)
                target.setFallbacksEnabled(False)
                if not Path(target.fileName()).resolve().is_relative_to(location.resolve()):
                    raise MigrationError("Qt-innstillinger peker utenfor den nye datamappen")
                prior = backup / ("previous-" + str(NAMESPACES.index(namespace)) + ".ini")
                if _exists(prior):
                    _safe(prior)
                previous = QSettings(str(prior), ini)
                previous.setFallbacksEnabled(False)
                edits = merged_system_profiles(
                    {key: target.value(key) for key in target.allKeys()},
                    {key: source.value(key) for key in source.allKeys()})
                # Legacy per-report logo selectors stored an absolute path,
                # unlike content-addressed depot profiles. Rebase only verified
                # files from retired DWM folders; never change external paths.
                for key in set(source.allKeys()) | set(target.allKeys()):
                    if key.startswith("a8/depot_logo/"):
                        value = target.value(key) if target.contains(key) else source.value(key)
                        updated = resolve_legacy_file_reference(root, value)
                        if updated != value:
                            edits[key] = updated
                # Persist prior values before updating even the search index.
                for key, val in edits.items():
                    if target.contains(key) and not _same_value(target.value(key), val) and not previous.contains(key):
                        previous.setValue(key, target.value(key))
                previous.sync()
                if previous.status() != QSettings.Status.NoError:
                    raise MigrationError("Tidligere Qt-innstillinger kunne ikke sikres")
                for key in source.allKeys():
                    val = source.value(key)
                    if target.contains(key):
                        if not _same_value(target.value(key), val):
                            if not previous.contains(key):
                                previous.setValue(key, target.value(key))
                            conflicts += 1
                    else:
                        target.setValue(key, val)
                        copied += 1
                previous.sync()
                if previous.status() != QSettings.Status.NoError:
                    raise MigrationError("Tidligere Qt-innstillinger kunne ikke sikres")
                for key, val in edits.items():
                    target.setValue(key, val)
                target.sync()
                if (target.status() != QSettings.Status.NoError or
                        previous.status() != QSettings.Status.NoError or
                        not set(source.allKeys()) <= set(target.allKeys())):
                    raise MigrationError("Qt-migrering kunne ikke verifiseres")
                for key, val in edits.items():
                    if not _same_value(target.value(key), val):
                        raise MigrationError("Sammenslått systemprofil kunne ikke verifiseres")
                # Values that did not collide must be identical. Conflicting
                # source values remain in the validated snapshot above.
                for key in source.allKeys():
                    if not _same_value(target.value(key), source.value(key)) and not previous.contains(key) and key not in edits:
                        raise MigrationError("Qt-innstilling kunne ikke verifiseres")
            info = {"state": "complete", "copied": copied, "conflicts": conflicts}
            _write_json(marker, info)
    return info
