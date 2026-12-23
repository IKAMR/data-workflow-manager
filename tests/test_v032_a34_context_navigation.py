"""Read-only context routing, exact scope/owner and stable indexing layout."""
from contextlib import closing
import json
from pathlib import Path
import sqlite3
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from importlib.util import find_spec

from app.context_navigation_v032_a34 import (
    measurement_route, standard_groups, standard_values_text, candidate_paths)
from app.validation_workspace_v030_a1 import COUNT_FIELDS, Row
from app.finding_navigation_v032_a32 import standard_checks
from app.metadata_reference_v027_a49 import schema_reference
from app.individual_analysis_v027_a46 import CATALOG
from app import noark_object_browser_v027_a5 as objects
from app import noark5_format_overview_v027_a7 as formats
import test_v027_a47_metadata_distribution as fixture


class RouteTests(unittest.TestCase):
    def test_nine_levels(self):
        for _, label, level in COUNT_FIELDS + (('files_total','Fysiske dokumentfiler',9),):
            route=measurement_route(Row('Hovedtall',label,'2','Rapportert antall',target=level))
            self.assertEqual((route.kind,route.level),('files' if level==9 else 'objects',level))
        self.assertIsNone(measurement_route(Row('Måleverdier','Avvik','2','Rapportert',target=5)))
        self.assertIsNone(measurement_route(Row('Hovedtall','Arkiv','2','Rapportert',target=None)))

    def test_part_exact_identity(self):
        row=Row('Arkivdeler','Test','p1','Rapportert identitet',target=2)
        self.assertEqual(measurement_route(row,[('p1','Lik')]).native_id,'p1')
        with self.assertRaisesRegex(ValueError,'entydig'):measurement_route(row,[('p2','Lik')])

    @staticmethod
    def checks():
        catalogue=json.loads(CATALOG.read_text(encoding='utf-8-sig'))
        specifications={'M300','M082','M053','M500','M502'}
        tests=[]
        seen=set()
        for test in catalogue['tests']:
            checks={}
            if test['test_id'] not in ('kdrs.c02','kdrs.c15','kdrs.f08'):continue
            for spec in test.get('standard_value_checks',[]):
                mid=spec['value_set_id'].split('_',1)[0]
                if mid not in specifications or mid in seen:continue
                seen.add(mid)
                checks[spec['metric_id']]={'metric_id':spec['metric_id'],
                    'value_set_id':spec['value_set_id'],
                    'versions':{v:{'status':'additional_observed_values',
                        'additional_observed_values':{'Syntetisk verdi':2},
                        'standard_values':['Syntetisk standard']}
                        for v in spec['versions'] if mid not in ('M500','M502') or v=='5.0'}}
            if checks:tests.append({'test_id':test['test_id'],'checks':checks})
        return list(standard_checks({'standard_values':{'tests':tests}})),catalogue

    def test_group_by_mid_keep_all_comparisons_and_declared_first(self):
        checks,_=self.checks()
        groups=standard_groups(checks,'5.0')
        self.assertEqual(len(checks),11)
        self.assertEqual(len(groups),5)
        for group in groups:
            self.assertEqual(group['checks'][0]['version'],'5.0')
            self.assertTrue(all(c['payload']['additional_observed_values']['Syntetisk verdi']==2
                                for c in group['checks']))
            self.assertEqual(standard_values_text(group['checks'][0]),'Lagret: Syntetisk standard')
        missing=dict(checks[0],payload={})
        self.assertIn('Ikke oppgitt',standard_values_text(missing))
        registry=json.loads((CATALOG.parent.parent/'standards/noark5_standard_values.json').read_text(encoding='utf-8-sig'))
        self.assertIn('Gjeldende register (ikke lagret):',standard_values_text(missing,registry))

    def test_catalogue_exact_paths_in_declared_schema(self):
        checks,catalogue=self.checks()
        schema=schema_reference('5.0')
        choices={mid:next(c for c in checks if c['metadata_id']==mid and c['version']=='5.0')
                 for mid in ('M300','M082','M053','M500','M502')}
        for mid,expected in [('M300',{7}),('M082',{6}),('M053',{6}),
                             ('M500',{2,4,5,6,7}),('M502',{2,4,5,6,7})]:
            paths=candidate_paths(choices[mid],'5.0',schema,catalogue)
            self.assertEqual({n for n,_,_ in paths},expected,mid)
        self.assertFalse(candidate_paths(dict(choices['M300'],test_id='unknown'),'5.0',schema,catalogue))
        self.assertFalse(candidate_paths(choices['M300'],'4.0',schema,catalogue))


