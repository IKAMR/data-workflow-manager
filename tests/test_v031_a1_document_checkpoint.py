"""Regression for explicit versus implicit default A280 bindings."""
from dataclasses import replace
from contextlib import closing
from hashlib import sha256
import json
import sqlite3
from tempfile import TemporaryDirectory
import unittest

from app import document_index_v027_a53 as docs
from app import index_status_v027_a55 as status
from app import index_preflight_v027_a54 as preflight
from app import insight_preparation_v027_a52 as prep
from app.index_execution_v027_a55 import A280
from app.index_policy_v027_a54 import DEFAULT, from_settings
from test_v027_a52_portable_insight import Fixture, inventory, dump


class CheckpointBindingTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.f = Fixture(temp.name)
        self.ctx = self.f.open(with_source=True)
        self.selection = prep.JobSelection(self.f.work, self.ctx.job_id, self.ctx.job_uid)
        self.calls = []

    def extract(self, ctx, entry, cancelled, heartbeat):
        self.calls.append(entry.relative)
        return 'indexed', 'synthetic searchable text', sha256((ctx.source_root/entry.relative).read_bytes()).hexdigest(), ''

    def pause(self, plan):
        stop = [False]
        def progress(s):
            if (s.get('indexed') or 0) >= 1:
                stop[0] = True
        result = docs.run(plan, extract=self.extract, cancelled=lambda: stop[0], progress=progress)
        self.assertEqual(result['state'], 'paused')
        return result

    def receipt(self, plan):
        dump(self.f.work/'noark5_evidence/insight_index_runs/synthetic.json', {
            'format': 'dwm.insight-index-run.v1', 'operation_id': A280,
            'job_uid': self.ctx.job_uid, 'report_sha256': self.ctx.report.digest,
            'report_relative': self.ctx.report.relative, 'index_revision': plan.relative})

    def test_status_preflight_resume_same_default_and_read_only(self):
        plan = docs.make_plan(self.ctx)
        paused = self.pause(plan)
        self.receipt(plan)
        before = inventory(self.f.root)
        reopened = self.f.open(with_source=True)
        for limits in (None, DEFAULT, from_settings({'noark5_document_index_limits': DEFAULT.as_dict()})):
            fresh = docs.make_plan(reopened, limits=limits)
            self.assertEqual(fresh.binding, plan.binding)
            self.assertEqual(fresh.relative, plan.relative)
        obs = status.inspect_all((self.selection,), limits=DEFAULT)[0][1][A280]
        self.assertEqual(obs.revision, plan.relative)
        self.assertEqual(obs.label, 'Delvis / stoppet')
        self.assertIn('Med tekst: 1', obs.detail)
        self.assertIn('Gjenstående: '+str(paused['pending']), obs.detail)
        approved = preflight.inspect(self.selection, metadata=False, documents=True, limits=DEFAULT)
        self.assertEqual(approved.document_status['relative'], plan.relative)
        self.assertEqual(approved.document_status['indexed'], 1)
        self.assertFalse(approved.blocked)
        self.assertEqual(before, inventory(self.f.root))
        result = docs.run(docs.make_plan(reopened, limits=DEFAULT), extract=self.extract, protect_checkpoint=True)
        self.assertEqual(result['state'], 'finished')
        self.assertEqual(len(self.calls), len(set(self.calls)))
        self.assertEqual(docs.search(plan, 'synthetic')['total'], len(self.calls))

    def test_legacy_explicit_default_exact_binding_reused(self):
        canonical = docs.make_plan(self.ctx)
        payload = json.loads(canonical.binding)
        payload['policy'].update(DEFAULT.as_dict())
        payload['policy']['configured_policy'] = 'a54-v1'
        binding = docs._json(payload)
        legacy = replace(canonical, binding=binding,
                         key=sha256(binding.encode()).hexdigest(), limits=DEFAULT)
        # Simulate the historical explicit-default SQLite without renaming it.
        path = docs._path(legacy, create=True)
        docs._create(legacy, path, None)
        self.pause(legacy)
        self.receipt(legacy)
        before = inventory(self.f.root)
        plan = docs.make_plan(self.ctx)
        self.assertEqual(plan.relative, legacy.relative)
        self.assertEqual(docs.status(plan, deep=True)['indexed'], 1)
        self.assertEqual(before, inventory(self.f.root))
        self.assertEqual(docs.run(plan, extract=self.extract)['state'], 'finished')
        self.assertEqual(len(self.calls), len(set(self.calls)))

    def test_changed_policy_blocks_afterwork_and_reports_field(self):
        plan = docs.make_plan(self.ctx)
        self.pause(plan)
        self.receipt(plan)
        before = inventory(self.f.root)
        policy = replace(DEFAULT, timeout=60)
        changed = docs.make_plan(self.ctx, limits=policy)
        self.assertNotEqual(changed.key, plan.key)
        obs = status.inspect_all((self.selection,), limits=policy)[0][1][A280]
        self.assertIn('Utdatert', obs.label)
        self.assertIn(plan.relative, obs.detail)
        self.assertIn(changed.relative, obs.detail)
        self.assertIn('policy.timeout', obs.detail)
        approved = preflight.inspect(self.selection, metadata=False, documents=True, limits=policy)
        self.assertTrue(approved.blocked)
        self.assertEqual(before, inventory(self.f.root))
        with self.assertRaisesRegex(docs.IndexError, 'policy.timeout'):
            docs.run(changed, extract=self.extract, protect_checkpoint=True)
        self.assertEqual(before, inventory(self.f.root))

    def test_corrupt_binding_is_not_accepted_as_compatible(self):
        plan = docs.make_plan(self.ctx)
        self.pause(plan)
        with closing(sqlite3.connect(self.f.work/plan.relative)) as conn, conn:
            conn.execute("UPDATE meta SET value='foreign' WHERE key='binding'")
        obs = status.inspect_all((self.selection,))[0][1][A280]
        self.assertIn('ikke verifisert', obs.label)
        with self.assertRaises(docs.IndexError):
            preflight.inspect(self.selection, metadata=False, documents=True)

    def test_changed_inventory_blocks_afterwork(self):
        plan = docs.make_plan(self.ctx)
        self.pause(plan)
        self.receipt(plan)
        (self.f.documents/'new.txt').write_text('synthetic', encoding='utf-8')
        before = inventory(self.f.root)
        changed = docs.make_plan(self.ctx)
        self.assertNotEqual(changed.key, plan.key)
        self.assertIn('inventory_sha256', docs.checkpoint_conflict(changed))
        self.assertTrue(preflight.inspect(self.selection, metadata=False, documents=True).blocked)
        self.assertEqual(before, inventory(self.f.root))

    def test_receipt_with_missing_database_blocks_start(self):
        plan = docs.make_plan(self.ctx)
        self.receipt(plan)
        # No document SQLite directory exists yet, but a prior receipt does.
        before = inventory(self.f.root)
        self.assertIn('SQLite mangler', docs.checkpoint_conflict(plan))
        self.assertTrue(preflight.inspect(self.selection, metadata=False, documents=True).blocked)
        self.assertEqual(before, inventory(self.f.root))
