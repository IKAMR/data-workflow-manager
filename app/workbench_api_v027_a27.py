"""Extend the existing guarded Setup API, not job or evidence persistence."""
from __future__ import annotations

from app.workbench_api_v024_a3 import DwmWorkbenchAPI as _PreviousAPI
from app.knowledge_v027_a27 import PATH_KEY, LANGUAGE_KEY, preferences, CACHE
from settings import save_config


class DwmWorkbenchAPI(_PreviousAPI):
    def save_setup(self, changes):
        keys = {PATH_KEY, LANGUAGE_KEY}
        if not keys.intersection(changes):
            return super().save_setup(changes)
        path, language = preferences({**self.settings, **changes})
        # An unchanged, offline optional package must not block unrelated Setup saves.
        old_path = self.settings.get(PATH_KEY, "")
        old_language = self.settings.get(LANGUAGE_KEY, "NO-BM")
        ordinary = {k: v for k, v in changes.items() if k not in keys}
        if (path, language) == (old_path, old_language):
            return super().save_setup(ordinary) if ordinary else dict(self.settings)
        # Validate a newly chosen path before any write; never substitute a different package.
        if path and path != old_path:
            CACHE.load(path, force=True)
        if ordinary:
            super().save_setup(ordinary)
        with self._guard:
            self._assert_idle()
            updates = {PATH_KEY: path, LANGUAGE_KEY: language}
            saved = save_config(updates)
            self.settings.update(updates)
        CACHE.clear()
        self._emit('setup.changed', message='Felles kunnskapsbase konfigurert')
        return dict(saved)
