"""Read-only A270/A280 status, binding changes and existing-index lookup."""
from dataclasses import replace
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
import unittest

from app import index_status_v027_a55 as status
from app import insight_preparation_v027_a52 as prep
from app import portable_insight_v027_a52 as access
from app import document_index_v027_a53 as docs
from app.index_session_v030_a31 import changes
from app.index_execution_v027_a55 import A270,A280
from app.index_policy_v027_a54 import DEFAULT
from app.resource_survey_v027_a59 import Scope,START_REVIEW
from app.run_planning_v027_a58 import Target
from test_v027_a52_portable_insight import Fixture,inventory,dump


class BindingTests(unittest.TestCase):
    def setUp(self):
        self.target=Target('JOB-001','uid','Test','/source','/work','Klar',0,0,(A270,))
        self.scope=Scope(None,(self.target,),1,DEFAULT,START_REVIEW)

    def test_volatile_updates_never_reject_same_binding(self):
        updated=replace(self.scope,path='saved.json',generation=100,
            targets=(replace(self.target,name='New label',status='Kjører',progress=2),))
        self.assertEqual(changes(self.scope,updated,writing=True),())

    def test_real_changes_are_not_suppressed(self):
        for key,value,label in [('uid','other','jobbidentitet / jobbutvalg'),('source','/other','Source'),
                                ('work','/other','Work'),('operations',(A280,),'kjøreplan'),
                                ('cursor',1,'kontrollpunkt')]:
            updated=replace(self.scope,targets=(replace(self.target,**{key:value}),))
            self.assertIn(label,changes(self.scope,updated,writing=True))
        self.assertEqual(changes(self.scope,replace(self.scope,targets=(replace(self.target,cursor=1),))),())
        self.assertIn('policy',changes(self.scope,replace(self.scope,limits=replace(DEFAULT,timeout=60))))
        self.assertIn('jobbidentitet / jobbutvalg',changes(self.scope,replace(self.scope,targets=())))


class ExistingStatusTests(unittest.TestCase):
    def setUp(self):
        tmp=TemporaryDirectory();self.addCleanup(tmp.cleanup)
        self.f=Fixture(tmp.name)
        self.ctx=self.f.open(with_source=True)
        self.selection=prep.JobSelection(self.f.work,'JOB-001','uid-1')
        (self.f.source/'loependeJournal.xml').write_text('<loependeJournal><tittel>Testverdi</tittel></loependeJournal>',encoding='utf-8')
        self.index,_=prep.prepare_metadata(self.ctx)
        self.workflow={'JOB-001':{A270:'Fullført (kjøremarkør)',A280:'Ikke valgt'}}

    def inspect(self,ctx=None):
        with patch.object(prep,'prepare_job',return_value=prep.Preparation(ctx or self.ctx,'Lesbar')) as reader, \
             patch.object(prep,'prepare_metadata',side_effect=AssertionError('Må ikke bygge')), \
             patch.object(docs,'make_plan',side_effect=AssertionError('Ingen A280 artefakt; ikke inventar')), \
             patch.object(status,'history',return_value='Tidligere feil · historikk'):
            before=inventory(self.f.root)
            jid,observations,history=status.inspect_all((self.selection,),workflow=self.workflow)[0]
            reader.assert_called_once()
            self.assertFalse(reader.call_args.kwargs['build'])
            self.assertEqual(jid,'JOB-001')
            self.assertIn('Tidligere feil',history)
            self.assertEqual(before,inventory(self.f.root))
            return observations

    def test_existing_metadata_available_without_document_index(self):
        obs=self.inspect()
        self.assertEqual(obs[A270].label,'Tilgjengelig – verifisert')
        for key in prep.ROOTS:
            self.assertIn(key,obs[A270].detail)
        self.assertIn('arkivuttrekk.xml inngår ikke',obs[A270].detail)
        self.assertIn('Ikke valgt',obs[A280].label)
        opened=prep.open_metadata(self.ctx,obs[A270].revision)
        page=prep.search_metadata(opened,text='Testverdi',exact=True)
        self.assertEqual(page['total'],1)

    def test_registered_work_reader_end_to_end(self):
        before=inventory(self.f.root)
        result=status.inspect_all((self.selection,),workflow=self.workflow)
        obs=result[0][1]
        self.assertEqual(obs[A270].label,'Tilgjengelig – verifisert')
        self.assertIn('Ikke valgt',obs[A280].label)
        self.assertEqual(before,inventory(self.f.root))

    def test_journal_changed_marks_index_stale(self):
        (self.f.source/'loependeJournal.xml').write_text('<loependeJournal>Ny verdi</loependeJournal>',encoding='utf-8')
        self.assertEqual(self.inspect()[A270].label,'Utdatert')

    def test_corrupt_index_is_not_available(self):
        with self.index.database.checked(self.ctx.work).open('ab') as f: f.write(b'bad')
        self.assertIn('Skadet',self.inspect()[A270].label)

    def test_missing_artifacts_not_available(self):
        self.index.manifest.checked(self.ctx.work).unlink()
        self.index.database.checked(self.ctx.work).unlink()
        self.assertEqual(self.inspect()[A270].label,'Mangler')

    def test_detached_current_source_does_not_claim_verified_current(self):
        obs=self.inspect(access.detach_source(self.ctx))[A270]
        self.assertTrue(obs.historical)
        self.assertIn('historisk grunnlag',obs.label)

    def test_corrupt_manifest_distinguished_from_missing(self):
        self.index.manifest.checked(self.ctx.work).write_text('{not json',encoding='utf-8')
        self.assertIn('Skadet',self.inspect()[A270].label)

    def test_diagnostic_export_is_allowlisted_and_does_not_overwrite(self):
        from app.index_session_v030_a31 import diagnostic_receipts,export_diagnostic
        from app.index_diagnostics_v030_a30 import export_payload
        folder=self.f.work/'noark5_evidence'/'insight_index_runs'
        data={'format':'dwm.insight-index-run.v1','job_uid':self.selection.job_uid,
              'operation_id':A270,'recorded_at':'2026-01-01',
              'technical_diagnostics':export_payload({'rows':42,'operation_id':A270,'state':'finished','text':'PRIVATE'})}
        dump(folder/'receipt.json',data)
        dump(folder/'foreign.json',{**data,'job_uid':'other'})
        receipts=diagnostic_receipts(self.selection)
        self.assertEqual(len(receipts),1)
        payload=receipts[0][2]
        self.assertIn('42',payload)
        self.assertNotIn('PRIVATE',payload)
        self.assertNotIn(self.selection.job_uid,payload)
        t=Target('JOB-001','uid','name',str(self.f.source),str(self.f.work),'Ferdig',1,100,(A270,))
        for path in (self.f.source/'no.json',self.f.work/'no.json'):
            with self.assertRaises(ValueError):export_diagnostic(path,payload,(t,))
        path=self.f.root/'diagnostics.json'
        export_diagnostic(path,payload,(t,))
        self.assertEqual(path.read_text(encoding='utf-8'),payload)
        with self.assertRaises(FileExistsError):export_diagnostic(path,payload,(t,))

    def test_cancel_does_not_return_verified_current(self):
        with self.assertRaisesRegex(ValueError,'avbrutt'):
            status.inspect_all((self.selection,),cancelled=lambda:True)


if __name__=='__main__':unittest.main()
