"""A35: exact XML context, explicit KS subset, two independent native roots."""
import hashlib
import tempfile
from pathlib import Path
import unittest
from types import SimpleNamespace
from importlib.util import find_spec

from app import detail_viewer_v027_a48 as viewer
from app import xml_insight_v032_a35 as xml
from app import finding_context_v032_a35 as ctx
from app import professional_review_v031_a6 as review
from app.validation_findings_v031_a4 import save_existing
from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index
from app.validation_workspace_v030_a1 import Session
from noark5_workflow.reporting import qa_review_v021_a13 as ledger
import test_v032_a1_collective_review as fixture

XML = f'''<arkiv xmlns="{xml.NS}" xmlns:f="urn:foreign"><systemID>a</systemID><arkivdel><systemID>part-a</systemID><tittel>Lik tittel</tittel><arkivdelstatus>Aktiv periode</arkivdelstatus>
<mappe><systemID>case-a</systemID><saksansvarlig>Syntetisk A</saksansvarlig><administrativEnhet>Kontor A</administrativEnhet><saksstatus>Under behandling</saksstatus>
<registrering><systemID>r1</systemID><journalstatus>Journalført</journalstatus><saksbehandler>Syntetisk B</saksbehandler><korrespondansepart><saksbehandler>Syntetisk C</saksbehandler></korrespondansepart><avskrivning><avskrivningsmaate>TE</avskrivningsmaate><avskrevetAv>Syntetisk D</avskrevetAv></avskrivning><journaldato>2024-01-01</journaldato></registrering>
<registrering><systemID>r2</systemID><journalstatus>Journalført</journalstatus><saksbehandler>Syntetisk B</saksbehandler><saksbehandler>Syntetisk E</saksbehandler></registrering>
<registrering><systemID>r3</systemID><journalstatus>Journalført</journalstatus><f:saksbehandler>Fremmed</f:saksbehandler></registrering>
</mappe></arkivdel><arkivdel><systemID>part-b</systemID><tittel>Lik tittel</tittel><arkivdelstatus>Avsluttet periode</arkivdelstatus>
<mappe><systemID>case-b</systemID><registrering><systemID>r4</systemID><journalstatus>Journalført</journalstatus><saksbehandler>Syntetisk B</saksbehandler></registrering></mappe></arkivdel></arkiv>'''.replace('\n','')


class SearchTests(unittest.TestCase):
    def make(self,text=XML):
        tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup)
        root=Path(tmp.name);p=root/'arkivstruktur.xml';raw=text.encode();p.write_bytes(raw)
        idx=viewer.prepare(viewer.work_ref(root,p.name,hashlib.sha256(raw).hexdigest()))
        self.addCleanup(idx.close)
        return idx

    def test_minified_combined_filters_exact_mid_and_context(self):
        i=self.make()
        r=xml.search_page(i,element='journalstatus',value='JOURNALFØRT',mid='M053',version='5.0',system_id='part-a')
        self.assertEqual(r['total'],3)
        self.assertEqual({row['line'] for row in r['rows']},{1})
        self.assertEqual(len({row['id'] for row in r['rows']}),3)
        node=r['rows'][0]['id'];p,page=xml.node_location(i,node)
        self.assertTrue(any(n['id']==node for n in viewer.tree_page(i,p,page)['rows']))
        self.assertIn('Syntetisk B',xml.readable_context(i,node))
        self.assertEqual(xml.search_page(i,element='arkivdelstatus',value='Aktiv periode',exact=True)['total'],1)
        self.assertEqual(xml.search_page(i,mid='M307',version='5.0')['total'],5)
        self.assertEqual(xml.search_page(i,element='saksbehandler')['total'],6)

    def test_paging_full_value_not_preview_and_duplicate_scope(self):
        long='x'*3000+'UNIK'
        i=self.make(XML.replace('</arkiv>',f'<lang>{long}</lang>'+'<test>treff</test>'*120+'</arkiv>'))
        self.assertEqual(xml.search_page(i,element='lang',value=long,exact=True)['total'],1)
        r=xml.search_page(i,element='test',page=1)
        self.assertEqual((r['total'],len(r['rows'])),(120,20))
        duplicate=self.make(XML.replace('<systemID>r4</systemID>','<systemID>r1</systemID>'))
        with self.assertRaisesRegex(ValueError,'flertydig'):xml.search_page(duplicate,system_id='r1')

    def test_wrong_attestation_and_changed_source(self):
        i=self.make()
        i.ref.path.write_text('<arkiv/>')
        with self.assertRaisesRegex(ValueError,'endret'):xml.search_page(i,element='arkivdel')


