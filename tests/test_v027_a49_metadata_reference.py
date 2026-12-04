"""Version, exact field context and separate reference/evidence regression."""
from __future__ import annotations

import json
from pathlib import Path
from hashlib import sha256
import shutil
import tempfile
import unittest
from types import SimpleNamespace

from app import metadata_reference_v027_a49 as a49
from app import metadata_distribution_v027_a47 as a47
import test_v027_a47_metadata_distribution as fixtures


def path(*names, ns=a49.NS):
    return json.dumps([['element','{'+ns+'}'+name] for name in names], separators=(',',':'))


class SchemaTests(unittest.TestCase):
    def test_source_catalogues_and_counts(self):
        expected={'3.1':(158,315),'4.0':(158,315),'5.0':(159,336)}
        for v,(n,p) in expected.items():
            with self.subTest(v=v):
                schema=a49.schema_reference(v)
                self.assertEqual(len(schema.types),n)
                self.assertEqual(len(schema.structures),29)
                self.assertEqual(len(schema.by_path),p)
                self.assertEqual(len(schema.commit),40)
                for source in schema.sources.values():
                    self.assertIn('/v'+v+'/',source['path'])
                    self.assertRegex(source['git_blob'],r'^[0-9a-f]{40}$')

    def test_context_and_exact_namespace(self):
        s=a49.schema_reference('5.0')
        for kind,fields,mid in [('arkiv',('arkivstatus',),'M050'),('arkivdel',('arkivdelstatus',),'M051'),
                                ('mappe',('saksstatus',),'M052'),('registrering',('journalstatus',),'M053'),
                                ('registrering',('avskrivning','avskrivningsmaate'),'M619'),
                                ('registrering',('korrespondansepart','postadresse'),'M406'),
                                ('dokumentbeskrivelse',('dokumentstatus',),'M054'),
                                ('dokumentobjekt',('variantformat',),'M700')]:
            self.assertEqual(s.lookup(kind,path(*fields)).identifier,mid)
        self.assertEqual(s.lookup('arkiv',path('journalstatus')).state,'unmapped')
        self.assertEqual(s.lookup('registrering',path('journalstatus',ns='urn:extension')).state,'foreign')
        self.assertEqual(s.lookup('registrering',path('virksomhetsspesifikkeMetadata','journalstatus')).state,'unmapped')
        self.assertEqual(s.lookup('registrering',path('dokumentbeskrivelse','dokumentstatus')).state,'unmapped')
        self.assertEqual(s.lookup('registrering',path('korrespondansepart')).state,'structure')
        self.assertEqual(s.lookup('registrering',[["attribute","type"]]).state,'structure')

    def test_version_changes_not_inferred(self):
        old=a49.schema_reference('3.1'); new=a49.schema_reference('5.0')
        self.assertEqual(old.lookup('mappe',path('sakspart','sakspartNavn')).identifier,'M302')
        self.assertFalse(new.lookup('mappe',path('sakspart','sakspartNavn')).identifier)
        self.assertEqual(new.lookup('mappe',path('part','partNavn')).identifier,'M302')
        self.assertFalse(old.lookup('mappe',path('part','partNavn')).identifier)
        self.assertEqual(old.types['filstoerrelse'][1],'xs:string')
        self.assertEqual(new.types['filstoerrelse'][1],'xs:integer')
        self.assertTrue(any(k=='enumeration' for k,_ in old.types['journalstatus'][2]))
        self.assertFalse(any(k=='enumeration' for k,_ in new.types['journalstatus'][2]))
        self.assertIsNone(a49.schema_reference('5.5'))

    def test_unknown_version_has_no_m_id(self):
        c=a49.ReferenceContext('')
        self.assertEqual(c.lookup('registrering',path('journalstatus')).state,'unknown_version')
        self.assertEqual(c.search_paths('registrering','M053'),())

    def test_metadata_and_context_different(self):
        s=a49.schema_reference('5.0')
        r=s.lookup('registrering',path('journalstatus'))
        self.assertTrue(all(d.owner_type=='journalpost' for d in r.declarations))
        self.assertEqual(r.reference.owner,'registrering')
        self.assertEqual(r.reference.profile,'noark5')
        self.assertEqual(r.reference.version,'5.0')
        self.assertTrue(r.reference.source.endswith('/metadatakatalog.xsd'))

    def test_qualified_search(self):
        s=a49.schema_reference('5.0')
        self.assertEqual(s.search_paths('registrering','m053'),(path('journalstatus'),))
        self.assertEqual(s.search_paths('arkiv','M053'),())
        self.assertIn(path('avskrivning','avskrivningsmaate'),s.search_paths('registrering','M619'))


class ReferenceTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup); self.root=Path(self.tmp.name)
        dest=self.root/a49.SCHEMA; dest.parent.mkdir(parents=True)
        shutil.copyfile(a49.ROOT/a49.SCHEMA,dest)
        self.write(a49.STANDARDS/'noark5_standard_values.json',{'versions':{'5.0':{'source':{'title':'Test source'},'value_sets':{
            'M053_journalstatus':{'metadata_id':'M053','values':['Arkivert','Journalført'],'value_set_role':'obligatory_values'}}},'3.1':{'value_sets':{}}}})
        self.write(a49.STANDARDS/'metadata/5.0.json',{'noark_version':'5.0','metadata':[{'metadata_id':'M053','name':'journalstatus','verification_status':'verified_for_registered_value_set'}]})
        self.write(a49.STANDARDS/'requirements/5.0.json',{'noark_version':'5.0','requirements':[
            {'noark_version':'5.0','requirement_id':'r1','related_metadata_id':'M053','subject':'registrering','extract_validation':{'directly_testable_from_extract':True,'implemented_as_dwm_control':False}},
            {'noark_version':'5.0','requirement_id':'r2','subject':'klasse','extract_validation':{'directly_testable_from_extract':False}}]})
        self.write(a49.STANDARDS/'delivery_value_conditions_v023_a10.json',{'versions':{'5.0':{'source':{'file':'vedlegg.pdf','sha256':'a'*64},'rules':[{'metadata_id':'M053','xml_field':'journalstatus','delivery_values':['Arkivert'],'page':12}]}}})
        self.write(Path('config/noark5/tests/xpath_catalog_2026_05_26.json'),{'tests':[
            {'test_id':'kdrs.c15','status':'active','noark_versions':['5.0'],'source_xml':'arkivstruktur.xml','execution':{'select':'//registrering/journalstatus'},'standard_value_checks':[{'versions':['5.0'],'value_set_id':'M053_journalstatus','metric_id':'journal_status_counts','id':'journal_status'}]},
            {'test_id':'candidate','status':'active','noark_versions':['5.0'],'source_xml':'arkivstruktur.xml','execution':{'select':'//journalstatus'}},
            {'test_id':'different_version','status':'active','noark_versions':['3.1'],'source_xml':'arkivstruktur.xml','execution':{'select':'//journalstatus'}}]})

    def write(self,p,obj):
        q=self.root/p; q.parent.mkdir(parents=True,exist_ok=True); q.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8')

    def context(self,report=None,version='5.0'):
        return a49.ReferenceContext(version,root=self.root,report=report)

    def test_standard_and_delivery_distinct(self):
        c=self.context(); l=c.lookup('registrering',path('journalstatus'))
        self.assertEqual(c.relations(l,'value','Journalført'),('I listen','Ikke i listen'))
        self.assertEqual(c.relations(l,'value','Arkivert'),('I listen','I listen'))
        self.assertEqual(c.relations(l,'value','Arkivert '),('Ikke i listen','Ikke i listen'))
        self.assertEqual(c.relations(l,'empty',''),('Ikke tekstverdi','Ikke tekstverdi'))
        self.assertEqual(c.relations(l,'value','Arkivert',False),('Forkortet – ikke sammenlignet','Forkortet – ikke sammenlignet'))
        other=self.context(version='3.1'); l=other.lookup('registrering',path('journalstatus'))
        self.assertEqual(other.relations(l,'value','Arkivert'),('Ikke registrert','Ikke registrert'))

    def test_explicit_links_not_field_candidates_or_requirements(self):
        c=self.context({'technical_validation':{'tests':[{'test_id':'kdrs.c15','status':'ok'}]}})
        self.assertEqual(c.links['M053_journalstatus'],[('kdrs.c15','journal_status_counts','journal_status')])
        self.assertEqual(c.candidates['journalstatus'],{'kdrs.c15','candidate'})
        self.assertIn('Lagret A250-status: ok',c.type_detail('M053','journalstatus'))
        rows=c.requirement_rows(); self.assertIn('Ikke implementert',rows[0][3]); self.assertIn('Ikke direkte testbart',rows[1][3])
        self.assertEqual(self.context(version='3.1').requirement_rows(),[])

    def test_missing_or_duplicate_test_status(self):
        c=self.context({'technical_validation':{'tests':[{'test_id':'kdrs.c15','status':'ok'},{'test_id':'kdrs.c15','status':'failed'}]}})
        self.assertIn('ikke entydig',c._test_status('kdrs.c15'))
        self.assertEqual(c._test_status('candidate'),'Ingen entydig lagret status')

    def test_missing_registry_not_cross_version(self):
        (self.root/a49.STANDARDS/'metadata/5.0.json').unlink()
        c=self.context(); self.assertTrue(c.warnings)
        self.assertEqual(c.lookup('registrering',path('journalstatus')).identifier,'M053')

    def test_existing_distribution_with_m_id_and_same_counts(self):
        fixture=fixtures.MetadataTests('test_occurrences_owners_and_missing_are_distinct'); fixture.setUp()
        self.addCleanup(fixture.doCleanups)
        idx=fixture.load(); c=self.context()
        old=a47.field_page(idx,'registrering',search='journalstatus')['rows']
        self.assertTrue(old)
        new=a47.field_page(idx,'registrering',search='M053',reference=c)['rows']
        self.assertEqual(len(new),1)
        self.assertEqual(new[0]['metadata_id'],'M053')
        orig=next(r for r in old if r['qualified_path']==new[0]['qualified_path'])
        for k in ('id','present','missing','occurrences'):
            self.assertEqual(orig[k],new[0][k])
        self.assertEqual(a47.field_page(idx,'registrering','p2',search='M053',reference=c)['rows'][0]['present'],1)
        self.assertEqual(a47.field_page(idx,'registrering',search='M053',reference=self.context(version='3.1'))['rows'],[])

    def test_saved_report_hash_rechecked(self):
        fixture=fixtures.MetadataTests('test_occurrences_owners_and_missing_are_distinct'); fixture.setUp(); self.addCleanup(fixture.doCleanups)
        idx=fixture.load()
        c=a49.for_index(idx); self.assertFalse(c.evidence_note)
        report=idx.binding.work/idx.binding.report_rel
        report.write_text('{}',encoding='utf-8')
        c=a49.for_index(idx); self.assertIn('utilgjengelig',c.evidence_note); self.assertEqual(c.saved,{})


if __name__=='__main__': unittest.main()
