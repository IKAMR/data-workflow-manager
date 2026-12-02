"""A29: strict Noark document scope, reconciliation and neutral notes."""
from __future__ import annotations

from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import tempfile
import unittest

from app.document_scope_v027_a29 import (document_root, inventory_key, inventory_summary,
    reference_key, format_notes, professional_display)
from app.document_index_v027_a29 import map_attested_xml, match_inventory_ref, finish_reconciliation, _scope
from noark5_workflow.operations.siegfried_stream_v022_a4 import inventory_files, iter_document_files


class DocumentScopeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.source = self.base / 'Source'
        self.source.mkdir()

    def test_both_names_and_case_variants_exclude_siblings(self):
        (self.source/'arkivstruktur.xml').write_text('<arkiv/>')
        (self.source/'schema.xsd').write_text('schema')
        (self.source/'leverandor').mkdir()
        (self.source/'leverandor'/'readme.pdf').write_bytes(b'outside')
        for i, name in enumerate(('DOKUMENT', 'dokument', 'DoKuMeNtEr', 'DOKUMENTER')):
            folder = self.source/name
            folder.mkdir()
            (folder/'sub').mkdir()
            (folder/'sub'/'x.pdf').write_bytes(b'PDF')
            output = self.base/f'inventory-{i}.jsonl'
            info = inventory_files(self.source, output)
            self.assertEqual(info['source_scope'], name.upper())
            self.assertEqual(info['files_total'], 1)
            self.assertEqual(info['inventory_sha256'], sha256(output.read_bytes()).hexdigest())
            self.assertEqual(json.loads(output.read_text())['path'], name+'/sub/x.pdf')
            (folder/'sub'/'x.pdf').unlink()
            (folder/'sub').rmdir()
            folder.rmdir()

    def test_missing_never_falls_back(self):
        (self.source/'arkivstruktur.xml').write_text('<arkiv/>')
        output = self.base/'inventory.jsonl'
        with self.assertRaisesRegex(ValueError, 'DOKUMENT/DOKUMENTER'):
            inventory_files(self.source, output)
        self.assertFalse(output.exists())

    def test_ambiguous_or_non_directory_rejected(self):
        (self.source/'DOKUMENT').mkdir()
        (self.source/'DOKUMENTER').mkdir()
        with self.assertRaises(ValueError):
            document_root(self.source)
        (self.source/'DOKUMENTER').rmdir()
        (self.source/'DOKUMENT').rmdir()
        (self.source/'DOKUMENT').write_bytes(b'not a directory')
        with self.assertRaises(ValueError):
            document_root(self.source)

    def test_document_root_link_rejected(self):
        outside = self.base/'outside'
        outside.mkdir()
        try:
            (self.source/'DOKUMENT').symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest('Symlinks unavailable')
        with self.assertRaises(ValueError):
            document_root(self.source)

    def test_nested_link_not_scanned(self):
        outside = self.base/'outside'
        outside.mkdir()
        (outside/'x.pdf').write_bytes(b'outside')
        docs = self.source/'DOKUMENTER'
        docs.mkdir()
        (docs/'inside.pdf').write_bytes(b'inside')
        try:
            (docs/'link').symlink_to(outside, target_is_directory=True)
        except (OSError, NotImplementedError):
            self.skipTest('Symlinks unavailable')
        files, scope = iter_document_files(self.source)
        self.assertEqual(scope, 'DOKUMENTER')
        self.assertEqual([p.name for p in files], ['inside.pdf'])

    def test_old_broad_run_rejected_without_deleting(self):
        (self.source/'DOKUMENTER').mkdir()
        run = {'source': self.source, 'manifest': {'source_scope':'Hele uttrekksmappen'}}
        with self.assertRaises(ValueError):
            _scope(run)
        self.assertEqual(run['manifest']['source_scope'], 'Hele uttrekksmappen')
        run['manifest']['source_scope'] = 'DOKUMENTER'
        self.assertEqual(_scope(run), 'DOKUMENTER')

    def test_reference_matching_never_guesses_basename_or_alias(self):
        self.assertEqual(reference_key('./DOKUMENTER\\sub\\A.pdf', windows=True), 'dokumenter/sub/a.pdf')
        self.assertEqual(reference_key('DOKUMENTER/sub/A.pdf', windows=False), 'dokumenter/sub/A.pdf')
        for raw in ('a.pdf','../DOKUMENT/a.pdf','DOKUMENT/../a.pdf','/DOKUMENT/a.pdf', 'C:/DOKUMENT/a.pdf'):
            self.assertEqual(reference_key(raw), '')
        with self.assertRaises(ValueError):
            inventory_key('arkivstruktur.xml', 'DOKUMENTER')
        with self.assertRaises(ValueError):
            inventory_key('DOKUMENT/a.pdf', 'DOKUMENTER')


