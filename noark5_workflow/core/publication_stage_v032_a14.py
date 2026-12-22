"""Unique staging for permanent Work artifacts under the destination parent."""
from pathlib import Path
import os
import tempfile
from uuid import uuid4


def publication_stage(parent: Path, *, prefix: str) -> Path:
    parent = Path(parent)
    if os.name != "nt":
        return Path(tempfile.mkdtemp(prefix=prefix, dir=parent))
    # Python 3.13+ mkdtemp uses mkdir(0700), which creates a user-specific
    # DACL on Windows. Rename retains that DACL after publication.
    # Default mkdir inherits the already-approved Work parent's ACL.
    # No chmod, ACL reset, or broader access than the parent.
    for _ in range(10):
        stage = parent / (prefix + uuid4().hex)
        try:
            stage.mkdir()
        except FileExistsError:
            continue
        return stage
    raise FileExistsError("Kunne ikke opprette unik publiseringsmappe")
