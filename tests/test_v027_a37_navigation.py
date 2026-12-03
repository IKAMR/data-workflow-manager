"""Regression for the expanded, source-bound object view and file drilldown."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app import noark_object_browser_v027_a5 as objects
from app import noark_navigation_v027_a37 as navigation


XML = '''<arkiv xmlns="http://www.arkivverket.no/standarder/noark5/arkivstruktur">
<systemID>arkiv-1</systemID><tittel>Arkiv</tittel>
<arkivdel><systemID>del-1</systemID><tittel>Del 1</tittel>
<klassifikasjonssystem><systemID>system-1</systemID><tittel>System</tittel>
<klasse><systemID>klasse-1</systemID><klasseID>101</klasseID><tittel>Klasse</tittel>
<mappe><systemID>mappe-1</systemID><tittel>Sak om søknad</tittel>
<registrering><systemID>reg-1</systemID><journalstatus>Avsluttet</journalstatus>
<dokumentbeskrivelse><systemID>besk-1</systemID><tittel>Vedlegg</tittel>
<dokumentobjekt><systemID>obj-1</systemID><referanseDokumentfil>DOKUMENTER/test.pdf</referanseDokumentfil></dokumentobjekt>
<dokumentobjekt><systemID>obj-2</systemID><referanseDokumentfil>./dokumenter/test.pdf</referanseDokumentfil></dokumentobjekt>
<dokumentobjekt><systemID>obj-3</systemID><referanseDokumentfil>DOKUMENTER/../outside.pdf</referanseDokumentfil></dokumentobjekt>
<dokumentobjekt><systemID>obj-4</systemID><referanseDokumentfil>DOKUMENTER/a.pdf</referanseDokumentfil><referanseDokumentfil>DOKUMENTER/b.pdf</referanseDokumentfil></dokumentobjekt>
<dokumentobjekt><systemID>obj-5</systemID><referanseDokumentfil>DOKUMENTER/test.pdf<bad/></referanseDokumentfil></dokumentobjekt>
</dokumentbeskrivelse></registrering></mappe></klasse></klassifikasjonssystem></arkivdel>
<arkivdel><systemID>del-2</systemID><registrering><systemID>reg-2</systemID>
<journalstatus>Avsluttet</journalstatus></registrering></arkivdel></arkiv>'''


class A37NavigationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.source = root / 'Source'
        self.work = root / 'Work'
        self.source.mkdir()
        self.work.mkdir()
        self.xml = self.source / 'arkivstruktur.xml'
        self.xml.write_text(XML, encoding='utf-8')
        folder = self.source / 'DOKUMENTER'
        folder.mkdir()
        self.file = folder / 'test.pdf'
        self.file.write_bytes(b'%PDF test')
        self.report_path = self.work / 'report.json'
        report = {'delivery_validation': {'complete': True, 'source_sha256': hashlib.sha256(self.xml.read_bytes()).hexdigest()}}
        self.report_path.write_text(json.dumps(report), encoding='utf-8')
        (self.work/'job.json').write_text(json.dumps({'file_type': 'dwm-work-job', 'job_uid': 'uid-1'}), encoding='utf-8')
        self.snapshot = SimpleNamespace(job_uid='uid-1', work=self.work, report_path=self.report_path, report=report)
        resolver = patch.object(objects, '_source', return_value=self.xml)
        resolver.start()
        self.addCleanup(resolver.stop)
        self.meta = objects.build_object_index(self.snapshot, expanded=True)

    def page(self, **kwargs):
        return objects.object_page(self.snapshot, self.meta, **kwargs)

    def by_id(self, native):
        result = self.page(parent_id=None, search=native)['rows']
        return next(row for row in result if row['native_id'] == native)

    def test_all_eight_xml_levels(self):
        self.assertEqual(set(self.meta['counts_by_kind']), set(objects.EXPANDED_PARENTS))
        obj = objects.object_details(self.snapshot, self.meta, self.by_id('obj-1')['id'])
        self.assertEqual([r['kind'] for r in obj['ancestors']], ['arkiv','arkivdel','klassifikasjonssystem','klasse','mappe','registrering','dokumentbeskrivelse'])
        self.assertEqual(self.meta['row_count'], 14)

    def test_search_global_and_archive_scope(self):
        self.assertEqual(self.page(parent_id=None, search='AVSLUTTET', kind='registrering')['total'], 2)
        self.assertEqual(self.page(parent_id=None, archive_part='del-1', search='avsluttet')['total'], 1)
        self.assertEqual(self.page(parent_id=None, search='søknad')['total'], 1)
        self.assertEqual(self.page(parent_id=None, search='journalstatus')['total'], 2)
        self.assertEqual(self.page(parent_id=0, search='avsluttet')['total'], 0)

    def test_paging(self):
        a = self.page(parent_id=None, kind='dokumentobjekt', page_size=2)
        b = self.page(parent_id=None, kind='dokumentobjekt', page_size=2, page=1)
        self.assertEqual(a['total'], 5)
        self.assertEqual(a['pages'], 3)
        self.assertNotEqual(a['rows'][0]['id'], b['rows'][0]['id'])

    def test_legacy_cache_and_comment_identity(self):
        legacy = objects.build_object_index(self.snapshot)
        self.assertNotEqual(legacy['index_relative_path'], self.meta['index_relative_path'])
        self.assertEqual(objects.find_cached_index(self.snapshot), legacy)
        self.assertEqual(objects.find_cached_index(self.snapshot, expanded=True), self.meta)
        legacy_part = objects.object_page(self.snapshot, legacy, parent_id=1, kind='arkivdel')['rows'][1]
        self.assertEqual(objects._object_target(legacy, legacy_part), objects._object_target(self.meta, self.by_id('del-2')))
        self.assertTrue(objects._object_target(self.meta, self.by_id('obj-1')).startswith('analysis-a37:'))

    def test_repeated_references_include_first_and_later_occurrences_only(self):
        rows = self.page(parent_id=None, kind='dokumentobjekt', repeated_reference=True)['rows']
        self.assertEqual([r['native_id'] for r in rows], ['obj-1', 'obj-2'])

    def test_safe_file_reference(self):
        with patch.object(navigation, '_source', return_value=self.xml):
            for native in ('obj-1', 'obj-2'):
                info = navigation.document_file(self.snapshot, self.meta, self.by_id(native)['id'])
                self.assertEqual(info['path'], self.file.resolve())
                self.assertEqual(info['size'], len(b'%PDF test'))
            for native in ('obj-3', 'obj-4', 'obj-5'):
                self.assertIsNone(navigation.document_file(self.snapshot, self.meta, self.by_id(native)['id'])['path'])

    def test_changed_source_refuses_live_file(self):
        obj = self.by_id('obj-1')
        self.xml.write_text(XML + '\n', encoding='utf-8')
        with patch.object(navigation, '_source', return_value=self.xml):
            self.assertIsNone(navigation.document_file(self.snapshot, self.meta, obj['id'])['path'])

    def test_wrong_report_or_archive_part_rejected(self):
        with self.assertRaises(objects.ObjectIndexError):
            self.page(parent_id=None, archive_part='not-found')
        self.report_path.write_text('{}', encoding='utf-8')
        with self.assertRaises(objects.ObjectIndexError):
            self.page(parent_id=None)

    def test_expansion_width_is_bounded(self):
        self.assertEqual(navigation.preferred_left_width(1000), 350)
        self.assertEqual(navigation.preferred_left_width(1600), 512)
        self.assertEqual(navigation.preferred_left_width(4000), 650)


if __name__ == '__main__':
    unittest.main()
