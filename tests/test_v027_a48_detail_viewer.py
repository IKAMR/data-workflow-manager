"""Source-bound viewer, structure, text paging and explicit editor-copy contract."""
import hashlib
import json
from pathlib import Path
import os
import tempfile
import unittest
from unittest.mock import patch

from app import detail_viewer_v027_a48 as v


class DetailViewerTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(); self.addCleanup(self.temp.cleanup)
        self.work=Path(self.temp.name)/'Work'; self.work.mkdir()

    def make(self,name,raw,attested=True,**kwargs):
        path=self.work/name; path.write_bytes(raw)
        expected=hashlib.sha256(raw).hexdigest() if attested else ''
        ref=v.work_ref(self.work,name,expected)
        result=v.prepare(ref,**kwargs); self.addCleanup(result.close)
        return result

    def test_xml_structure_attributes_and_line_anchor(self):
        i=self.make('test.xml',b'<?xml version="1.0"?>\n<arkiv xmlns="urn:noark"><mappe code="1">Hei</mappe>\n<mappe>Hallo</mappe></arkiv>')
        self.assertEqual(i.lines,3)
        root=v.tree_page(i)['rows'][0]
        self.assertEqual(root['label'],'{urn:noark}arkiv')
        children=v.tree_page(i,root['id'])['rows']
        self.assertEqual([x['value'] for x in children],['Hei','Hallo'])
        self.assertEqual(v.tree_page(i,children[0]['id'])['rows'][0]['label'],'@code')
        self.assertEqual(v.line_segment(i,3),3)

    def test_json_duplicate_keys_are_not_overwritten(self):
        i=self.make('result.json',b'{"count":0,"count":1,"items":[null,true,"text"]}')
        root=v.tree_page(i)['rows'][0]
        children=v.tree_page(i,root['id'])['rows']
        self.assertEqual([x['label'] for x in children],['count','count','items'])
        self.assertEqual([x['value'] for x in children[:2]],['0','1'])
        self.assertEqual([x['value'] for x in v.tree_page(i,children[2]['id'])['rows']],['null','true','text'])

    def test_streaming_json_structure(self):
        try:
            import ijson
        except ImportError:
            self.skipTest('ijson unavailable in isolated environment')
        with patch.object(v,'SMALL_JSON',1):
            i=self.make('stream.json',b'{"values":[0,true,null,{"a":"b"}]}')
        self.assertGreater(i.nodes,0,i.structure_status)
        root=v.tree_page(i)['rows'][0]['id']
        array=v.tree_page(i,root)['rows'][0]['id']
        rows=v.tree_page(i,array)['rows']
        self.assertEqual([x['value'] for x in rows[:3]],['0','true','null'])

    def test_jsonl_lines(self):
        i=self.make('results.jsonl',b'{"n":1}\n\n{"n":2}\n')
        rows=v.tree_page(i)['rows']
        self.assertEqual([x['line'] for x in rows],[1,3])
        self.assertEqual(i.lines,3)

    def test_broken_json_keeps_text_not_partial_tree(self):
        i=self.make('broken.jsonl',b'{"n":1}\nnot json\n')
        self.assertEqual(i.nodes,0); self.assertIn('utilgjengelig',i.structure_status)
        self.assertEqual(v.tree_page(i)['total'],0)
        self.assertEqual(v.raw_page(i)['rows'][1]['text'],'not json')

    def test_search_all_segments_and_pages(self):
        raw=('\n'.join('Treff' if n%7==0 else 'none' for n in range(301))+'\n').encode()
        i=self.make('job.log',raw)
        first=v.search(i,'TREFF',0); last=v.search(i,'treff',10000)
        self.assertEqual(first['total'],43); self.assertEqual(first['segment'],1)
        self.assertEqual(last['segment'],295); self.assertEqual(last['position'],42)
        self.assertEqual(v.raw_page(i,last['segment'])['selected'],295)
        self.assertEqual(v.search(i,'absent')['total'],0)

    def test_cross_segment_search_no_extra_line(self):
        text='x'*(v.BLOCK-2)+'Ab'+'Cd'+'x'*(v.BLOCK-2)+'\n'
        i=self.make('long.txt',text.encode())
        self.assertEqual(i.lines,1); self.assertEqual(i.segments,2)
        self.assertEqual(v.search(i,'abcd')['total'],1)
        self.assertEqual(v.search(i,'abcd')['segment'],2)
        self.assertEqual(''.join(x['text'] for x in v.raw_page(i)['rows']),text.rstrip('\n'))

    def test_utf16_and_crlf(self):
        i=self.make('utf16.txt','æøå\r\nhei\r\nsiste'.encode('utf-16'))
        self.assertEqual(i.lines,3); self.assertEqual(v.search(i,'ÆØÅ')['total'],1)
        self.assertEqual(v.raw_page(i,3)['rows'][-1]['text'],'siste')

    def test_tree_paging(self):
        i=self.make('many.json',json.dumps(list(range(250))).encode())
        root=v.tree_page(i)['rows'][0]['id']
        self.assertEqual(v.tree_page(i,root,2)['rows'][0]['label'],'[200]')
        self.assertEqual(len(v.tree_page(i,root,100)['rows']),50)

    def test_hash_mismatch(self):
        p=self.work/'test.txt'; p.write_text('a')
        with self.assertRaisesRegex(v.DetailError,'SHA-256'):
            v.prepare(v.work_ref(self.work,p.name,'0'*64))

    def test_path_escape_and_absolute_path_rejected(self):
        p=self.work.parent/'test.txt'; p.write_text('outside')
        for relative in ('../test.txt','/test.txt','C:/test.txt','a\\test.txt'):
            with self.assertRaises(v.DetailError): v.work_ref(self.work,relative)
        with self.assertRaises(v.DetailError): v.absolute_work_ref(self.work,p.resolve())

    def test_symlink_inside_work_rejected(self):
        p=self.work.parent/'test.txt'; p.write_text('outside')
        link=self.work/'test.txt'
        try: link.symlink_to(p)
        except OSError: self.skipTest('Symlinks unavailable')
        with self.assertRaises(v.DetailError): v.work_ref(self.work,link.name)
        with self.assertRaises(v.DetailError): v.absolute_work_ref(self.work,link.absolute())

    def test_absolute_and_relative_same_file(self):
        (self.work/'results').mkdir(); p=self.work/'results'/'one.txt'; p.write_text('x')
        self.assertEqual(v.absolute_work_ref(self.work,p.resolve()),v.work_ref(self.work,'results/one.txt'))

    def test_cancel_removes_cache(self):
        p=self.work/'a.txt'; p.write_text('abc')
        with patch.object(v.tempfile,'TemporaryDirectory',wraps=tempfile.TemporaryDirectory) as factory:
            with self.assertRaises(v.Cancelled): v.prepare(v.work_ref(self.work,p.name),cancelled=lambda:True)
            self.assertEqual(factory.call_count,1)
        self.assertEqual(list(self.work.iterdir()),[p])

    def test_copy_only_and_cleanup(self):
        raw=b'example\n'; i=self.make('original.txt',raw,attested=False)
        copy=i.copy_for_editor(); copy.write_bytes(b'edited')
        self.assertEqual(i.ref.path.read_bytes(),raw)
        self.assertFalse(i.ref.expected); self.assertEqual(i.digest,hashlib.sha256(raw).hexdigest())
        folder=Path(i.folder.name); i.close(); self.assertFalse(folder.exists())

    def test_changed_file_blocks_external_copy(self):
        i=self.make('test.txt',b'original')
        i.ref.path.write_bytes(b'changed content')
        with self.assertRaises(v.DetailError): i.copy_for_editor()

    def test_editor_no_shell(self):
        import sys
        self.assertEqual(v.editor_command(sys.executable,'a file.json'),[sys.executable,'a file.json'])
        with self.assertRaises(v.DetailError): v.editor_command('python -c x','copy')

    def test_xml_no_external_entity_expansion(self):
        secret=self.work/'secret.txt'; secret.write_text('DO_NOT_LOAD')
        raw=('<!DOCTYPE a [<!ENTITY ext SYSTEM "'+secret.as_uri()+'">]><a>&ext;</a>').encode()
        i=self.make('entity.xml',raw)
        self.assertNotIn('DO_NOT_LOAD',str(v.tree_page(i)))
        self.assertEqual(v.search(i,'DO_NOT_LOAD')['total'],0)

    def test_version_floor_and_install_wiring(self):
        root=Path(__file__).resolve().parents[1]
        entry=(root/'gui_qt/__main__.py').read_text(encoding='utf-8')
        self.assertIn('extend_main(DwmMainWindow)',entry)
        self.assertIn('install_detail_viewer(window)',entry)
        self.assertIn('install_individual_analysis_v46(window)',entry)


if __name__=='__main__': unittest.main()