class OwnerTests(unittest.TestCase):
    setUp=fixture.MetadataTests.setUp
    write=fixture.MetadataTests.write
    update_xml=fixture.MetadataTests.update_xml

    def test_same_native_id_requires_exact_line_and_kind(self):
        from test_v027_a47_metadata_distribution import XML
        self.update_xml(XML.replace('<systemID>r2</systemID>','<systemID>r1</systemID>'))
        self.snapshot.report=self.doc
        with patch.object(objects,'_source',return_value=self.xml):
            meta=objects.build_object_index(self.snapshot,expanded=True)
            match=objects.object_page(self.snapshot,meta,parent_id=None,kind='registrering',native_id='r1',archive_part='p1')
            self.assertEqual(match['total'],2)
            line=match['rows'][1]['line']
            page=objects.object_page(self.snapshot,meta,parent_id=None,kind='registrering',native_id='r1',source_line=line,archive_part='p1')
            self.assertEqual(page['total'],1)
            self.assertEqual(page['rows'][0]['id'],match['rows'][1]['id'])
            self.assertEqual(objects.object_page(self.snapshot,meta,parent_id=None,kind='registrering',native_id='r1',source_line=line,archive_part='p2')['total'],0)
            with self.assertRaises(ValueError):
                objects.object_page(self.snapshot,meta,parent_id=None,source_line=-1)


class FilePageTests(unittest.TestCase):
    def test_all_file_paging_preserves_scope_and_explicit_puid(self):
        with tempfile.TemporaryDirectory() as directory:
            db=Path(directory)/'files.sqlite'
            with closing(sqlite3.connect(db)) as conn, conn:
                conn.execute('CREATE TABLE files(id INTEGER,rel TEXT,puid TEXT,fmt TEXT,version TEXT,ident_state TEXT,size INTEGER,mtime_ns INTEGER,part_id TEXT,doc_id TEXT,description_id TEXT,xml_line INTEGER,search TEXT)')
                conn.executemany('INSERT INTO files VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)',
                    [(i,f'DOKUMENTER/{i}.pdf',p,'PDF','','identified',1,1,part,'obj','desc',i,f'{i}.pdf')
                    for i,p,part in [(1,'fmt/1','p1'),(2,'fmt/2','p1'),(3,'fmt/1','p2'),(4,'fmt/2','p1')]])
            meta={'by_puid':{'fmt/1':{},'fmt/2':{}},'xml_mapping':{'state':'work_sha256_verified'}}
            snap=SimpleNamespace()
            with patch.object(formats,'_checked_db',return_value=db),patch.object(formats,'copied_page_counts',return_value={}):
                first=formats.file_page_seek(snap,meta,puid=None,part_id='p1',limit=2)
                self.assertEqual([r['id'] for r in first['rows']],[1,2])
                self.assertTrue(first['has_next'])
                rest=formats.file_page_seek(snap,meta,puid=None,part_id='p1',after_id=first['next_cursor'],limit=2)
                self.assertEqual([r['id'] for r in rest['rows']],[4])
                self.assertFalse(rest['has_next'])
                self.assertEqual([r['id'] for r in formats.file_page_seek(snap,meta,puid='fmt/1')['rows']],[1,3])
                with self.assertRaises(ValueError):formats.file_page_seek(snap,meta,puid='missing')
                with self.assertRaises(ValueError):formats.file_page_seek(snap,{**meta,'xml_mapping':{}},puid=None,part_id='p1')


@unittest.skipUnless(find_spec('PySide6'),'PySide6 required for visual geometry')
class QtTests(unittest.TestCase):
    def test_file_label_does_not_change_height(self):
        import os
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtWidgets import QApplication,QWidget,QVBoxLayout,QLabel
        from gui_qt.stable_file_line_v032_a34 import StableFileLine
        app=QApplication.instance() or QApplication([])
        window=QWidget();layout=QVBoxLayout(window)
        line=StableFileLine(window);footer=QLabel('Neste',window)
        layout.addWidget(line);layout.addWidget(footer)
        window.resize(360,200);window.show();app.processEvents()
        original=(line.height(),footer.y())
        for value in ('file.pdf','DOKUMENTER/'+'a'*1000+'.pdf','', 'next.pdf',''):
            line.set_path(value);app.processEvents()
            self.assertEqual((line.height(),footer.y()),original)
            self.assertEqual(line.toolTip(),'Aktuell fil: '+value if value else '')
        window.close()
