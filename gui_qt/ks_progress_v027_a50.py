"""A50: coherent KS navigation and direct-review progress without new storage."""
from __future__ import annotations

from app.observed_assessments_v027_a50 import ks_progress


def install():
    from . import ks_paged_v023_a12 as module
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLabel, QPushButton, QMessageBox
    base=module.KsWorkshopDialog
    if getattr(base,'_a50_progress_installed',False): return

    class KsWithProgress(base):
        _a50_progress_installed=True

        def _build_ui(self):
            super()._build_ui()
            self.a50_progress=QLabel(self); self.a50_progress.setWordWrap(True)
            self.a50_progress.setTextFormat(Qt.TextFormat.PlainText)
            self.a50_phase=QLabel(self); self.a50_phase.setWordWrap(True)
            self.a50_phase.setTextFormat(Qt.TextFormat.PlainText)
            self.a50_phase.setStyleSheet('font-weight: 600')
            outer=self.layout(); at=outer.indexOf(self.tabs)
            outer.insertWidget(at,self.a50_progress); outer.insertWidget(at+1,self.a50_phase)
            self.tabs.currentChanged.connect(self._a50_refresh_progress)
            self.a50_dakm=QPushButton('Sett inn DAKM-standardtekst…',self.guided_page)
            self.a50_dakm.setToolTip('For valgt funn med dokumentert M-ID og Noark-versjon. Teksten lagres bare med ordinær Lagre vurdering.')
            self.a50_dakm.clicked.connect(self._a50_insert_dakm)
            editor_layout=self.guided_comment.parentWidget().layout()
            editor_layout.insertWidget(max(0,editor_layout.indexOf(self.guided_comment)),self.a50_dakm)
            self.a50_dakm.setEnabled(False)
            self._a50_refresh_progress()

        def _a50_refresh_progress(self,*_):
            if not hasattr(self,'a50_progress'): return
            progress=ks_progress(getattr(self,'_a12_info',None),getattr(self,'_a12_reviews',None))
            if progress is None:
                self.a50_progress.setText('Fullstendig KS-grunnlag ikke klart eller ikke verifisert. Ingen beregnet faglig fremdrift.')
            else:
                self.a50_progress.setText(f"Hele uttrekket – {progress['total']} KS-funn | {progress['reviewed']} direkte vurdert | "
                    f"{progress['pending']} ikke vurdert | {progress['clarify']} krever avklaring (blant de vurderte). "
                    'Samlingsvurderinger og teknisk status telles separat.')
            name=self.tabs.tabText(self.tabs.currentIndex()) if self.tabs.currentIndex()>=0 else ''
            instructions={
                'Veiledet KS':'Velg et funn, undersøk kilden, registrer vurdering. Bruk filteret Ikke vurdert for å fortsette.',
                'Funn og vurderinger':'Gjennomgå eller finn konkrete funn. Bruk Veiledet KS for fullstendig, sidevis gjennomgang.',
                'Alle tester':'Se tekniske kontroller og kilder. Bestått test er ikke et depotvedtak.',
                'Arkivdeler':'Se omfang og registrer faglig kontekst per arkivdel.',
                'Kilder og evidens':'Kontroller kildegrunnlag før faglig konklusjon.',
                'Rapportutkast':'Velg faglig innhold og rapportseksjoner, begrunn innstilling, forhåndsvis og generer utkast. Ingen formell godkjenning.',
            }
            self.a50_phase.setText('Du er her: '+name+' | '+instructions.get(name,'Velg relevant arbeidsflate; rekkefølgen er ikke tvungen.'))
            if hasattr(self,'a50_dakm'):
                row=getattr(self,'_guided_current',None) or {}
                self.a50_dakm.setEnabled(bool(progress is not None and row.get('metadata_id') and row.get('noark_version') in ('3.1','4.0','5.0')))

        def _reload(self,*args,**kwargs):
            result=super()._reload(*args,**kwargs)
            self._a50_refresh_progress()
            return result

        def _a12_refill(self,*args,**kwargs):
            result=super()._a12_refill(*args,**kwargs)
            self._a50_refresh_progress()
            return result

        def _a12_failed(self,*args,**kwargs):
            result=super()._a12_failed(*args,**kwargs)
            self._a50_refresh_progress()
            return result

        def _guided_select(self,*args,**kwargs):
            result=super()._guided_select(*args,**kwargs)
            self._a50_refresh_progress()
            return result

        def _a50_insert_dakm(self,*_):
            row=getattr(self,'_guided_current',None)
            if not row or not getattr(self,'_a12_info',None) or getattr(self,'_a13_export_busy',False): return
            from .observed_assessments_v027_a50 import lookup_target
            from .knowledge_v027_a27 import _open_lookup
            from app.knowledge_v027_a27 import note_with_provenance
            try:
                target=lookup_target(row.get('metadata_id'),row.get('noark_version'))
                if target is None: return
                item=_open_lookup(self,target,insert=True)
                if item is None: return
                fragment=note_with_provenance(item.text,[item])
                before=self.guided_comment.toPlainText().rstrip()
                if fragment in before: return
                result=before+('\n\n' if before else '')+fragment
                # A13 has a bounded comment contract; never truncate provenance.
                from noark5_workflow.reporting.qa_review_v021_a13 import MAX_COMMENT
                if len(result)>MAX_COMMENT:
                    QMessageBox.warning(self,'Standardtekst','Tekst med proveniens overstiger grensen for KS-kommentar. Kort ned den eksisterende kommentaren først.'); return
                self.guided_comment.setPlainText(result)
                self.guided_comment.setFocus()
            except (OSError,ValueError,RuntimeError) as exc:
                QMessageBox.warning(self,'Standardtekster',str(exc))

    module.KsWorkshopDialog=KsWithProgress
