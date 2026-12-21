"""Combined workshop increment: deliberate structure selection and independent periods."""
from dataclasses import replace
from types import SimpleNamespace
from unittest import TestCase
from unittest.mock import patch
import test_v031_a19_structure_assessment as fixture
from test_v031_a15_review_context import session
from app import structure_assessment_v031_a19 as m
from app.review_context_v031_a15 import period_comparisons, period_assessment_label
from app.extraction_home_v031_a5 import part_period_label
from noark5_workflow.analysis.depot_annotations import load_depot_annotations
from noark5_workflow.reporting.report_context_v031_a25 import _period_status, summary_html
from noark5_workflow.reporting.qa_complete_report_v023_a13 import _section_for_parts


class Structure(TestCase):
    def setUp(self):
        self.f = fixture.StructureAssessment()
        self.f.setUp()
        self.addCleanup(self.f.doCleanups)

    def test_explicit_level_only_and_selected_count(self):
        f=self.f
        level, targets=m.targets(f.session,'',4,f.rows)
        candidates=m.no_remark_candidates(level,targets,f.rows,{})
        self.assertEqual(len(candidates),2)
        m.save_no_remarks(f.session,'',4,f.rows,[level['id']],f.user)
        self.assertEqual(m.progress(level,targets,m.history(f.session)),(3,1,0))
        key=targets[m.signature(f.head)]['id']
        results=m.save_no_remarks(f.session,'',4,f.rows,[key],f.user)
        self.assertEqual(results[0]['assessment']['status'],m.NO_REMARK)
        self.assertEqual(results[0]['text'],m.NO_REMARK_TEXT)
        self.assertEqual(m.progress(level,targets,m.history(f.session)),(3,2,0))
        self.assertEqual(m.progress(*m.targets(f.session,'part-a',4,f.rows),m.history(f.session)),(3,0,0))

    def test_stale_and_ineligible_never_partially_saved(self):
        f=self.f
        level,targets=m.targets(f.session,'',4,f.rows)
        key=targets[m.signature(f.head)]['id']
        m.save(f.session,'',4,f.rows,f.head,'requires_clarification','Open',f.user)
        with self.assertRaises(ValueError):
            m.save_no_remarks(f.session,'',4,f.rows,[level['id'],key],f.user)
        with self.assertRaises(ValueError):
            m.save(f.session,'',4,f.rows,f.row,m.NO_REMARK,'',f.user)
        self.assertEqual(len(load_depot_annotations(f.report)['annotations']),1)
        for row in (replace(f.head, category='ERROR'),replace(f.head,status='Ikke dokumentert'),
                    replace(f.head,value='Ikke dokumentert'),replace(f.head,group='KS-funn')):
            self.assertFalse(m.no_remark_basis(row))

    def test_atomic_batch_and_source_integrity(self):
        f=self.f
        level,targets=m.targets(f.session,'',4,f.rows)
        keys=[level['id'],targets[m.signature(f.head)]['id']]
        with patch('noark5_workflow.analysis.depot_annotations.os.replace',side_effect=OSError('disk')):
            with self.assertRaises(OSError):
                m.save_no_remarks(f.session,'',4,f.rows,keys,f.user)
        self.assertEqual(load_depot_annotations(f.report)['annotations'],[])
        self.assertEqual(len(m.save_no_remarks(f.session,'',4,f.rows,keys,f.user)),2)


class Period(TestCase):
    def test_dates_and_assessed_years_stay_distinct(self):
        s=session()
        ident=s.snapshot.report['archive_parts'][0]['archive_part']
        ident.update(created_date='2001-12-30',closed_date='2024-01-01',status='Avsluttet periode')
        item=dict(id='period:x',family='Periodevurdering',scope_id='part:x',blocked='',
                  status='Periode faglig godkjent',status_code='godkjent',evidence={'selected_years':[2002,2003]})
        s.assessment_status={'extract':{'period_assessment':None},'part:x':{'period_assessment':item}}
        root,x,y=period_comparisons(s)
        self.assertIsNone(root['created'])
        self.assertEqual(x['created'],'2001-12-30')
        self.assertEqual(x['closed'],'2024-01-01')
        self.assertEqual(x['archive_part_status'],'Avsluttet periode')
        self.assertEqual(x['first'],'2002')
        self.assertIn('vurderte år: 2002 – 2003',period_assessment_label(x))
        self.assertEqual(period_assessment_label(root),'Ikke registrert')
        self.assertEqual(period_assessment_label(y),'Ikke verifisert')
        self.assertEqual(part_period_label({'assessment_status':s.assessment_status},{'id':'x'}),period_assessment_label(x))
        cat=SimpleNamespace(rows=[item],report_model=s.snapshot.report)
        self.assertIn('ikke valgt',_period_status(cat,set(),'part:x'))
        self.assertIn('2002 – 2003',_period_status(cat,{'period:x'},'part:x'))
        self.assertIn('OpprettetDato',summary_html(cat,[item],sections={'parts'}))
        self.assertNotIn('vurderte år: 2002 – 2003',summary_html(cat,[],sections={'parts'}))
        item['blocked']='endret'
        self.assertEqual(period_assessment_label(x),'Ikke verifisert')
        self.assertNotIn('2002 – 2003',_period_status(cat,{'period:x'},'part:x'))
        html=_section_for_parts({'archive_parts':[{'created_date':'2001-12-30','closed_date':'2024-01-01'}]})
        self.assertIn('OpprettetDato',html)
        self.assertIn('2024-01-01',html)
