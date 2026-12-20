"""Step 6 uses the existing specialists with one entrance and correct A210 totals."""
import hashlib
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from app import professional_review_v031_a6 as review
from app import structure_review_v031_a8 as structure
from app import validation_workspace_v030_a1 as validation


class ReviewNavigationTests(unittest.TestCase):
    def test_specialist_actions_are_level_specific(self):
        for lev in (-1,):
            self.assertEqual(review.specialist_actions(lev),(False,False,False))
        self.assertEqual(review.specialist_actions(0),(False,True,False))
        for lev in range(1,8):
            self.assertEqual(review.specialist_actions(lev),(True,False,False))
        self.assertEqual(review.specialist_actions(8),(True,True,False))
        self.assertEqual(review.specialist_actions(9),(False,True,True))

    def test_fresh_entry_ignores_saved_cursor_and_resume_restores_it(self):
        saved=dict(mode='findings',part='part-a',level=8,status='done',
                   severity='ERROR',order='part',page=3,index=4,
                   key='a'*64,group='b'*64)
        parts={'part-a':'A','part-b':'B'}
        fresh=review.entry_cursor(saved,parts,mode='structure')
        self.assertEqual(fresh,review.safe_cursor(None,parts))
        self.assertEqual((fresh['level'],fresh['part'],fresh['group'],fresh['page']),
                         (0,'','',0))
        self.assertEqual(review.entry_cursor(saved,parts),{**saved,'priorities':[],
            'auto_advance':False,'group_page':0,'group_index':0})
        self.assertEqual(review.entry_cursor(None,parts),fresh)
        self.assertEqual(review.entry_cursor(saved,parts,mode='structure',part='part-b')['level'],2)
        self.assertEqual(review.entry_cursor(saved,parts,mode='structure',part='part-b')['part'],'part-b')
        self.assertEqual(review.entry_cursor(saved,parts,mode='findings')['level'],0)
        self.assertEqual(review.entry_cursor(saved,{'part-b':'B'})['part'],'')

    def test_explicit_structure_level_does_not_restore_previous_cursor(self):
        from app.extraction_home_v031_a5 import structure_route
        for _,label,level in validation.COUNT_FIELDS:
            self.assertEqual(structure_route(label),f'level:{level}')
            cursor=review.entry_cursor({'level':9,'part':'part-a'}, {'part-a':'A'},mode='structure',level=level)
            self.assertEqual((cursor['level'],cursor['part']),(level,''))
        self.assertEqual(structure_route('Dokumentfiler (inventar)'),'level:9')
        self.assertIsNone(structure_route('ukjent'))
        self.assertEqual(review.entry_cursor(None,{},mode='structure',level=99)['level'],0)

    def test_same_inventory_count_in_summary_and_content(self):
        session=SimpleNamespace(snapshot=SimpleNamespace(report={'summary':{},'archive_parts':[{'archive_part':{'system_id':'part'}}]}),
            report_rel='report.json',report_sha='r',
            inventory={'files':123456,'source':'inventory.json','sha':'s','run_id':'run'})
        for lev in (0,9):
            rows=[r for r in structure.content_from_report(session,'',lev) if r.target==9]
            self.assertEqual(len(rows),1)
            self.assertEqual(rows[0].value,'123 456')
            self.assertEqual((rows[0].source,rows[0].sha),('inventory.json','s'))
            self.assertIn('123 456',review.structure_summary(session,'',lev))
        for inventory,expected in (({},'Ukjent'),({'files':0},'0'),({'files':True},'Ukjent')):
            session.inventory=inventory
            self.assertEqual(structure.content_from_report(session,'',9)[0].value,expected)
        session.inventory={'files':123456}
        self.assertEqual(structure.content_from_report(session,'part',9)[0].value,'Ukjent')

    def test_total_without_document_index_and_tamper_fails(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td)
            def make(name):
                p=root/name;p.write_text(name)
                return hashlib.sha256(p.read_bytes()).hexdigest()
            inv={'source':'inventory.json','sha':make('inventory.json'),
                 'manifest':'manifest.json','manifest_sha':make('manifest.json'),
                 'files':42,'run_id':'run'}
            session=validation.Session(SimpleNamespace(work=root,report={'summary':{}},parts=[]),
                         'report.json','r','5.0',[],0,{})
            session.inventory=inv
            model={'anchors':{'report.json':'r'},'part_id':'','metrics':[]}
            with patch.object(validation,'check_revision'), patch(
                    'app.individual_analysis_v027_a46.load_individual_analysis',return_value=model) as load,patch(
                    'app.noark5_document_workbench_v027_a6.find_document_index',side_effect=AssertionError('no index work')):
                result=validation.load_scope(session,include_documents=False)
                self.assertFalse(load.call_args.kwargs['include_documents'])
                self.assertEqual(next(r.value for r in result[0] if r.target==9),'42')
                (root/'inventory.json').write_text('tampered')
                with self.assertRaisesRegex(ValueError,'endret'):
                    validation.load_scope(session,include_documents=False)

if __name__=='__main__':unittest.main()
