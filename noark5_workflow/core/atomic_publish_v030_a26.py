"""Bounded retry for atomic publication during transient Windows locks."""
from __future__ import annotations

import os
from pathlib import Path
from time import sleep

# ERROR_ACCESS_DENIED, ERROR_SHARING_VIOLATION, ERROR_LOCK_VIOLATION.
_RETRYABLE_WINERRORS = frozenset((5, 32, 33))
_RETRY_DELAYS = (0.05, 0.1, 0.2, 0.4, 0.8, 1.0)


def publish_atomic(source: Path, target: Path, *, replace_existing: bool = True,
                   before_attempt=None) -> None:
    """Retry the same rename, never delete a target or copy as fallback.

    For a new cache, refuse a pre-existing target on every attempt and use
    rename (which also refuses an existing target on Windows). Both paths
    must be on the same filesystem. Permanent failures propagate unchanged.
    """
    for attempt in range(len(_RETRY_DELAYS) + 1):
        # Revalidate after every wait, outside the retryable rename block.
        if before_attempt is not None:
            before_attempt()
        if not replace_existing and os.path.lexists(target):
            raise FileExistsError(f'Publiseringsmål finnes allerede: {target}')
        try:
            if replace_existing:
                source.replace(target)
            else:
                source.rename(target)
            return
        except OSError as exc:
            if (getattr(exc, 'winerror', None) not in _RETRYABLE_WINERRORS
                    or attempt == len(_RETRY_DELAYS)):
                raise
            sleep(_RETRY_DELAYS[attempt])
