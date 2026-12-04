"""Observed metadata and UI contract, never normative pass/fail."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from app import metadata_distribution_v027_a47 as a47
from app import individual_analysis_v027_a46 as a46

# Inject the existing A37 structural contract for the isolated read-model tests.
# The production integration test below uses the real modules in the checkout.
TAGS = {k:k for k in a47.KINDS} | {'saksmappe':'mappe','journalpost':'registrering','basisregistrering':'registrering'}
PARENTS = {'arkiv':(None,'arkiv'),'arkivdel':('arkiv',),'klassifikasjonssystem':('arkivdel',),
           'klasse':('klassifikasjonssystem','klasse'),'mappe':('arkivdel','klasse','mappe'),
           'registrering':('arkivdel','klasse','mappe'),'dokumentbeskrivelse':('registrering',),
           'dokumentobjekt':('dokumentbeskrivelse','registrering')}
NS='http://www.arkivverket.no/standarder/noark5/arkivstruktur'
XML=f'''<arkiv xmlns="{NS}" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xmlns:ext="urn:extension">
<systemID>a</systemID><arkivstatus>Avsluttet</arkivstatus>
<arkivdel><systemID>p1</systemID><tittel>Lik tittel</tittel>
<klassifikasjonssystem><systemID>sys</systemID><klasse><systemID>k</systemID><klasseID>1</klasseID>
<mappe xsi:type="saksmappe"><systemID>m1</systemID><saksstatus>Avsluttet</saksstatus>
<registrering xsi:type="journalpost"><systemID>r1</systemID><journalstatus>Journalført</journalstatus><journalstatus>Journalført</journalstatus>
<avskrivning><avskrivningsmaate>Besvart med brev</avskrivningsmaate></avskrivning>
<avskrivning><avskrivningsmaate>Besvart med brev</avskrivningsmaate></avskrivning>
<avskrivning><avskrivningsmaate>  </avskrivningsmaate></avskrivning>
<korrespondansepart><korrespondanseparttype>Avsender</korrespondanseparttype></korrespondansepart>
<virksomhetsspesifikkeMetadata><ext:journalstatus>UTVIDELSE</ext:journalstatus><ext:mappe><ext:felt>verdi</ext:felt></ext:mappe></virksomhetsspesifikkeMetadata>
<dokumentbeskrivelse><systemID>d1</systemID><dokumentstatus>Dokumentet er ferdigstilt</dokumentstatus>
<dokumentobjekt><systemID>o1</systemID><variantformat>Arkivformat</variantformat><referanseDokumentfil>DOKUMENTER/1.pdf</referanseDokumentfil></dokumentobjekt>
</dokumentbeskrivelse></registrering>
<registrering><systemID>r2</systemID><journalstatus/><avskrivning><avskrivningsmaate xsi:nil="true"/></avskrivning></registrering>
<registrering><systemID>r3</systemID><journalstatus>   </journalstatus></registrering>
<registrering><systemID>r4</systemID></registrering>
</mappe></klasse></klassifikasjonssystem></arkivdel>
<arkivdel><systemID>p2</systemID><tittel>Lik tittel</tittel><registrering><systemID>r5</systemID><journalstatus>Ekspedert</journalstatus></registrering></arkivdel>
</arkiv>'''


def digest(p): return sha256(p.read_bytes()).hexdigest()


class MetadataTests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory(); self.addCleanup(temp.cleanup)
        self.base=Path(temp.name); self.work=self.base/'Work'; self.source=self.base/'Source'
        self.work.mkdir(); self.source.mkdir(); self.xml=self.source/'arkivstruktur.xml'; self.xml.write_text(XML,encoding='utf-8')
        self.report_rel='noark5_reports/depot_validation/JOB-001__r1/depot_validation_report.json'
        self.report=self.work/self.report_rel; self.report.parent.mkdir(parents=True)
        self.manifest=self.report.with_name('artifact_manifest.json')
        self.job={'file_type':'dwm-work-job','job_uid':'u1','job':{'job_id':'JOB-001','job_uid':'u1','source_extraction':str(self.source)}}
        self.write(self.work/'job.json',self.job)
        self.identity={'schema_version':2,'job_id':'JOB-001','job_uid':'u1','operation_id':'build_noark5_depot_report','run_id':'r1','source_extraction':str(self.source)}
        self.write(self.manifest,self.identity)
        self.doc={'report_type':'noark5_depot_validation','archive_parts':[{'archive_part':{'system_id':p,'title':'Lik tittel'}} for p in ('p1','p2')],
                  'delivery_validation':{'complete':True,'version':'5.0','source_sha256':digest(self.xml)}}
        self.write(self.report,self.doc)
        self.snapshot=SimpleNamespace(work=self.work,report_path=self.report,job_uid='u1',job_id='JOB-001')

    def write(self,p,obj): p.write_text(json.dumps(obj,ensure_ascii=False),encoding='utf-8')

    def update_xml(self,text):
        self.xml.write_text(text,encoding='utf-8'); self.doc['delivery_validation']['source_sha256']=digest(self.xml); self.write(self.report,self.doc)

    def load(self,**kw):
        kw.setdefault('resolver',lambda work,name:self.xml)
        kw.setdefault('structure',(TAGS,PARENTS))
        return a47.prepare_index(self.snapshot,**kw)

    def field(self,i,kind,path,part=''):
        result=a47.field_page(i,kind,part,search=path.split(' / ')[-1].split(' [')[0])
        return next(r for r in result['rows'] if r['path']==path)

    def test_occurrences_owners_and_missing_are_distinct(self):
        i=self.load(); r=self.field(i,'registrering','journalstatus')
        self.assertEqual((r['occurrences'],r['present'],r['missing'],r['empty'],r['whitespace']),(5,4,1,1,1))
        g=a47.group_page(i,'registrering',r['id'])
        j=next(x for x in g['rows'] if x['value']=='Journalført')
        self.assertEqual((j['occurrences'],j['owners']),(2,1))
        self.assertEqual({x['state'] for x in g['rows']},{'value','empty','whitespace'})
        o=a47.occurrence_page(i,'registrering',r['id'],state='value',sample=j['sample'])
        self.assertEqual(o['total'],2); self.assertEqual({x['system_id'] for x in o['rows']},{'r1'})
        m=a47.occurrence_page(i,'registrering',r['id'],state='missing')
        self.assertEqual([x['system_id'] for x in m['rows']],['r4'])

    def test_same_title_different_scope(self):
        i=self.load(); r=self.field(i,'registrering','journalstatus')
        one=a47.group_page(i,'registrering',r['id'],'p1'); two=a47.group_page(i,'registrering',r['id'],'p2')
        self.assertEqual((one['owners'],one['present'],one['missing']),(4,3,1))
        self.assertEqual((two['owners'],two['present'],two['missing']),(1,1,0))
        self.assertEqual([x['value'] for x in two['rows']],['Ekspedert'])
        self.assertNotIn('Ekspedert',[x['value'] for x in one['rows']])
        with self.assertRaisesRegex(a47.MetadataError,'entydig'): a47.field_page(i,'registrering','Lik tittel')

    def test_nested_repeat_and_nil(self):
        i=self.load(); r=self.field(i,'registrering','avskrivning / avskrivningsmaate','p1')
        self.assertEqual((r['occurrences'],r['present'],r['missing'],r['nil']),(4,2,2,1))
        g=a47.group_page(i,'registrering',r['id'],'p1')
        self.assertEqual({x['state'] for x in g['rows']},{'value','whitespace','nil'})
        self.assertEqual(next(x['occurrences'] for x in g['rows'] if x['value']=='Besvart med brev'),2)

    def test_relation_is_observation_not_c19_reexecution(self):
        i=self.load(); r=self.field(i,'registrering','→ dokumentbeskrivelse')
        self.assertEqual((r['occurrences'],r['present'],r['missing']),(1,1,4))
        m=a47.occurrence_page(i,'registrering',r['id'],'p2',state='missing')
        self.assertEqual([x['system_id'] for x in m['rows']],['r5'])

    def test_unobserved_seed_and_no_owners(self):
        i=self.load(); r=self.field(i,'registrering','journaldato')
        self.assertEqual((r['occurrences'],r['present'],r['missing']),(0,0,5))
        p=a47.field_page(i,'arkiv','p1')
        self.assertEqual(p['owners'],0); self.assertTrue(all(r['missing']==0 for r in p['rows']))

    def test_all_eight_levels_and_namespace_identity(self):
        i=self.load()
        counts=[a47.field_page(i,k)['owners'] for k in a47.KINDS]
        self.assertEqual(counts,[1,2,1,1,1,5,1,1])
        r=self.field(i,'registrering','virksomhetsspesifikkeMetadata / journalstatus [urn:extension]')
        self.assertIn('urn:extension',r['qualified_path']); self.assertEqual(r['occurrences'],1)
        self.assertEqual(a47.field_page(i,'mappe')['owners'],1)
        self.assertEqual(self.field(i,'registrering','@xsi:type')['occurrences'],1)

    def test_cache_reuses_only_attested_bytes_without_source(self):
        i=self.load(); self.xml.unlink()
        def fail(*_): self.fail('Source must not be resolved for verified cache')
        j=self.load(resolver=fail)
        self.assertEqual(i.relative,j.relative); self.assertEqual(i.sha,j.sha)
        self.assertEqual(a47.field_page(j,'registrering')['owners'],5)

    def test_source_mismatch_and_cancellation_no_publication(self):
        self.xml.write_text(XML+'\n',encoding='utf-8')
        with self.assertRaisesRegex(a47.MetadataError,'SHA-256'): self.load()
        folder=self.work/a47.INDEX_DIR
        self.assertEqual(list(folder.iterdir()),[])
        self.update_xml(XML)
        with self.assertRaises((a47.MetadataCancelled,a46.AnalysisCancelled)): self.load(cancelled=lambda:True)
        self.assertEqual(list(folder.iterdir()),[])

    def test_no_hash_or_other_job_rejected(self):
        self.doc['delivery_validation']['complete']=False; self.write(self.report,self.doc)
        with self.assertRaisesRegex(a47.MetadataError,'kildeattest'): self.load()
        self.doc['delivery_validation']['complete']=True; self.write(self.report,self.doc)
        self.identity['job_uid']='other'; self.write(self.manifest,self.identity)
        with self.assertRaisesRegex(a47.MetadataError,'identitet'): self.load()

    def test_tampered_index_refused(self):
        i=self.load(); db=self.work/i.relative
        with db.open('ab') as stream: stream.write(b'X')
        with self.assertRaisesRegex(a47.MetadataError,'endret'): a47.field_page(i,'registrering')
        with self.assertRaisesRegex(a47.MetadataError,'SHA-256'): self.load()

    def test_no_source_or_original_work_modification(self):
        before={p:digest(p) for p in (self.xml,self.report,self.manifest,self.work/'job.json')}
        self.load(); self.assertEqual(before,{p:digest(p) for p in before})

    def test_long_values_not_merged_by_preview(self):
        common='a'*9000
        self.update_xml(XML.replace('Journalført</journalstatus><journalstatus>Journalført',common+'A</journalstatus><journalstatus>'+common+'B'))
        i=self.load(); r=self.field(i,'registrering','journalstatus'); g=a47.group_page(i,'registrering',r['id'])
        long=[x for x in g['rows'] if x['value_length']>8000]
        self.assertEqual(len(long),2); self.assertEqual(long[0]['value'],long[1]['value'])
        for v in long:
            self.assertEqual(a47.occurrence_page(i,'registrering',r['id'],state=v['state'],sample=v['sample'])['total'],1)

    def test_sample_id_cannot_cross_scope(self):
        i=self.load(); r=self.field(i,'registrering','journalstatus'); g=a47.group_page(i,'registrering',r['id'],'p2')
        with self.assertRaisesRegex(a47.MetadataError,'omfang'): a47.occurrence_page(i,'registrering',r['id'],'p1',state='value',sample=g['rows'][0]['sample'])

    def test_paging_all_values(self):
        regs=''.join(f'<registrering><systemID>q{n}</systemID><journalstatus>V{n:03}</journalstatus></registrering>' for n in range(205))
        self.update_xml(XML.replace('<registrering><systemID>r5',regs+'<registrering><systemID>r5'))
        i=self.load(); r=self.field(i,'registrering','journalstatus','p2'); pages=[a47.group_page(i,'registrering',r['id'],'p2',page=n) for n in range(3)]
        self.assertEqual(pages[0]['total'],206); self.assertEqual([len(x['rows']) for x in pages],[100,100,6])
        self.assertEqual(len({x['sample'] for p in pages for x in p['rows']}),206)

    def test_duplicate_source_part_is_not_merged(self):
        self.update_xml(XML.replace('<systemID>p2</systemID>','<systemID>p1</systemID>'))
        i=self.load()
        with self.assertRaisesRegex(a47.MetadataError,'entydig'): a47.field_page(i,'registrering','p1')

    def test_foreign_namespace_fields_same_local_name_remain_separate(self):
        self.update_xml(XML.replace('<journalstatus/>','<journalstatus/><ext:journalstatus>other</ext:journalstatus>'))
        i=self.load(); rows=a47.field_page(i,'registrering',search='journalstatus')['rows']
        direct=[r for r in rows if r['path'] in ('journalstatus','journalstatus [urn:extension]')]
        self.assertEqual(len(direct),2); self.assertNotEqual(direct[0]['qualified_path'],direct[1]['qualified_path'])

    def test_dtd_is_rejected(self):
        self.update_xml('<!DOCTYPE arkiv [<!ENTITY x "internal">]>'+XML)
        with self.assertRaisesRegex(a47.MetadataError,'DTD'): self.load()

    def test_outside_work_report_rejected(self):
        other=self.base/'Other'/self.report_rel; other.parent.mkdir(parents=True); other.write_bytes(self.report.read_bytes())
        self.snapshot.report_path=other
        with self.assertRaisesRegex(a47.MetadataError,'utenfor Work'): self.load()

    def test_cancellation_after_parse_has_started(self):
        self.update_xml(XML.replace('<registrering><systemID>r5',
            '<registrering><systemID>x</systemID><journalstatus>J</journalstatus></registrering>'*2000+'<registrering><systemID>r5'))
        started = False
        def progress(owners, facts):
            nonlocal started
            started = True
        with self.assertRaises(a47.MetadataCancelled):
            self.load(progress=progress,cancelled=lambda:started)
        self.assertTrue(started)
        self.assertEqual(list((self.work/a47.INDEX_DIR).iterdir()),[])

    def test_changed_report_during_build_refused(self):
        self.update_xml(XML.replace('<registrering><systemID>r5',
            '<registrering><systemID>x</systemID><journalstatus>J</journalstatus></registrering>'*1000+'<registrering><systemID>r5'))
        def progress(owners,facts):
            self.write(self.report,dict(self.doc,changed=True))
        with self.assertRaisesRegex(a47.MetadataError,'endret under innlasting'):
            self.load(progress=progress)
        self.assertEqual(list((self.work/a47.INDEX_DIR).iterdir()),[])

    def test_windows_work_prefix_alias(self):
        alias = self.work.parent/'SHORT~1'
        canonical = self.work.resolve(strict=True)
        original_resolve = type(self.work).resolve
        def resolve(path,*args,**kwargs):
            if path == alias: return canonical
            return original_resolve(path,*args,**kwargs)
        self.snapshot.work = canonical
        self.snapshot.report_path = alias/self.report_rel
        with patch.object(type(self.work),'resolve',new=resolve):
            i=self.load()
        self.assertEqual(a47.field_page(i,'registrering')['owners'],5)

    def test_production_source_resolver_and_existing_structure(self):
        # Actual repo integration, not an alternate production reader.
        if not (a46.ROOT/'app/noark_object_browser_v027_a5.py').is_file():
            self.skipTest('Full baseline modules not present in isolated delta')
        from app.noark_object_browser_v027_a5 import EXPANDED_TAGS, EXPANDED_PARENTS
        from app.ks_xml_evidence_v023_a19 import resolve_source_xml
        self.assertEqual(EXPANDED_TAGS,TAGS); self.assertEqual(EXPANDED_PARENTS,PARENTS)
        self.assertEqual(resolve_source_xml(self.work,'arkivstruktur.xml'),self.xml.resolve())
        i=a47.prepare_index(self.snapshot)
        self.assertEqual(a47.field_page(i,'registrering')['owners'],5)

    def test_readable_labels_preserve_ids(self):
        self.assertEqual(a47.metric_label('kdrs.c19','registration_without_document_description'),'Registreringer uten dokumentbeskrivelse')
        self.assertEqual(a47.metric_label('other','extension_unknown'),'extension_unknown')

    def test_existing_a46_routes_preserved(self):
        gui=(a46.ROOT/'gui_qt/individual_analysis_v027_a46.py').read_text(encoding='utf-8')
        for marker in ('class IndividualAnalysisDialog','class Noark5ControlWorkspaceV46','install_individual_analysis_v46','a46_individual_from_analysis','a47_metadata_from_analysis','PanelOrientation','Tekniske detaljer'):
            self.assertIn(marker,gui)


if __name__=='__main__': unittest.main()
