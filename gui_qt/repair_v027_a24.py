"""A24: use the existing a15 dialog/worker, with explicit repair source choice.

Install only for a real Qt workbench. The earlier action closures resolve
AdditionalSubjobsDialog at call time, so both Basic and Advanced use this
same extension. No alternate execution engine or extra polling timer.
"""
from __future__ import annotations

from queue import Queue
from threading import Thread
from pathlib import Path

from app.repair_v027_a24 import A150, CHAIN, execute_aftercare
from app.validator_failure_v027_a22 import failures


def confirmation_labels(*, updating, resuming, manual=False):
    if resuming and updating:
        return 'Fortsett etterbehandling', 'Start etterbehandling'
    if manual:
        return ('Importer Arkade-rapport med etterbehandling', 'Importer og oppdater') if updating else ('Importer Arkade-rapport', 'Importer rapport')
    if updating:
        return 'Deljobb med etterbehandling', 'Start kjøring'
    return 'Separat deljobbkjøring', 'Kjør deljobb'


def install_repair_dialog():
    from gui_qt import additional_subjobs_v027_a14 as old
    if getattr(old.AdditionalSubjobsDialog, '_a24_repair_dialog', False):
        return
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QFileDialog, QMessageBox, QPushButton
    from app.aftercare_v027_a15 import aftercare_plan, aftercare_summary, read_aftercare, affected_operations
    from app.additional_subjobs_v027_a14 import (additional_ids, add_additional_subjob,
        extended_workflow, inspect_additional_subjob, SIEGFRIED)
    from app.workflow_dependencies_v022_a7 import dependency_label

    class RepairDialog(old.AdditionalSubjobsDialog):
        _a24_repair_dialog = True

        def __init__(self, *args, **kwargs):
            self._manual_report = None
            self._a35_reuse_errors = {}
            super().__init__(*args, **kwargs)
            self._import_button = QPushButton('Importer manuelt kjørt Arkade Noark 5-rapport…', self)
            self._import_button.setToolTip('Velg original JSON-rapport for nøyaktig denne Source. Ingen ny Arkade-kjøring.')
            self._import_button.clicked.connect(self._choose_manual)
            self.layout().insertWidget(self.layout().indexOf(self.note), self._import_button)
            self.auto_refresh.toggled.connect(self._update)
            self.resume.toggled.connect(self._update)
            self.table.itemChanged.connect(self._update)
            self._update()

        def _selected_jobs(self):
            return [job_id for i, job_id in enumerate(self._job_ids)
                    if self.table.item(i, 0).checkState() == Qt.CheckState.Checked]

        def _repair_job(self):
            ids = self._selected_jobs()
            if self.operation.currentData() != A150 or len(ids) != 1:
                return None
            job = self.api._require_job(ids[0])
            return job if A150 in failures(job) and job.next_operation_index == len(job.workflow_ids) else None

        def _can_resume(self, job, oid):
            record = read_aftercare(job)
            possible = (record.get('source_operation') == oid and record.get('source_completed') is True
                        and record.get('status') in ('pending', 'running', 'blocked'))
            if not possible or oid != SIEGFRIED:
                return possible
            key = (job.job_id, record.get('source_run_id'))
            if key not in self._a35_reuse_errors:
                try:
                    from app.aftercare_v027_a15 import _work
                    from app.siegfried_binding_v027_a35 import resolve_binding
                    resolve_binding(_work(self.api, job.job_id), key[1])
                    self._a35_reuse_errors[key] = ''
                except (OSError, ValueError, RuntimeError, TypeError, KeyError) as exc:
                    self._a35_reuse_errors[key] = str(exc)
            return not self._a35_reuse_errors[key]

        def _reuse_error(self, job):
            return self._a35_reuse_errors.get((job.job_id, read_aftercare(job).get('source_run_id')), '')

        def _update(self, *_args):
            # itemChanged can fire when the original _update writes the plan
            # column. Block table signals and avoid re-entrant label changes.
            if getattr(self, '_a24_updating', False):
                return
            self._a24_updating = True
            previous = self.table.blockSignals(True) if hasattr(self, 'table') else None
            try:
                super()._update()
                if not hasattr(self, '_import_button'):
                    return
                ids = self._selected_jobs()
                oid = self.operation.currentData()
                selected = [self.api._require_job(jid) for jid in ids]
                resumes = sum(self._can_resume(job, oid) for job in selected)
                self.resume.setVisible(bool(resumes) and self._manual_report is None)
                self.resume.setEnabled(self.auto_refresh.isChecked())
                self.resume.setText(f'Fortsett ufullstendig etterbehandling ({resumes} jobb(er)) uten ny teknisk kjøring')
                job = self._repair_job()
                if self._manual_report and (job is None or job.job_id != self._manual_report[0]):
                    self._manual_report = None
                self._import_button.setVisible(job is not None)
                self._import_button.setEnabled(job is not None and not resumes)
                self._import_button.setText('Bytt valgt Arkade-rapport…' if self._manual_report else 'Importer manuelt kjørt Arkade Noark 5-rapport…')
                counts = ', '.join(f'{j.job_id}: {j.next_operation_index}/{len(j.workflow_ids)}' for j in selected)
                text = 'Hovedjobbens fremdrift og tidligere kjørehistorikk beholdes.'
                if counts:
                    text += ' Lagret status: ' + counts + '.'
                if job is not None:
                    text += ' A150-avviket fjernes først etter verifisert A200–A260. A140 og A160 gjenbrukes.'
                    if self._manual_report:
                        text += '\nValgt manuell rapport: ' + str(self._manual_report[1]) + ' (operatørbekreftet Source; ikke ny CLI-kjøring).'
                if not self.auto_refresh.isChecked():
                    text += ' Etterbehandling utsettes; tidligere rapporter kan være utdaterte.'
                else:
                    text += ' Bare berørte etterjobber kjøres i avhengighetsrekkefølge.'
                text += ' Ny evidens kan kreve ny faglig gjennomgang; historiske merknader beholdes.'
                self.note.setText(text)
                self.go.setText('Importer rapport…' if self._manual_report else
                    'Fortsett etterbehandling…' if resumes and self.resume.isChecked() and self.auto_refresh.isChecked() else 'Kjør valgte deljobber…')
                for i, jid in enumerate(self._job_ids):
                    if jid in ids and self._can_resume(self.api._require_job(jid), oid) and self.resume.isChecked() and self.auto_refresh.isChecked():
                        state = read_aftercare(self.api._require_job(jid))
                        pending = ', '.join(dependency_label(x) for x in state.get('pending', []))
                        self.table.item(i, 2).setText('Gjenbruk teknisk resultat. Etterjobber: ' + (pending or 'sluttverifisering'))
                    elif jid in ids and oid == SIEGFRIED:
                        error = self._reuse_error(self.api._require_job(jid))
                        if error:
                            item = self.table.item(i, 2)
                            item.setText('Ny A140 kreves: ' + error)
                            item.setToolTip(item.text())
                if self._manual_report:
                    self.table.item(self._job_ids.index(self._manual_report[0]), 2).setText('Importer valgt rapport; ingen ny A150 CLI-kjøring')
            finally:
                if previous is not None:
                    self.table.blockSignals(previous)
                self._a24_updating = False

        def _choose_manual(self):
            job = self._repair_job()
            if job is None:
                return
            file, _ = QFileDialog.getOpenFileName(self, 'Velg original Arkade Noark 5 JSON-rapport', '', 'JSON (*.json)')
            if not file:
                return
            answer = QMessageBox.question(self, 'Bekreft manuell Arkade-evidens',
                'Rapport: ' + file + '\n\nJobb: ' + job.job_id + ' – ' + job.name +
                '\nSource: ' + str(job.active_extraction_root) +
                '\n\nBekrefter du at rapporten kommer fra en fullført Noark 5-test på nøyaktig dette, uendrede uttrekket, uten teknisk avbrudd? '
                'DWM kan verifisere rapportformat og filhash, men den manuelle kildekoblingen er din bekreftelse, ikke en ny CLI-test.',
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No, QMessageBox.StandardButton.No)
            if answer == QMessageBox.StandardButton.Yes:
                self._manual_report = (job.job_id, Path(file))
                self._update()

        def _start(self):
            operation = self.operation.currentData()
            jobs = self._selected_jobs()
            if not operation or not jobs:
                QMessageBox.information(self, 'Velg deljobb', 'Velg minst ett uttrekk.')
                return
            if self.window._worker is not None or self.api.running:
                QMessageBox.warning(self, 'Kjøring pågår', 'Avslutt kjøringen før endringer.')
                return
            if not self.api.workspace().job_list_path:
                QMessageBox.warning(self, 'Lagre først', 'Lagre jobblisten før tilleggskjøring.')
                return
            update = self.auto_refresh.isChecked()
            resume = bool(update and self.resume.isVisible() and self.resume.isChecked())
            manual = self._manual_report
            if manual and (jobs != [manual[0]] or operation != A150):
                QMessageBox.warning(self, 'Velg én jobb', 'Manuell import må være knyttet til én bestemt A150-jobb.')
                return
            missing, warnings, errors, plan_text = [], [], [], []
            approved_warnings = set()
            resume_count = 0
            resume_by_job = {}
            self._a35_reuse_errors.clear()
            for job_id in jobs:
                try:
                    job = self.api._require_job(job_id)
                    eligible = self._can_resume(job, operation)
                    use_saved = resume and eligible
                    resume_by_job[job_id] = use_saved
                    if use_saved:
                        resume_count += 1
                    if operation not in job.workflow_ids and operation not in additional_ids(job):
                        missing.append(job_id)
                        extended_workflow(job, operation, self.catalog)
                    # A saved successful source and a manual report do not
                    # need a new CLI preflight (which could require a missing
                    # CLI installation). All actually executed steps do.
                    if operation in job.workflow_ids or operation in additional_ids(job):
                        plan = aftercare_plan(job, operation)
                        downstream = plan.downstream
                        unconfigured = plan.not_configured
                    else:
                        downstream = tuple(x for x in affected_operations(operation) if x in job.workflow_ids[:job.next_operation_index])
                        unconfigured = tuple(x for x in affected_operations(operation) if x not in job.workflow_ids)
                    if use_saved:
                        downstream = tuple(read_aftercare(job).get('pending') or ())
                    # For an A23 A150 repair, a24 intentionally rebuilds the
                    # whole chain, even if an old partial aftercare ran.
                    if A150 in failures(job) and operation == A150 and use_saved and not read_aftercare(job).get('a24_source'):
                        downstream = CHAIN
                    to_run = ([] if use_saved or manual else [operation]) + (list(downstream) if update else [])
                    for oid in to_run:
                        report = inspect_additional_subjob(self.api, job_id, oid)
                        errors.extend(f'{job_id} {dependency_label(oid)}: {i.message}' for i in report.errors)
                        errors.extend(f'{job_id} {dependency_label(oid)}: Work må klargjøres: {a.path}' for a in report.actions)
                        for item in report.warnings:
                            warnings.append(f'{job_id} {dependency_label(oid)}: {item.message}')
                            approved_warnings.add((oid, str(item.message)))
                    technical = '0 tekniske (gjenbruk)' if use_saved else '0 tekniske (manuell import)' if manual else '1 teknisk'
                    msg = f'{job_id}: {technical} + {len(downstream) if update else 0} etterjobber'
                    if operation == SIEGFRIED and not use_saved and self._reuse_error(job):
                        msg += ' – ny A140 kreves: ' + self._reuse_error(job)
                    if unconfigured:
                        msg += ' (ikke konfigurerte: ' + ', '.join(dependency_label(i) for i in unconfigured) + ')'
                    plan_text.append(msg)
                except Exception as exc:
                    errors.append(f'{job_id}: {exc}')
            if operation == SIEGFRIED and resume_count != len(jobs):
                from app.siegfried_tool_v0111_a3 import inspect_siegfried
                tool = inspect_siegfried(str(self.api.settings.get('sf_executable') or ''))
                if not tool.ok:
                    errors.append('Siegfried er ikke klar: ' + tool.message)
            if errors:
                QMessageBox.warning(self, 'Deljobb blokkert', '\n'.join(errors[:12]))
                return
            if len(warnings) > 8:
                QMessageBox.warning(self, 'For mange advarsler', 'Velg færre uttrekk slik at alle avvik kan vises og godkjennes.')
                return
            title, button = confirmation_labels(updating=update, resuming=resume_count == len(jobs), manual=bool(manual))
            question = QMessageBox(self)
            question.setWindowTitle(title)
            question.setIcon(QMessageBox.Icon.Warning)
            question.setText(old._full_name(operation, self.catalog) + '\n' + '\n'.join(plan_text) + '\n\n'
                + ('Avhengige etterjobber oppdateres automatisk.\n' if update else 'Etterbehandling UTSETTES; rapportene kan være utdaterte.\n')
                + ('A150-avviket fjernes først etter verifisert A200–A260.\n' if operation == A150 else '')
                + 'Hovedjobbens fremdrift og historikk beholdes. Ny evidens kan gjøre faglige vurderinger og rapporter utdaterte. Kjøringen er ikke en faglig godkjenning.\n\n'
                + ('Forhåndskontroll: ' + '\n'.join(warnings) + '\n\n' if warnings else '') + 'Gjennomføre?')
            yes = question.addButton(button, QMessageBox.ButtonRole.YesRole)
            no = question.addButton('Avbryt', QMessageBox.ButtonRole.NoRole)
            question.setDefaultButton(no)
            question.exec()
            if question.clickedButton() is not yes:
                return
            try:
                for job_id in missing:
                    add_additional_subjob(self.api, job_id, operation)
            except Exception as exc:
                QMessageBox.warning(self, 'Kunne ikke lagre tilleggskjøring', str(exc))
                return
            window = self.window
            window._batch_stop.clear()
            window._worker_messages = Queue()
            window._set_running_ui(True)
            window._append_log('a24: ' + old._full_name(operation, self.catalog) + f' for {len(jobs)} jobb(er).')
            approvals = tuple(approved_warnings)
            api = self.api

            def execute():
                try:
                    for job_id in jobs:
                        if window._batch_stop.is_set():
                            window._worker_messages.put(('info', 'a24: stoppet mellom jobber.'))
                            break
                        window._worker_messages.put(('selected', job_id))
                        def report_step(oid, ok, detail):
                            window._worker_messages.put(('info', f'{job_id} {dependency_label(oid)}: ' + ('OK' if ok else 'FEIL') + ' - ' + detail))
                        try:
                            ok = execute_aftercare(api, job_id, operation, update_dependents=update, resume=resume_by_job[job_id],
                                approved_warnings=approvals, cancelled=window._batch_stop.is_set, progress=report_step,
                                manual_report=manual[1] if manual else None, source_confirmed=bool(manual))
                            state = aftercare_summary(api._require_job(job_id))
                            window._worker_messages.put(('info', f'{job_id}: ' + ('OK' if ok else 'UTDATERT / FEIL') + ' - ' + state))
                        except Exception as exc:
                            window._worker_messages.put(('info', f'{job_id}: FEIL: {exc}'))
                except Exception as exc:
                    window._worker_messages.put(('error', str(exc)))
                finally:
                    window._worker_messages.put(('done', 'a24: deljobb/etterbehandling avsluttet.'))
            worker = Thread(target=execute, name='dwm-a24-aftercare', daemon=True)
            window._worker = worker
            worker.start()
            self.accept()

    old.AdditionalSubjobsDialog = RepairDialog
