"""v0.2.0-a2 shared Setup plus a7 dependency-checked job workflows."""
from __future__ import annotations

from typing import Mapping, Iterable

from app.application_api import DwmApiError
from app.ui_start_preferences_v020_a2 import UI_SETUP_KEYS, validate_ui_preferences
from app.workbench_api_v0111_a2 import DwmWorkbenchAPI as _PreviousWorkbenchAPI
from settings import save_config


class DwmWorkbenchAPI(_PreviousWorkbenchAPI):
    def _emit(self, kind, job=None, *, message="", progress=None):
        # Session generation for early manual inventory. Selection and an
        # unchanged save are not edits. Actual run attempts and mutations
        # invalidate even if the eventual status/cursor equals the old one.
        from app.resource_survey_v027_a59 import invalidating_event
        if invalidating_event(kind):
            self._a59_generation = getattr(self, '_a59_generation', 0) + 1
        return super()._emit(kind, job, message=message, progress=progress)

    def set_workflow(self, job_id: str, operation_ids: Iterable[str]):
        """Validate sequence before changing cursor, Work or job-list state."""
        from app.workflow_dependencies_v022_a7 import validate_dependencies
        ids = tuple(str(value) for value in operation_ids)
        failures = validate_dependencies(ids)
        if failures:
            raise DwmApiError('Ugyldige avhengigheter i arbeidsflyten: ' + ' | '.join(failures))
        return super().set_workflow(job_id, ids)

    def planning_targets(self):
        """Immutable, authoritative joblist snapshot for the shared planner."""
        from app.run_planning_v027_a58 import Target
        with self._guard:
            rows = []
            for i, job in enumerate(self._batch.jobs(), 1):
                view = self._view(job, i)
                rows.append(Target(str(job.job_id), str(getattr(job, 'job_uid', '') or f'draft:{id(job)}'),
                    str(view.name or ''), str(view.source_extraction or ''),
                    str(view.effective_work_operations or ''), str(view.status),
                    int(view.current_operation), float(view.progress), tuple(job.workflow_ids),
                    str(job.profile_id or '')))
            return (str(self._path) if self._path is not None else None), tuple(rows)

    def apply_planned_workflows(self, expected_path, changes):
        """Validate ALL selected fresh jobs before changing ANY plan.

        Same Job objects and normal joblist/Work persistence. Never reset
        execution, substitute a job ID, or start a runner here.
        """
        from copy import deepcopy
        from app.run_planning_v027_a58 import Target, check_fresh, _checked
        from app.basic_start_v0111_a1 import ensure_separate_source_and_work
        from pathlib import Path
        changes = tuple((target, tuple(ids)) for target, ids in changes)
        if len({target.job_id for target, _ in changes}) != len(changes):
            raise DwmApiError('Samme jobb er valgt flere ganger.')
        with self._guard:
            self._assert_idle()
            if expected_path != (str(self._path) if self._path is not None else None):
                raise DwmApiError('Jobblisten er endret. Åpne kjøreplanlegging på nytt.')
            available = {job.job_id:(i,job) for i,job in enumerate(self._batch.jobs(),1)}
            catalog = self._registry_catalog()
            prepared = []
            for target, ids in changes:
                if target.job_id not in available:
                    raise DwmApiError('Valgt jobb finnes ikke lenger.')
                i, job = available[target.job_id]
                v = self._view(job, i)
                current = Target(str(job.job_id),str(getattr(job,'job_uid','') or f'draft:{id(job)}'),
                    str(v.name or ''),str(v.source_extraction or ''),str(v.effective_work_operations or ''),
                    str(v.status),int(v.current_operation),float(v.progress),tuple(job.workflow_ids),str(job.profile_id or ''))
                if current != target:
                    raise DwmApiError('Jobb eller kjøreplan endret: '+target.job_id)
                if ids == current.operations:
                    continue
                try:
                    check_fresh(current)
                    if job.job_id not in self._work_references and (Path(current.work)/'job.json').exists():
                        raise ValueError('Work har en annen eller ikke-verifisert jobbidentitet.')
                    if not current.source:
                        raise ValueError('Source mangler')
                    ensure_separate_source_and_work(Path(current.source),Path(current.work))
                    _checked(ids)
                    if set(ids)-set(catalog):
                        raise ValueError('Ukjente deljobber i kjøreplan')
                    if 'dias_package' in ids and 'dias_package' not in current.operations:
                        raise ValueError('AIP-pakking må konfigureres separat')
                except (OSError, ValueError, RuntimeError) as exc:
                    raise DwmApiError(str(exc)) from exc
                saved = deepcopy((job.workflow_ids, job.checkpoint_after, job.operation_params,
                    job.next_operation_index, job.progress, job.status, job.message))
                prepared.append((job, ids, saved))
            dirty = self._dirty
            try:
                for job, ids, _ in prepared:
                    job.set_workflow(ids)
                if prepared:
                    self._dirty = True
            except Exception:
                for job, _, saved in prepared:
                    (job.workflow_ids, job.checkpoint_after, job.operation_params,
                     job.next_operation_index, job.progress, job.status, job.message) = saved
                self._dirty = dirty
                raise
        # Existing save_job_list publishes these plans to the existing Work
        # references. No separate cache or alternate .n5jobs writer.
        for job, _, _ in prepared:
            self._emit('job.workflow_changed', job)
        return tuple(job.job_id for job, _, _ in prepared)

    def prepare_a7_postprocessing(self, job_id: str):
        """Explicitly extend a saved job; resume AFTER completed technical tests.

        Historical execution and findings are never silently recategorized.
        A completed job becomes READY with a cursor at the FIRST a7
        postprocessing task. An unrun draft simply gets the new sequence.
        Failed, running, waiting, or partially run jobs require manual review.
        """
        from app.workflow_dependencies_v022_a7 import (
            ensure_a7_processing, validate_dependencies, AFTER_TESTS,
        )
        from noark5_workflow.core.job import JobStatus
        with self._guard:
            self._assert_idle()
            if job_id in self._unavailable_work_ids:
                raise DwmApiError('Work er frakoblet. Kan ikke endre arbeidsflyten.')
            job = self._require_job(job_id)
            old = tuple(job.workflow_ids)
            proposed = ensure_a7_processing(old)
            if proposed == old:
                raise DwmApiError('Ingen a7-etterbehandling a legge til for denne jobben.')
            if job_id not in self._work_references:
                raise DwmApiError('Jobben maa ha autoritativ Work-jobb for a7-etterbehandling.')
            issues = validate_dependencies(proposed)
            if issues:
                raise DwmApiError('; '.join(issues))
            completed = (job.status == JobStatus.OK and
                         job.next_operation_index == len(old))
            fresh = (job.status == JobStatus.READY and
                     job.next_operation_index == 0 and
                     float(job.progress or 0) == 0)
            if not (completed or fresh):
                raise DwmApiError('Kun fullfort jobb eller helt ny, ikke-kjort jobb kan oppgraderes automatisk.')
            previous = (old, job.status, job.next_operation_index,
                        job.progress, job.message)
            job.set_workflow(proposed)
            if completed:
                technical = [oid for oid in proposed if oid not in AFTER_TESTS]
                job.next_operation_index = len(technical)
                job.progress = len(technical) / len(proposed)
                job.status = JobStatus.READY
                job.message = 'a7: tekniske kontroller bevart; etterbehandling venter'
            else:
                job.message = 'a7-arbeidsflyt klargjort, ingen kontroller kjort'
            self._dirty = True
            try:
                self._persist_work_event(job, 'workflow.a7_prepared', job.message)
            except Exception:
                job.workflow_ids = list(previous[0])
                job.status, job.next_operation_index, job.progress, job.message = previous[1:]
                raise
        self._emit('job.workflow_changed', job)
        return self.job_details(job_id)

    def save_setup(self, changes: Mapping[str, object]) -> dict:
        """Persist new run-profile settings through the same guarded Setup API.

        The old Setup API accepts only its historical keys, and would turn
        profile arrays into strings. Split off the two typed profile keys,
        validate the COMPLETE proposed collection first, then save in the
        existing Setup Save transaction. Existing job lists are untouched.
        """
        from app.run_profiles_v022_a9 import staged_profile_settings_valid

        from app.index_policy_v027_a54 import KEY, DEFAULT, from_settings
        from app.resource_survey_v027_a59 import AUTO_KEY, auto_policy
        index_policy = {}
        if AUTO_KEY in changes:
            try:
                index_policy[AUTO_KEY] = auto_policy({AUTO_KEY:changes[AUTO_KEY]})
            except ValueError as exc:
                raise DwmApiError(str(exc)) from exc
        if KEY in changes:
            try:
                index_policy[KEY] = (from_settings({KEY:changes[KEY]}) or DEFAULT).as_dict()
            except ValueError as exc:
                raise DwmApiError(str(exc)) from exc
        profile_keys = {'noark5_default_run_profile', 'noark5_custom_run_profiles'}
        profiles = {key: value for key, value in changes.items()
                    if key in profile_keys}
        ui_changes = {key: value for key, value in changes.items()
                      if key in UI_SETUP_KEYS}
        if not ui_changes and not profiles and not index_policy:
            return super().save_setup(changes)
        try:
            validated_ui = validate_ui_preferences(ui_changes) if ui_changes else {}
            if profiles:
                staged_profile_settings_valid({**self.settings, **profiles})
        except ValueError as exc:
            raise DwmApiError(str(exc)) from exc
        ordinary = {key: value for key, value in changes.items()
                    if key not in UI_SETUP_KEYS and key not in profile_keys and key not in (KEY, AUTO_KEY)}
        if ordinary:
            super().save_setup(ordinary)
        update = {**validated_ui, **profiles, **index_policy}
        with self._guard:
            self._assert_idle()
            saved = save_config(update)
            self.settings.update(update)
        self._emit('setup.changed', message='Oppstart, kjøreprofil og Setup lagret')
        return dict(saved)
