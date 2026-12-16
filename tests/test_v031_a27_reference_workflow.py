"""Real A29 build plus read-only projection, with equal file/object totals."""
import json
import unittest
from hashlib import sha256
from unittest.mock import patch
from app import document_index_v027_a29 as a29, validation_workspace_v030_a1 as v
from app import individual_analysis_v027_a46 as a46
from app.review_overview_v031_a13 import overview_rows
from app.document_workflow_v031_a7 import reference_summary
from gui_qt.index_projection_v027_a55 import document_plan_status,A265
from types import SimpleNamespace


class A27Tests(unittest.TestCase):
    def setUp(self):
        from test_v031_a10_document_register import RegisterTests
        self.fixture=RegisterTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.f=self.fixture.f

    def session(self):
        f=self.f
        inv={**self.fixture.inventory,'groups':[]}
        return v.Session(f.snapshot,f.report.relative_to(f.work).as_posix(),
                         sha256(f.report.read_bytes()).hexdigest(),'5.0',
                         [('part-A','Synthetic')],0,{},inventory=inv,
                         canonical_sha=inv['canonical_sha'],qa_error='KS mangler')

    def test_10000_equal_totals_absolute_paths_offline_and_levels(self):
        f=self.f
        n=10_000
        f.rows=[(f'DOKUMENT/{i}.pdf',b'pdf',[{'id':'fmt/14'}],'') for i in range(n)]
        f.write_run()
        f.xml.write_text('<arkiv><arkivdel><systemID>part-A</systemID>\n'+''.join(
            f'<dokumentbeskrivelse><systemID>b{i}</systemID><dokumentobjekt><systemID>d{i}</systemID>'
            f'<referanseDokumentfil>C:/synthetic/DOKUMENT/{i}.pdf</referanseDokumentfil>'
            '</dokumentobjekt></dokumentbeskrivelse>\n' for i in range(n))+'</arkivdel></arkiv>',encoding='utf-8')
        f.snapshot.report['delivery_validation']['source_sha256']=sha256(f.xml.read_bytes()).hexdigest()
        f.snapshot.report.update(summary={'document_description_count':n,'document_object_count':n},archive_parts=[])
        self.fixture.bind_inventory()
        meta=a29.build_document_index(f.snapshot,inventory=self.fixture.inventory)
        self.assertEqual(meta['files_total'],n)
        self.assertEqual(meta['reconciliation']['document_descriptions'],n)
        self.assertEqual(meta['reconciliation']['document_objects'],n)
        self.assertEqual(meta['reconciliation']['reference_counts'],{'absolute':n})
        f.source.rename(f.root/'offline')
        session=self.session()
        with patch.object(a29.a6,'_source_root',side_effect=AssertionError('Source accessed')),              patch.object(a29,'build_document_index',side_effect=AssertionError('Hidden build')):
            self.assertEqual(a29.register_status(f.snapshot,session.inventory)[:2],('ready',meta))
            result=reference_summary(session,'')
            self.assertEqual(result[2]['absolute'],n)
            self.assertEqual(result[2]['missing_file'],0)
            total,rows=a29.reference_page(result[1],'part-A','absolute',9900)
            self.assertEqual(total,n)
            self.assertEqual(len(rows),100)
            self.assertEqual(rows[-1]['object_id'],'d9999')
            self.assertGreater(rows[-1]['line'],1)
            # Exercise the actual A46 indexed measures and level projection;
            # unrelated A130 test parsing is covered by A46's own fixtures.
            def individual(snapshot,**kwargs):
                return dict(anchors={session.report_rel:session.report_sha},part_id='',
                    metrics=a46._document_rows(snapshot,'',kwargs['document_meta'],None)
                    if kwargs['include_documents'] else [])
            with patch.object(a46,'load_individual_analysis',side_effect=individual):
                projected=v.load_scope(session)
                for lev in (0,8,9):
                    visible=overview_rows(projected[lev],lev)
                    self.assertTrue(any(r.group=='Dokumentregister (A29)' and r.value=='Tilgjengelig' for r in visible))
                    refs={r.raw_preview['reference_category']:r for r in visible
                          if r.group=='Dokumentreferanser (A29)' and r.raw_preview}
                    self.assertEqual(refs['absolute'].value.replace(' ',''),str(n))
                    self.assertEqual(refs['missing_file'].value,'0')
                    self.assertTrue(any(r.group=='Siegfried – A210' for r in visible))
                    self.assertTrue(any(r.test_id=='N5.32' for r in visible))
        self.assertEqual(a29.reference_counts(result[1],'part-A'),{'absolute':n})

    def test_bad_xml_does_not_publish_selected_register(self):
        f=self.f
        f.xml.write_text('<arkiv/>',encoding='utf-8')
        with self.assertRaises(ValueError):
            a29.build_document_index(f.snapshot,inventory=self.fixture.inventory)
        self.assertFalse(list((f.work/'noark5_evidence').rglob('*.sqlite')))

    def test_wrong_revision_concrete_reason_and_tampered_raw(self):
        f=self.f
        meta=a29.build_document_index(f.snapshot,inventory=self.fixture.inventory)
        p=(f.work/meta['index_relative_path']).with_suffix('.json')
        p.write_text(json.dumps({**meta,'reference_model':'legacy'}),encoding='utf-8')
        state,_,reason=a29.register_status(f.snapshot,self.fixture.inventory)
        self.assertEqual(state,'missing_or_stale')
        self.assertIn('Eldre registermodell',reason)
        p.write_text(json.dumps({**meta,'canonical_sha256':'a'*64}),encoding='utf-8')
        self.assertIn('A210-revisjon',a29.register_status(f.snapshot,self.fixture.inventory)[2])
        p.write_text(json.dumps(meta),encoding='utf-8')
        with (f.run_dir/'file_inventory.jsonl').open('ab') as fp:fp.write(b'\n')
        self.assertEqual(a29.register_status(f.snapshot,self.fixture.inventory)[0],'blocked')
        self.assertIn('endret',a29.register_status(f.snapshot,self.fixture.inventory)[2])

    def test_plan_history_is_not_readiness(self):
        details=SimpleNamespace(operations=[])
        self.assertEqual(document_plan_status(details,'Ferdig'),'Ikke planlagt')
        op=SimpleNamespace(operation_id=A265,completed=False)
        details.operations=[op]
        self.assertEqual(document_plan_status(details,'Avbrutt'),'Avbrutt (historisk)')
        self.assertIn('Planlagt',document_plan_status(details,'Klar'))
        op.completed=True
        self.assertIn('historisk',document_plan_status(details,'Ferdig'))
