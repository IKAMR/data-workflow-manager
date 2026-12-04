"""A51: one KS/report/status workflow over the existing A32/A33 classes."""
from __future__ import annotations

from noark5_workflow.reporting import observed_assessment_projection_v027_a51 as data


def install():
    from . import professional_status_v027_a33 as status_gui
    from . import professional_workshop_v027_a32 as report_gui
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel
    data.install_projection()
    if not getattr(status_gui.ProfessionalStatusDialog,'_a51_status',False):
        base=status_gui.ProfessionalStatusDialog
        class StatusWithObserved(base):
            _a51_status=True

            def _scope_changed(self,*args):
                result=super()._scope_changed(*args)
                if not self.model or self._building or not self.summary.selectedItems():
                    return result
                counts=data.summary(self.model['records'],self.scope_id)
                self.scope_detail.appendPlainText(
                    '\nObserverte metadata og verdier (egne registreringer):\n'
                    f"{counts['records']} verifiserte registreringer, derav {counts['groups']} samlingsvurderinger og {counts['objects']} objektvurderinger. "
                    f"{counts['current']} siste direkte vurderinger, {counts['history']} historiske, {counts['clarify']} siste vurderinger krever avklaring. "
                    f"{counts['blocked']} sperret.\n"
                    'Relaterte samlinger vises ved dokumentert medlemskap. Ikke nye KS-funn, summerte medlemmer eller godkjenningsvedtak.')
                return result

            def _record_changed(self,*args):
                result=super()._record_changed(*args)
                n=self.records.currentRow()
                if not 0<=n<len(self._visible_records):
                    return result
                row=self._visible_records[n]
                e=(row.get('evidence') or {}).get('observed_assessment') or {}
                if e.get('model')!=data.MODEL or row.get('blocked'):
                    return result
                text=[f"\nEksakt lagret omfang: {e['member_count']} {e['member_unit']}, {e['owner_count']} unike eiere.",
                      'Siste direkte vurdering for dette m\u00e5let.' if e['latest_for_target'] else 'Historisk vurdering for samme m\u00e5l.',
                      'Noark-versjon: '+str(e.get('noark_version') or 'Ukjent')]
                if self.scope_id.startswith('part:'):
                    sid=self.scope_id[5:]
                    text.append(f"I valgt arkivdel: {e['part_counts'].get(sid,0)} {e['member_unit']}, {e['part_owner_counts'].get(sid,0)} eiere.")
                if e['unassigned_members']:
                    text.append(f"Uten sikker arkivdel: {e['unassigned_members']} {e['member_unit']}.")
                text += ['Indeks: '+e['target']['binding']['index'], 'SHA-256: '+e['target']['binding']['index_sha256'],
                         'Original XML er ikke lest p\u00e5 nytt; historisk lagret indeks er verifisert. Ingen automatisk godkjenning.']
                self.record_detail.appendPlainText('\n'.join(text))
                return result
        status_gui.ProfessionalStatusDialog=StatusWithObserved
    if getattr(report_gui,'_a51_report_workflow',False):
        return
    base_factory=report_gui.extend_ks_workshop
    def extend(base):
        previous=base_factory(base)
        class KSWithReport(previous):
            def _build_ui(self):
                super()._build_ui()
                self._a51_preview_current=False
                self.a32_scope.setItemText(self.a32_scope.findData('ks'),'KS til arkivskaper')
                self.a32_scope.setItemText(self.a32_scope.findData('depot'),'Depotets dokumentasjon')
                self.a32_scope.setToolTip('Velg mottaker for forh\u00e5ndsvisning. Mottakere for faglige tillegg velges i Velg faglig rapportinnhold.')
                self.a51_report_help=QLabel(self.preview_browser.parentWidget())
                self.a51_report_help.setTextFormat(Qt.TextFormat.PlainText)
                self.a51_report_help.setWordWrap(True)
                layout=self.preview_browser.parentWidget().layout()
                layout.insertWidget(layout.indexOf(self.preview_browser),self.a51_report_help)
                self.a32_scope.currentIndexChanged.connect(self._a51_invalidate_preview)
                self.recommendation.currentIndexChanged.connect(self._a51_invalidate_preview)
                self.recommendation_note.textChanged.connect(self._a51_invalidate_preview)
                for box in self.section_checks.values():
                    box.toggled.connect(self._a51_invalidate_preview)
                self._a51_invalidate_preview()

            def _a51_invalidate_preview(self,*_):
                if not hasattr(self,'a51_report_help'):
                    return
                self._a51_preview_current=False
                # Old preview cannot be mistaken for the latest choice.
                self.preview_browser.clear()
                self.a51_report_help.setText('1. Velg mottaker for forh\u00e5ndsvisning og faglig rapportinnhold (KS/depot separat). '
                    '2. Begrunn eventuell faglig innstilling. 3. Forh\u00e5ndsvis. 4. Generer rapportpakke. '
                    'Komplett pakke er intern; bruk delingsoversikten per mottaker. Utkast og innstilling er ikke vedtak.')

            def _reload(self,*args,**kwargs):
                result=super()._reload(*args,**kwargs)
                if not getattr(self,'_a13_export_busy',False):
                    self._a51_invalidate_preview()
                return result

            def _a32_choose(self,*args,**kwargs):
                ok=super()._a32_choose(*args,**kwargs)
                if ok:
                    self._a51_invalidate_preview()
                return ok

            def _preview(self):
                self._a51_invalidate_preview()
                self.a13_export_status.setText('Forh\u00e5ndsvisning av valgt mottaker avventes.')
                result=super()._preview()
                if self.a13_export_status.text().startswith('Verifisert rapportoversikt'):
                    self._a51_preview_current=True
                    self.a51_report_help.setText('Forh\u00e5ndsvisning av '+self.a32_scope.currentText()+
                        ' for gjeldende valg. Kontroller teksten og generer ved behov. Eksport verifiserer grunnlaget p\u00e5 nytt. Ingen automatisk godkjenning.')
                return result

            def _a13_report_ready(self,result):
                super()._a13_report_ready(result)
                self.a51_report_help.setText('Rapportpakke generert som UTKAST. ks-delingsoversikt.json og depot-delingsoversikt.json '
                    'viser separate mottakerfiler og SHA-256. Komplett pakke med evidensmanifest er internt grunnlag. '
                    'Kontroller mottaker og innhold f\u00f8r utlevering eller bevaringsutvalg. Ingen nytt vedtak registrert.')
        return KSWithReport
    report_gui.extend_ks_workshop=extend
    report_gui._a51_report_workflow=True
