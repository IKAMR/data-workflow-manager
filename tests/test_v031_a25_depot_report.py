"""QA-09: current internal report and recipient boundary, using synthetic Work."""
from hashlib import sha256
import json
from pathlib import Path
from unittest import TestCase, skipUnless
from importlib.util import find_spec
from unittest.mock import patch

import test_v030_a23_report_process as fixture_process
from noark5_workflow.reporting import professional_report_v027_a32 as report
from noark5_workflow.reporting import report_process_v030_a23 as process
from noark5_workflow.reporting import report_context_v031_a25 as context
from noark5_workflow.reporting.qa_paged_review_v023_a12 import build_paged_index, review_page
from noark5_workflow.analysis.depot_assessment import record_depot_assessment
from noark5_workflow.reporting import qa_checklist_v021_a15 as checklist

CHECKLIST_READER = report._checklist_rows


class DepotReportTests(TestCase):
    setUp = fixture_process.ProcessTests.setUp
    note = fixture_process.ProcessTests.note

    def model_with_parts(self):
        model = json.loads(self.report.read_text(encoding='utf-8'))
        model.update(assessment={}, summary={'archive_count':1, 'folder_count':7},
                     archive_parts=[{'archive_part':{'system_id':'AD-1','title':'Part <A>',
                                  'archive_period_start_date':'2001-01-01','archive_period_end_date':'2002-12-31'},
                                  'folder_count':7,
                                  'yearly_volume': {k:{'2001':2,'2002':5} for k in (*context.METRICS,'registration')}}],
                     period_reconciliation={'declared_period':{'start_date':'2001-01-01','end_date':'2002-12-31',
                                                               'start_year':2001,'end_year':2002},
                         'observed_series':{'folder_created':{'span':{'first_year':2001,'last_year':2002}}}})
        self.report.write_text(json.dumps(model),encoding='utf-8')
        self.snapshot['evidence_manifest'][0]['sha256']=sha256(self.report.read_bytes()).hexdigest()
        self.index=build_paged_index(self.work,self.snapshot)

    def draft(self, recipient, *, included=True, **kwargs):
        cat=report.load_catalog(self.work,self.snapshot,self.index)
        selection=report.Selection(cat.revision, (), report.default_depot_choices(cat) if included else ())
        p=process.prepare_report(self.work,self.snapshot,self.index,self.f.target,selection=selection,
                                  recipient=recipient,page_rows=3,**kwargs)
        self.addCleanup(lambda: p.close() if p.stage.exists() else None)
        return p

    def test_depot_main_annexes_selected_reasons_and_frozen_bytes(self):
        self.model_with_parts()
        record_depot_assessment(self.report,status='accepted_with_deviation',reason='BEGRUNNELSE <DEPOT>',
                                user=self.user,render_html=False)
        note=self.note('INTERNAL-REVIEW')
        row=review_page(self.work,self.index)['rows'][0]
        self.f.events.append({'job_uid':self.index['job_uid'],'depot_report_sha256':self.index['depot_sha256'],
            'finding_key':row['finding_key'],'status':'requires_clarification','comment':'DIRECT-REVIEW',
            'include_in_ks':False,'include_in_depot':True,'author':{'display_name':'Tester'},
            'created_utc':'2026-12-16T00:00:00Z'})
        p=self.draft('depot')
        main=(p.folder/p.entry).read_text(encoding='utf-8')
        self.assertIn('BEGRUNNELSE &lt;DEPOT&gt;',main)
        self.assertLess(main.index('Vedlegg:</b>'),main.index('Samlet faglig vurdering av uttrekket'))
        self.assertLess(main.index('Samlet faglig vurdering av uttrekket'),main.index('BEGRUNNELSE &lt;DEPOT&gt;'))
        for name in context.ANNEXES:
            self.assertIn('target="_blank" rel="noopener" href="'+name+'"',main)
        self.assertIn('Tekniske kildeposter per kontroll',(p.folder/'depot-vedlegg-c-avvik.html').read_text(encoding='utf-8'))
        self.assertIn('Akseptert med avvik',main)
        self.assertIn('INTERNAL-REVIEW',main)
        self.assertIn('Part &lt;A&gt;',main)
        self.assertIn('Ingen registrert vurdering i rapportgrunnlaget',main)
        self.assertTrue(set(context.ANNEXES)<=set(p.files))
        self.assertFalse(any(n.startswith('ks-') for n in p.files))
        a=(p.folder/'depot-vedlegg-a-uttrekk.html').read_text(encoding='utf-8')
        self.assertIn('data-yearly=',a)
        self.assertIn('2001',a)
        self.assertIn('DIRECT-REVIEW',(p.folder/'depot-funn.jsonl').read_text(encoding='utf-8'))
        self.assertIn('DIRECT-REVIEW',(p.folder/'depot-vedlegg-c-avvik.html').read_text(encoding='utf-8'))
        public=self.draft('ks')
        self.assertNotIn('DIRECT-REVIEW',(public.folder/'ks-vedlegg-c-avvik.html').read_text(encoding='utf-8'))
        before={f:(p.folder/f).read_bytes() for f in p.files}
        target=p.publish()
        self.assertEqual(before,{f:(target/f).read_bytes() for f in p.files})

    @skipUnless(all(find_spec(x) for x in ('lxml','docx','reportlab','pypdf')), 'PDF/Word dependencies')
    def test_a4_consolidated_pdf_word_selected_frozen(self):
        from pypdf import PdfReader
        from docx import Document
        self.model_with_parts()
        record_depot_assessment(self.report,status='accepted_with_deviation',reason='A4 UNIQUE CONCLUSION',
                                user=self.user,render_html=False)
        p=self.draft('depot',formats=('pdf','docx'))
        pdf=p.folder/'depot-rapport-utkast.pdf'
        word=p.folder/'depot-rapport-utkast.docx'
        self.assertTrue(pdf.is_file() and word.is_file())
        pdftext=' '.join(page.extract_text() for page in PdfReader(pdf).pages)
        self.assertIn('A4 UNIQUE CONCLUSION',pdftext)
        self.assertIn('Vedlegg B',pdftext)
        self.assertIn('A4 UNIQUE CONCLUSION',' '.join(x.text for x in Document(word).paragraphs))
        before=pdf.read_bytes(),word.read_bytes()
        target=p.publish()
        self.assertEqual(before,((target/pdf.name).read_bytes(),(target/word.name).read_bytes()))

    def test_ks_has_no_depot_notes_or_annexes(self):
        self.model_with_parts()
        self.note('INTERNAL-ONLY')
        p=self.draft('ks')
        self.assertFalse(any(n.startswith('depot-') for n in p.files))
        self.assertNotIn('INTERNAL-ONLY',''.join((p.folder/f).read_text(encoding='utf-8-sig') for f in p.files))

    def test_excluded_depot_decision_not_exposed_and_new_revision_invalidates(self):
        self.model_with_parts()
        record_depot_assessment(self.report,status='accepted',reason='OMITTED-DECISION',user=self.user,render_html=False)
        p=self.draft('depot',included=False)
        main=(p.folder/p.entry).read_text(encoding='utf-8')
        self.assertIn('Registrert, ikke valgt til denne rapporten',main)
        self.assertNotIn('OMITTED-DECISION',''.join((p.folder/f).read_text(encoding='utf-8-sig') for f in p.files))
        self.note('NEW-REVISION')
        with self.assertRaisesRegex(ValueError,'endret'):
            p.verify()

    def test_default_choices_follow_blocked_and_fixed_recipients(self):
        rows=[report._row('ok','Merknad','target','extract','note','x',{},'','source','hash'),
              report._row('blocked','Merknad','target','extract','note','x',{},'','source','hash',blocked='missing'),
              report._row('fixed','Depotets sjekkliste','target','extract','Ja','x',{},'','source','hash',fixed=['ks']),
              report._row('private','Depotets sjekkliste','target','extract','Ja','x',{},'','source','hash',fixed=[])]
        cat=report.Catalog(tuple(rows),'rev',{},'qa',{},'job','sha')
        self.assertEqual(report.default_depot_choices(cat),('ok',))
        select=report.Selection('rev',(),report.default_depot_choices(cat))
        self.assertEqual([r['id'] for r in report.select_rows(cat,select,'depot')],['ok'])
        self.assertEqual([r['id'] for r in report.select_rows(cat,select,'ks')],['fixed'])

    def test_unselected_checklist_in_internal_counts_not_report_text(self):
        point=next(p for p in checklist.POINTS if p['kind']=='control')
        entry={'event_id':'private-event','scope':'uttrekk','native_id':'',
               'point_id':point['id'],'status':'yes','comment':'PRIVATE-CHECKLIST',
               'author':{'display_name':'Tester'},'created_utc':'2026-12-16T00:00:00Z',
               'include_in_ks':False,'include_in_depot':False}
        rel=checklist.EVENT_DIR+'/'+entry['event_id']+'.json'
        path=self.work/rel
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(entry),encoding='utf-8')
        with patch.object(checklist,'_all_current',return_value=({('uttrekk','',point['id']):entry},0)):
            data=checklist.attach_checklist(self.work,self.snapshot,include_unselected=True)
            self.assertEqual(data['a15_checklist']['selected_rows'][0]['comment'],'PRIVATE-CHECKLIST')
            self.assertFalse(checklist.attach_checklist(self.work,self.snapshot)['a15_checklist']['selected_rows'])
            row,=CHECKLIST_READER(self.work,self.snapshot,report._Sources(self.work))
            self.assertEqual(row['fixed_recipients'],[])
            self.assertEqual(row['text'],'PRIVATE-CHECKLIST')
        cat=report.Catalog((row,),'rev',{},'qa',{},'job','sha')
        selected=report.select_rows(cat,report.Selection('rev'),'depot')
        html=context.summary_html(cat,selected,sections=('summary',))
        self.assertIn('1 av ',html)
        self.assertNotIn('PRIVATE-CHECKLIST',html)

    def test_alias_work_root_canonicalized_without_allowing_escape(self):
        alias=self.work.parent/self.work.name/'..'/self.work.name
        sources=report._Sources(alias)
        self.assertEqual(sources.root,self.work.resolve())
        self.assertEqual(sources.read('job.json')['job_uid'],self.index['job_uid'])
        with self.assertRaises(report.ProfessionalReportError):
            sources.read('../job.json')
        self.assertEqual(report._safe_file(alias,'job.json'),self.work.resolve()/'job.json')

    def test_missing_year_series_is_unknown_not_zero(self):
        model={'archive_parts':[{'yearly_volume':{'folder':{'2001':1}}}]}
        self.assertIn('Ikke tolket som null',context._annual(model))
        self.assertNotIn('<svg',context._annual(model))

    def test_reference_template_hash_matches_published_doc_without_catalog_change(self):
        from hashlib import sha1
        path=Path(__file__).resolve().parents[1]/checklist.DOC_BASE
        data=path.read_bytes()
        self.assertEqual(checklist.DOC_GIT_BLOB_SHA1[checklist.DOC_BASE],
                         sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest())

    def test_sections_respect_annex_selection(self):
        self.model_with_parts()
        p=self.draft('depot',sections=('summary',))
        self.assertIn('depot-vedlegg-a-uttrekk.html',p.files)
        self.assertNotIn('depot-vedlegg-b-arkivdeler.html',p.files)
        self.assertNotIn('depot-vedlegg-d-perioder.html',p.files)


class LegacyReportTest(TestCase):
    def test_accepted_review_does_not_hide_technical_error(self):
        from test_a1_depot_assessment import A1DepotAssessmentTests
        from tempfile import TemporaryDirectory
        fixture=A1DepotAssessmentTests()
        with TemporaryDirectory() as temp:
            path=fixture._report(Path(temp))
            data=json.loads(path.read_text(encoding='utf-8'))
            data['technical_validation']['status']='error'
            data['technical_validation']['summary']['error']=1
            path.write_text(json.dumps(data),encoding='utf-8')
            record_depot_assessment(path,status='accepted',reason='RECORDED-REASON',
                                    user=fixture._user(),render_html=True)
            html=path.with_name('depot_validation_report.assessed.html').read_text(encoding='utf-8')
            self.assertIn('Depot: Akseptert',html)
            self.assertIn('Teknisk: krever behandling',html)
            self.assertIn('RECORDED-REASON',html)
