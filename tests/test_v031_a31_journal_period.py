"""QA-05: exact saved journal diagnostics, not a new compliance check."""
import sys
import json
import unittest
from unittest.mock import patch
from app import individual_analysis_v027_a46 as a46
from app import journal_period_v031_a31 as jp
import test_v027_a46_individual_analysis as fixture
from test_v027_a46_individual_analysis import digest
from test_v023_a18_control_coverage import FakeIjson
from noark5_workflow.reporting.qa_control_coverage_v023_a18 import _read_arkade, ControlCoverageError

def ok(**values):
    return {'status':'ok','values':values}

def span(first,last):
    return dict(first=first,last=last)

class JournalPeriodTests(unittest.TestCase):
    def setUp(self):
        self.f=fixture.IndividualAnalysisTests()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)
        self.f.payloads.update({
            'kdrs.i01':ok(journalpost_count=4),
            'kdrs.c16':ok(journalpost_journal_date_per_year={'2018':2},
                _archive_parts=[{'archive_part':{'system_id':'p1'},'values':{'journalpost_journal_date_per_year':{'2018':1}}}]),
            'kdrs.h01':ok(journal_registration_count=2),
            'kdrs.h02':ok(journal_date_per_year={'2018':2}),
            'kdrs.h03':ok(journal_date_range=span('2018-01-01','2018-12-01')),
            'kdrs.h04':ok(screened_journal_registration_count=0),
            'kdrs.h05':ok(journal_registration_count=2),
            'kdrs.h06':ok(journal_date_per_year={'2018':2}),
            'kdrs.h07':ok(journal_date_range=span('2018-01-02','2018-12-01')),
            'kdrs.i02':ok(archive_structure={'source_xml':'arkivstruktur.xml','date_range':span('2018-01-01','2018-12-01')},
                running_journal={'source_xml':'loependeJournal.xml','date_range':span('2018-01-01','2018-12-01')},
                public_journal={'source_xml':'offentligJournal.xml','date_range':span('2018-01-02','2018-12-01')},
                comparison={'status':'mismatch','comparable':True,'all_equal':False}),
            'kdrs.c01':ok(archive_records=[{'created_date':'2018-01-02T13:10:05','closed_date':'2018-12-31'}]),
            'kdrs.c02':ok(archive_part_created_date_range=span('2018-01-01','2018-01-02')),
            'kdrs.c08':ok(folder_created_date_range=span('2018-01-01','2018-12-31'),
                _archive_parts=[{'archive_part':{'system_id':'p1'},'values':{'folder_created_date_range':span('2018-01-03','2018-12-01')}}]),
            'kdrs.c14':ok(archived_date_range=span('2018-02-01','2018-12-01')),
            'kdrs.c25':ok(created_date_range=span('2018-03-01','2018-12-01')),
        })
    def load(self, *, publish=True):
        if publish:self.f.publish()
        return jp.load(a46.bind_context(self.f.snapshot),arkade=False)
    def row(self, model, label):
        return next(r for r in jp.rows(model) if r.label.startswith(label))
    def test_equal_years_not_equal_dates_or_counts(self):
        m=self.load()
        self.assertEqual(self.row(m,'C16/H02/H06').value,'Like daterte årsserier')
        self.assertEqual(self.row(m,'I01/H01/H05').value,'4 / 2 / 2')
        self.assertEqual(self.row(m,'I02 · Rapportert utfall').value,'Rapportert ulikt')
        self.assertNotEqual(self.row(m,'H03').value,self.row(m,'H07').value)
        self.assertEqual(len(self.row(m,'H03').sha),64)
        self.assertEqual(self.row(m,'H04').value,'0')
    def test_missing_invalid_empty_and_unrun(self):
        self.f.payloads['kdrs.h02']=ok(journal_date_per_year={})
        self.f.payloads['kdrs.h03']={'status':'source_missing','missing_sources':['loependeJournal.xml']}
        self.f.payloads['kdrs.h05']={'status':'error','error':'Ugyldig XML','values':{'journal_registration_count':0}}
        del self.f.payloads['kdrs.h06']
        m=self.load()
        self.assertEqual(self.row(m,'H02').value,'0 daterte verdier')
        self.assertIn('Kilde mangler',self.row(m,'H03').status)
        self.assertIn('Ugyldig XML',self.row(m,'H05').detail)
        self.assertEqual(self.row(m,'H05').value,'Ikke dokumentert')
        self.assertIn('Ikke kjørt',self.row(m,'H06').status)
        self.assertEqual(self.row(m,'C16/H02/H06').value,'Ikke dokumentert')
    def test_unequal_years(self):
        self.f.payloads['kdrs.h06']=ok(journal_date_per_year={'2018':1})
        self.assertEqual(self.row(self.load(),'C16/H02/H06').value,'Ulike daterte årsserier')
    def test_tampered_result_cannot_be_used(self):
        self.f.publish()
        self.f.put(self.f.run+'/results/kdrs_h01.json',{'test_id':'kdrs.h01','status':'ok','values':{'journal_registration_count':99}})
        m=self.load(publish=False)
        self.assertEqual(self.row(m,'H01').status,'Ikke verifisert')
        self.assertIn('SHA-256',self.row(m,'H01').detail)
        self.assertEqual(self.row(m,'H05').value,'2')
    def test_scope_has_no_whole_fallback(self):
        m=self.load()
        self.assertEqual(jp.rows(m,'p1')[0].value,'1 daterte verdier')
        self.assertEqual(jp.rows(m,'p2')[0].value,'Ikke dokumentert')
        self.assertEqual(jp.rows(m,'p1')[-1].value,'Ikke fordelt')
        def item(p,label):
            return next(i for i in jp.date_items(m,p,'2018-01-02','2018-12-31') if i['label'].startswith(label))
        self.assertEqual(item('','Arkiv 1 – opprettet')['first'],'2018-01-02')
        self.assertEqual(item('','Mapper – opprettet')['status'],'Dato utenfor oppgitt spenn (beskrivende)')
        self.assertEqual(item('p1','Mapper – opprettet')['first'],'2018-01-03')
        self.assertIsNone(item('p2','Mapper – opprettet')['first'])
    def test_empty_exact_dates_and_bad_dates_distinct(self):
        self.f.payloads['kdrs.h03']=ok(journal_date_range=span(None,None))
        self.f.payloads['kdrs.h07']=ok(journal_date_range=span('2018-02-31','2018-12-01'))
        m=self.load()
        self.assertEqual(self.row(m,'H03').value,'Ingen daterte verdier')
        self.assertIn('Ugyldig',self.row(m,'H07').status)
    def test_journal_xml_outcomes_from_existing_engine(self):
        from noark5_workflow.analysis.xpath_test_engine import run_test
        catalog=json.loads(a46.CATALOG.read_text(encoding='utf-8'))
        h01=next(t for t in catalog['tests'] if t['test_id']=='kdrs.h01')
        h02=next(t for t in catalog['tests'] if t['test_id']=='kdrs.h02')
        root=self.f.work/'synthetic-source'
        root.mkdir()
        p=root/'loependeJournal.xml'
        self.assertEqual(run_test(h01,root)['status'],'source_missing')
        p.write_text('<loependeJournal>',encoding='utf-8')
        self.assertEqual(run_test(h01,root)['status'],'error')
        p.write_text('<loependeJournal/>',encoding='utf-8')
        self.f.payloads['kdrs.h01']=run_test(h01,root)
        self.f.payloads['kdrs.h02']=run_test(h02,root)
        m=self.load()
        self.assertEqual(self.row(m,'H01').value,'0')
        self.assertEqual(self.row(m,'H02').value,'0 daterte verdier')
    def test_both_guided_routes_use_same_diagnostics(self):
        from app.review_context_v031_a15 import context_rows
        m=self.load()
        structure=context_rows({},diagnostics=m)
        findings=context_rows({},diagnostics=m,include_other=False)
        self.assertEqual(findings,jp.rows(m))
        self.assertEqual(structure[:len(findings)],findings)
    def test_arkade_optional_stream_read_and_priority(self):
        origin='a'*64
        messages=[{'message':str(i),'result_type':'Info'} for i in range(30)]+[{'message':'Kunne ikke lese journal','result_type':'Error','location':{'file_name':'journal.xml'}}]
        doc={'format_version':2,'source_system':'Arkade 5','source':{'sha256':origin},
             'tests':[{'results':messages,'test_id':'N5.59','source_status':'error','number_of_errors':1},
                      {'test_id':'N5.60','source_status':'ok','number_of_errors':0}]}
        p=self.f.put('normalized.json',doc)
        with patch.dict(sys.modules,{'ijson':FakeIjson}):
            base=_read_arkade(p,expected_sha256=digest(p),expected_original_sha256=origin)
            ext=_read_arkade(p,expected_sha256=digest(p),expected_original_sha256=origin,journal_details=True)
            self.assertNotIn('journal_tests',base)
            t=ext['journal_tests']['N5.59']
            self.assertEqual(t['message_count'],31)
            self.assertEqual(len(t['messages']),25)
            self.assertEqual(t['messages'][0]['message'],'Kunne ikke lese journal')
            with self.assertRaises(ControlCoverageError):
                _read_arkade(p,expected_sha256='b'*64,expected_original_sha256=origin,journal_details=True)
        m=self.load()
        m['arkade']={'available':True,'source':'normalized.json','sha':digest(p),'tests':ext['journal_tests']}
        self.assertIn('Kunne ikke lese journal',self.row(m,'N5.59').detail)
        self.assertEqual(self.row(m,'N5.60').value,'0 rapporterte feil')
        m['arkade']['tests']['N5.59']['occurrences']=2
        self.assertEqual(self.row(m,'N5.59').value,'Ikke dokumentert')
