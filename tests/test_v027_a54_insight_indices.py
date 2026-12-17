"""Synthetic source-aware search, resource estimates and explicit index workflow."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app import insight_search_v027_a54 as search
from app import insight_preparation_v027_a52 as prep
from app import document_index_v027_a53 as docs
from app import index_preflight_v027_a54 as resource
from app import index_batch_v027_a54 as batch
from app.index_policy_v027_a54 import Limits, DEFAULT, KEY, from_settings
from app.run_profiles_v022_a8 import builtin_profiles, available_profiles, toggle_arkade
from app.run_profiles_v022_a9 import stage_profile_edit, technical_operations
from app.workflow_dependencies_v022_a7 import OPTIONAL_INDEX_IDS, validate_dependencies
from test_v027_a52_portable_insight import Fixture, inventory, dump, digest


class InsightIndexTests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory(); self.addCleanup(tmp.cleanup); self.f=Fixture(tmp.name)
        # The portable fixture deliberately leaves the reference table empty.
        # Populate the exact reference keys as the real object builder does.
        import sqlite3
        conn=sqlite3.connect(self.f.db)
        try:
            with conn:
                conn.executemany("INSERT INTO document_refs VALUES (?,?)",
                    [(n,docs.reference_key("DOKUMENTER/sub/test.pdf")) for n in (self.f.good,self.f.repeat,self.f.weak,self.f.multiple)])
        finally:
            conn.close()
        self.f.meta.update(index_sha256=digest(self.f.db),index_size=self.f.db.stat().st_size,index_mtime_ns=self.f.db.stat().st_mtime_ns)
        dump(self.f.manifest,self.f.meta)
        self.ctx=self.f.open(with_source=True)
        self.selection=prep.JobSelection(self.f.work,'JOB-001','uid-1')
        self.snap=SimpleNamespace(work=self.f.work,job_id='JOB-001',job_uid='uid-1',report=self.f.doc,report_path=self.f.report)
        self.journal=self.f.source/'loependeJournal.xml'; self.journal.write_text('<loependeJournal><tittel>Eksempelterm</tittel></loependeJournal>',encoding='utf-8')

    def fake(self,ctx,entry,cancel,heartbeat):
        return 'indexed','Eksempelterm',hashlib.sha256((ctx.source_root/entry.relative).read_bytes()).hexdigest(),'Syntetisk test'

    def patches(self):
        from contextlib import ExitStack
        stack=ExitStack(); stack.enter_context(patch.object(prep,'snapshot_for_job',return_value=(self.snap,self.f.report_relative,self.ctx.report,self.ctx.job)))
        stack.enter_context(patch.object(prep,'_source_stamp',return_value=(self.f.xml,self.ctx.source))); return stack

    def test_combined_search_preserves_units_and_unavailable(self):
        prep.prepare_metadata(self.ctx); plan=docs.make_plan(self.ctx); docs.run(plan,extract=self.fake)
        before=inventory(self.f.root); basis=search.load_basis(self.ctx,live=True,documents=True)
        groups=search.search_all(basis,search.SOURCES,'Eksempelterm')
        self.assertEqual(groups['loependejournal.xml']['total'],1)
        self.assertEqual(groups['loependejournal.xml']['unit'],'XML-felt')
        self.assertEqual(groups['offentligjournal.xml']['total'],None)
        self.assertEqual(groups[search.DOCUMENTS]['total'],3)
        self.assertEqual(groups[search.DOCUMENTS]['unit'],'filer')
        self.assertEqual(groups[search.OBJECTS]['total'],0)
        self.assertEqual(inventory(self.f.root),before)

    def test_context_from_exact_multiple_references(self):
        plan=docs.make_plan(self.ctx); docs.run(plan,extract=self.fake)
        basis=search.load_basis(self.ctx,live=True,documents=True)
        row=next(r for r in search.search_source(basis,search.DOCUMENTS,'Eksempelterm')['rows'] if r['relative'].endswith('/test.pdf'))
        self.assertGreaterEqual(len(row['contexts']),2)
        self.assertEqual(row['link_status'],'Flere referanser')
        self.assertNotIn('case',row)
        context=next(x for x in row['contexts'] if x['object_id']==self.f.good)
        self.assertEqual(context['case'],'2024/001'); self.assertIn('J-001',context['journal']); self.assertEqual(context['title'],'Hoveddokument')
        ids={r['id'] for r in docs.linked_objects(plan,row['id'])}; self.assertIn(self.f.good,ids)

    def test_missing_and_preserved_do_not_create_index(self):
        before=inventory(self.f.root); basis=search.load_basis(self.ctx,live=True,documents=True)
        self.assertEqual(basis.coverage[search.DOCUMENTS]['state'],'missing')
        self.assertIsNone(search.search_source(basis,search.DOCUMENTS,'Eksempelterm')['total'])
        self.assertIsNone(search.load_basis(self.ctx).plan); self.assertEqual(before,inventory(self.f.root))

    def test_current_xml_revision_and_explicit_historical_choice(self):
        first,_=prep.prepare_metadata(self.ctx)
        self.journal.write_text('<loependeJournal><tittel>Ny eksempelterm</tittel></loependeJournal>',encoding='utf-8'); second,_=prep.prepare_metadata(self.ctx)
        self.assertEqual(search.load_basis(self.ctx,live=True).metadata.manifest.relative,second.manifest.relative)
        ambiguous=search.load_basis(self.ctx); self.assertEqual(ambiguous.coverage['loependejournal.xml']['state'],'choose')
        old=search.load_basis(self.ctx,metadata_relative=first.manifest.relative)
        self.assertEqual(search.search_source(old,'loependejournal.xml','Eksempelterm',exact=True)['total'],1)

    def test_preflight_read_only_and_reuse(self):
        before=inventory(self.f.root)
        with self.patches(): p=resource.inspect(self.selection,metadata=True,documents=True)
        self.assertEqual(len(p.entries),4); self.assertEqual(p.document_status['state'],'not_started'); self.assertEqual(inventory(self.f.root),before)
        self.assertEqual(p.selection.report_sha256,self.ctx.report.digest); self.assertGreater(p.documents.extra_bytes[1],0)
        prep.prepare_metadata(self.ctx); docs.run(docs.make_plan(self.ctx),extract=self.fake)
        with self.patches(): p=resource.inspect(self.selection,metadata=True,documents=True)
        self.assertEqual(p.metadata.extra_bytes,(0,0)); self.assertEqual(p.documents.extra_bytes,(0,0))

    def test_changed_inventory_blocks_approved_batch(self):
        request=batch.Request(self.selection,False,True)
        with self.patches():
            p=resource.inspect(self.selection,metadata=False,documents=True)
            (self.f.documents/'new.txt').write_text('Syntetisk',encoding='utf-8')
            with self.assertRaisesRegex(ValueError,'Inventar endret'): batch.execute(request,p)
        self.assertFalse((self.f.work/docs.INDEX_DIR).exists())

    def test_batch_reuses_and_runs_separately(self):
        docs.run(docs.make_plan(self.ctx),extract=self.fake); before=inventory(self.f.root)
        with self.patches():
            requests=(batch.Request(self.selection,True,True),)
            approved=batch.estimate_batch(requests)
            result=batch.run_batch(approved)
        self.assertIn('finished',result[0][1]); after=inventory(self.f.root)
        self.assertEqual(before,{k:after[k] for k in before})
        self.assertTrue(any(k.startswith('Work/'+prep.INDEX_DIR) for k in after.keys()-before.keys()))

    def test_policy_default_reuses_a53_and_new_policy_is_separate(self):
        self.assertIsNone(from_settings({KEY:DEFAULT.as_dict()}))
        with self.assertRaises(ValueError): from_settings({KEY:{'timeout':0}})
        old=docs.make_plan(self.ctx); new=docs.make_plan(self.ctx,limits=Limits(text_chars=1000))
        self.assertNotEqual(old.key,new.key)
        (self.f.documents/'long.txt').write_text('eksempel '*1000,encoding='utf-8')
        new=docs.make_plan(self.ctx,limits=Limits(text_chars=1000)); result=docs.run(new)
        self.assertGreaterEqual(result['counts'].get('limited',0),1)
        self.assertNotEqual(docs.make_plan(self.ctx).key,new.key)

    def test_profiles_are_opt_in_and_preserve_saved_optional_ops(self):
        for profile in builtin_profiles():
            expected = set(OPTIONAL_INDEX_IDS) if profile.profile_id == 'dwm_complete_indexed' else set()
            self.assertEqual(set(profile.operation_ids) & set(OPTIONAL_INDEX_IDS), expected)
            for chosen in (OPTIONAL_INDEX_IDS,OPTIONAL_INDEX_IDS[:1],OPTIONAL_INDEX_IDS[1:]):
                edit=stage_profile_edit({},profile.profile_id,'Syntetisk profil',technical_operations(profile),optional_indices=chosen)
                saved=available_profiles(edit.changes)[-1]
                self.assertEqual(saved.operation_ids[-len(chosen):],chosen)
                self.assertFalse(validate_dependencies(saved.operation_ids))
                toggled=toggle_arkade(saved,noark=True,pronom=False)
                self.assertEqual(toggled.operation_ids[-len(chosen):],chosen)
        self.assertTrue(validate_dependencies(OPTIONAL_INDEX_IDS))

    def test_pinned_a260_and_runner_operations(self):
        from noark5_workflow.operations.insight_indices_v027_a54 import PrepareMetadataIndexOperation,PrepareDocumentIndexOperation
        from noark5_workflow.core.context import OperationContext
        relative='noark5_evidence/example/manifest.json'
        dump(self.f.work/relative,{'job_uid':'uid-1','depot_report':self.f.report_relative,'depot_report_sha256':self.ctx.report.digest,'automatic_approval':False})
        dump(self.f.work/'noark5_evidence/qa-basis-draft.json',{'job_uid':'uid-1','status':'UTKAST','automatic_approval':False,'depot_report_source':self.f.report_relative,'export_manifest':relative})
        ctx=OperationContext(self.f.source,work_operations=self.f.work,metadata={'job_id':'JOB-001','job_uid':'uid-1'})
        with self.patches():
            first=PrepareMetadataIndexOperation().run(ctx); self.assertTrue(first.ok,first.message)
            second=PrepareDocumentIndexOperation().run(ctx); self.assertTrue(second.ok,second.message)
            ctx.metadata['job_uid']='wrong'; failed=PrepareMetadataIndexOperation().run(ctx); self.assertFalse(failed.ok)


if __name__=='__main__': unittest.main()