class ContextTests(unittest.TestCase):
    setUp=fixture.CollectiveReviewTests.setUp
    events=fixture.CollectiveReviewTests.events

    def make(self):
        path=self.root/'arkivstruktur.xml';raw=XML.encode();path.write_bytes(raw)
        sha=hashlib.sha256(raw).hexdigest()
        self.xml=viewer.prepare(viewer.work_ref(self.root,path.name,sha));self.addCleanup(self.xml.close)
        findings=[dict(source='DWM avleveringskontroll',test_id='DWM-AVLEVERING-M053',metadata_id='M053',value='Journalført',
            message='Synthetic status',severity='ERROR',file='arkivstruktur.xml',source_ref='report.json',
            source_xml_sha256=sha,object_id=f'r{i}',context=f'Syntetisk {i}',archive_part_id='part-a' if i<4 else 'part-b',lines=[1]) for i in range(1,5)]
        findings.append(dict(findings[0],object_id='unknown',context='Syntetisk ukjent',message='Synthetic status',lines=[1]))
        self.snapshot={'model_id':'ikamr.dwm.noark5.qa-decision.a12.v1','work_identity':{'job_uid':'synthetic'},
            'evidence_manifest':[{'kind':'dwm_depot','path':'report.json','sha256':self.digest}],
            'findings':findings,'findings_complete':True,'full_finding_count':len(findings)}
        self.index=build_paged_index(self.work,self.snapshot)
        self.session=Session(SimpleNamespace(work=self.work),'report.json',self.digest,'5.0',
            [('part-a','A'),('part-b','B')],0,{},qa_index=self.index)
        self.session.qa_snapshot=self.snapshot
        self.params=dict(part='',level=0,severity='all',group=review.page(self.session)['rows'][0]['key'])
        return ctx.population(self.session,**self.params)

    def test_roles_distinct_multiple_missing_and_no_foreign_namespace(self):
        pop=self.make();members=ctx.analyze(self.xml,pop['rows'])
        self.assertEqual(len(members),5)
        group=ctx.groups(members,'Saksbehandler – journalpost (M307)')
        self.assertEqual({g['state']:len(g['members']) for g in group},{'value':2,'multiple':1,'missing':1,'unbound':1})
        a=next(m for m in members if m['row']['object_id']=='r1')
        self.assertEqual(a['values']['Saksansvarlig (M306)'],('Syntetisk A',))
        self.assertEqual(a['values']['Saksbehandler – korrespondansepart (M307)'],('Syntetisk C',))
        self.assertEqual(a['values']['Avskrivningsmåte'],('TE',))
        self.assertEqual(a['values']['Journalår'],('2024',))
        self.assertEqual(len([g for g in ctx.groups(members,'Arkivdel') if g['state']=='value']),2)

    def test_exact_subset_writer_and_stale_plan(self):
        pop=self.make();members=ctx.analyze(self.xml,pop['rows'])
        g=next(g for g in ctx.groups(members,'Saksbehandler – journalpost (M307)') if g['state']=='value')
        self.assertEqual(len(g['keys']),2)
        plan=ctx.preview(self.session,self.xml,g['keys'],**self.params)
        old=save_existing(self.session,plan['rows'][0],**self.values)
        before=self.events()
        with self.assertRaisesRegex(ValueError,'vurdert'):ctx.save(self.session,self.xml,plan,**self.params,values=self.values)
        self.assertEqual(before,self.events())
        plan=ctx.preview(self.session,self.xml,g['keys'][1:],**self.params)
        self.assertEqual(ctx.save(self.session,self.xml,plan,**self.params,values=self.values)['saved'],1)
        events=self.events()
        self.assertEqual(len(events),2)
        self.assertEqual(events[old['finding_key']],old)
        self.assertTrue(events[plan['keys'][0]]['group_review']['id'])
        self.assertEqual(len(list((self.work/ledger.REVIEW_DIR).glob('*.json'))),2)

    def test_source_digest_and_unknown_are_not_guessed(self):
        pop=self.make()
        bad=dict(pop['rows'][0],source_xml_sha256='0'*64)
        self.assertIsNone(ctx.analyze(self.xml,[bad])[0]['node'])
        wrong=dict(pop['rows'][0],_validation_part_id='part-wrong')
        self.assertIsNone(ctx.analyze(self.xml,[wrong])[0]['node'])


@unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke tilgjengelig')
class NativeTests(unittest.TestCase):
    def test_independent_review_owner_and_window_modal_edit(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtCore import Qt,QTimer
        from PySide6.QtWidgets import QApplication,QDialog,QWidget,QLabel
        from gui_qt.parallel_review_v032_a35 import open_review,current
        from gui_qt.window_layout_v030_a17 import exec_guided
        app=QApplication.instance() or QApplication([])
        main=QWidget();main.resize(800,600);main.show()
        d=QDialog(main);d.identity=QLabel(d);d.target=SimpleNamespace(job_id='j',name='Syntetisk')
        open_review(main,d,('j',));app.processEvents()
        self.assertIs(current(main),d);self.assertIsNone(d.parentWidget());self.assertFalse(d.isModal())
        child=QDialog(d);seen=[]
        def check():
            seen.append((main.isEnabled(),child.windowModality(),child.parentWidget() is d))
            child.accept()
        QTimer.singleShot(10,check);exec_guided(child,'a35_test',owner=d)
        self.assertEqual(seen,[(True,Qt.WindowModality.WindowModal,True)])
        d.reject();app.processEvents();self.assertIsNone(current(main));main.close()


if __name__=='__main__':unittest.main()