class ReconciliationTests(unittest.TestCase):
    def test_total_from_complete_statistics_only(self):
        report = {'summary': {'document_object_count':15,'document_description_count':12}}
        stat = {'source_scope':'DOKUMENTER','files_total':13,'format_groups':[{'count':10},{'count':3}]}
        result = inventory_summary(report, stat)
        self.assertEqual((result.files,result.objects,result.descriptions,result.difference),(13,15,12,-2))
        for change in ({'source_scope':'Hele uttrekksmappen'}, {'files_total':14}, {'files_total':True}):
            self.assertIsNone(inventory_summary(report,{**stat,**change}).files)
        self.assertIsNone(inventory_summary({},stat).difference)

    def test_xml_reconciliation_separates_duplicate_missing_and_unreferenced(self):
        with tempfile.TemporaryDirectory() as td:
            xml = Path(td)/'arkivstruktur.xml'
            refs = ['DOKUMENTER/a.pdf','DOKUMENTER/a.pdf','DOKUMENTER/missing.pdf','bare.pdf','DOKUMENTER/c.pdf']
            body = ''.join(f'<dokumentobjekt><systemID>d{i}</systemID><referanseDokumentfil>{p}</referanseDokumentfil></dokumentobjekt>' for i,p in enumerate(refs))
            xml.write_text('<arkiv><arkivdel><systemID>p1</systemID><dokumentbeskrivelse><systemID>b1</systemID>'+body+'</dokumentbeskrivelse></arkivdel></arkiv>',encoding='utf-8')
            digest = sha256(xml.read_bytes()).hexdigest()
            with closing(sqlite3.connect(':memory:')) as db:
                mapping = map_attested_xml(db,xml,digest)
                self.assertEqual(mapping['document_objects'],5)
                self.assertEqual(mapping['document_descriptions'],1)
                self.assertEqual(mapping['unique_references'],3)
                self.assertEqual(mapping['repeated_object_references'],1)
                self.assertEqual(mapping['objects_without_usable_reference'],1)
                self.assertEqual(match_inventory_ref(db,reference_key('DOKUMENTER/a.pdf')),('', '', '',0))
                self.assertEqual(match_inventory_ref(db,reference_key('DOKUMENTER/c.pdf'))[:3],('p1','d4','b1'))
                self.assertEqual(match_inventory_ref(db,reference_key('DOKUMENTER/orphan.pdf')),('', '', '',0))
                result = finish_reconciliation(db,mapping,3)
                self.assertEqual(result['matched_references'],2)
                self.assertEqual(result['missing_references'],1)
                self.assertEqual(result['files_without_usable_reference'],1)
                self.assertEqual(result['files_minus_objects'],-2)
            self.assertEqual(sha256(xml.read_bytes()).hexdigest(),digest)

    def test_unattested_xml_does_not_invent_missing_counts(self):
        with closing(sqlite3.connect(':memory:')) as db:
            result=finish_reconciliation(db,{'state':'not_attested','reason':'no hash'},13)
        self.assertEqual(result,{'state':'not_attested','files_total':13,'reason':'no hash'})

    def test_hash_mismatch_never_yields_verified_mapping(self):
        with tempfile.TemporaryDirectory() as td, closing(sqlite3.connect(':memory:')) as db:
            xml=Path(td)/'arkivstruktur.xml'
            xml.write_text('<arkiv/>')
            with self.assertRaises(ValueError):
                map_attested_xml(db,xml,'0'*64)


class NeutralNoteTests(unittest.TestCase):
    def test_note_does_not_set_or_erase_decision(self):
        def record(puid,kind,run='raw',note='note'):
            return {'target':{'view_id':'analysis','target_type':kind,'target_id':'analysis-a6:'+json.dumps([run,puid])},'annotation_type':note}
        rows=[record('fmt/1','format_note'),record('fmt/2','format_assessment_accepted'),
              record('fmt/2','format_note'),record('fmt/3','format_assessment_clarify'),
              record('fmt/3','format_note'),record('fmt/1','format_assessment_deviation','old')]
        cache=format_notes(rows,'raw')
        self.assertEqual(professional_display(cache['fmt/1']['decision'],cache['fmt/1']),'Merknad')
        self.assertEqual(professional_display(cache['fmt/2']['decision'],cache['fmt/2']),'Faglig akseptert | Merknad')
        self.assertEqual(professional_display(cache['fmt/3']['decision'],cache['fmt/3']),'Til avklaring | Merknad')
        self.assertEqual(professional_display('',None),'Ikke vurdert')

    def test_hooks_present(self):
        root=Path(__file__).resolve().parents[1]
        self.assertIn('install_analysis_workspace_v29(window)',(root/'gui_qt/__main__.py').read_text(encoding='utf-8'))
        self.assertIn('improve_ks_dialog(KsWorkshopDialog(work, self)).exec()', (root/'gui_qt/main_v023_a4.py').read_text(encoding='utf-8'))


if __name__ == '__main__':
    unittest.main()
