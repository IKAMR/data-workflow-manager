"""Read-only thematic dashboard and independent content/layout/scope."""
import unittest
from importlib.util import find_spec
from unittest.mock import patch
from types import SimpleNamespace
from app import extraction_dashboard_v031_a35 as d
from app.extraction_home_v031_a5 import project
from test_v031_a5_extraction_home import snapshot

class DashboardTests(unittest.TestCase):
    def test_layout_content_independent(self):
        chosen=d.normalize_panels(['journal','structure','bogus','journal','years'])
        self.assertEqual(chosen,('structure','years','journal'))
        self.assertEqual(d.visible_panels(chosen,'parts'),chosen)
        self.assertEqual(d.visible_panels(chosen,'tables'),('structure','journal'))
        self.assertEqual(d.visible_panels(chosen,'tables','years'),('years',))
        self.assertEqual(d.normalize_panels([]),d.DEFAULT)
        self.assertEqual(d.extra_rows(d.EXTRAS), (('formats','journal'),('cases','screening'),('disposal','quality'),('writeoff','values'),('assessments',)))
        self.assertEqual(len(d.extra_rows(d.EXTRAS,True)),9)

    def test_missing_not_zero_and_bounded_distribution(self):
        self.assertEqual(d.distribution_rows('X',None),[('X','Ikke dokumentert',None)])
        self.assertEqual(d.distribution_rows('X',{}),[('X','Ingen registrerte verdier',0)])
        self.assertEqual(d.distribution_rows('X',{'a':False})[0][2],None)
        rows=d.distribution_rows('X',{str(i):1 for i in range(100)})
        self.assertEqual(len(rows),31)
        self.assertEqual(sum(r[2] for r in rows),100)

    def test_exact_bound_values_and_no_scope_fallback(self):
        payload={'values':{'journalpost_type_counts':{'I':12},
            '_archive_parts':[{'archive_part':{'system_id':'p1'},'values':{'journalpost_type_counts':{'I':0}}},
                              {'archive_part':{'system_id':'p2'},'values':{'journalpost_type_counts':{'I':3}}},
                              {'archive_part':{'system_id':'p2'},'values':None}]}}
        seen=[]
        def read(ctx,tid,**kw):
            seen.append(tid)
            return (payload,True,'path','hash') if tid=='kdrs.c15' else (None,False,'','')
        m=project(snapshot(),'5.0')
        with patch('app.individual_analysis_v027_a46.read_bound_test',side_effect=read):
            m['dashboard_metrics']=d.read_metrics(SimpleNamespace(),m['parts'])
        self.assertEqual(len(seen),len(set(seen)))
        self.assertIn(('Journalposter – type','I',12),d.panel_rows(m,'journal'))
        self.assertIn(('Journalposter – type','I',0),d.panel_rows(m,'journal',0))
        self.assertIn(('Journalposter – type','Ikke dokumentert',None),d.panel_rows(m,'journal',1))
        self.assertEqual(d.panel_rows(m,'journal',99)[0][0],'Omfang')
        self.assertEqual(m['parts'][0]['journalposts'],None)
        self.assertIn(('Arkivstruktur','Mapper',0),d.panel_rows(m,'cases'))
        self.assertIn(('Arkivstruktur','Mapper',None),d.panel_rows(m,'cases',0))
        m['parts'][0]['id']=''
        self.assertEqual(d.panel_rows(m,'cases',0)[0][0],'Omfang')

    def test_pronom_only_whole_inventory(self):
        m=project(snapshot(),'5.0')
        m['format_rows']=d.inventory_rows({'files':4,'scope':'DOKUMENTER','groups':[{'puid':'fmt/1','count':4,'format':'Demo'}]})
        self.assertIn(('Siegfried PRONOM','fmt/1 · Demo',4),d.panel_rows(m,'formats'))
        self.assertNotIn(('Siegfried PRONOM','fmt/1 · Demo',4),d.panel_rows(m,'formats',0))
        self.assertIn('Arkivdelfordeling',d.panel_rows(m,'formats',0)[0][1])

    def test_all_standard_fields_and_extra_metrics(self):
        self.assertEqual(len(d.STANDARD_FIELDS),17)
        self.assertEqual(len({m for m,_,_ in d.STANDARD_FIELDS}),17)
        self.assertEqual(sum(k is not None for _,_,k in d.STANDARD_FIELDS),15)
        m=project(snapshot(),'5.0')
        m['dashboard_metrics']={'':{'writeoff_method':[('Avskrivningsmåte','Besvart med brev',5)],
                                      'grading':[('Gradering (v5.0)','A',2)]}}
        rows=d.panel_rows(m,'values')
        self.assertIn(('M619 · Avskrivningsmåte','Besvart med brev',5),rows)
        self.assertIn(('M056 · Presedensstatus','Ingen lagret verdifordeling',None),rows)
        self.assertIn(('M508 · Elektronisk signatur verifisert','Ingen lagret verdifordeling',None),rows)
        self.assertIn(('M506 · Gradering','A',2),rows)
        self.assertIn(('Avskrivningsmåte','Besvart med brev',5),d.panel_rows(m,'writeoff'))
        self.assertIn(('M619 · Avskrivningsmåte','Ingen lagret verdifordeling',None),d.panel_rows(m,'values',0))
        m['version']='4.0'
        self.assertIn(('M506 · Gradering','Ingen lagret verdifordeling',None),d.panel_rows(m,'values'))

    def test_chart_group_scale_and_reference_colors(self):
        rows=[('M619 · Avskrivningsmåte','Besvart med brev',5),
              ('M619 · Avskrivningsmåte','Besvart i telefon',2),('Annen måling','A',200)]
        vals=d.chart_rows(rows,'4.0')
        self.assertEqual([r[3] for r in vals],[5,5,200])
        self.assertEqual(vals[0][-1],'standard')
        self.assertEqual(vals[1][-1],'semantic')
        self.assertEqual(d.value_state(rows[0][0],rows[0][1],5,'5.0'),'semantic')
        self.assertEqual(d.value_state(rows[0][0],'Ukjent verdi',5,'4.0'),'additional')
        self.assertEqual(d.value_state(rows[0][0],'Ukjent verdi',None,'4.0'),'unknown')
        self.assertEqual(d.normalize_mode('bad'),'combined')

    def test_auto_chart_geometry_and_override(self):
        self.assertEqual(d.chart_orientation(1000,200),'vertical')
        self.assertEqual(d.chart_orientation(300,700),'horizontal')
        self.assertEqual(d.chart_orientation(1000,200,'horizontal'),'horizontal')
        self.assertEqual(d.chart_orientation(300,700,'vertical'),'vertical')

    def test_independent_chart_groups_and_archive_parts(self):
        groups=d.chart_groups([('Siegfried PRONOM','fmt/1 · Demo',12),
            ('Siegfried PRONOM','fmt/2 · Other',0),('X','Missing',None),
            ('Status','Kontrollutfall','Avvik')],'5.0')
        self.assertEqual([g for g,_ in groups],['Siegfried PRONOM','X','Status'])
        self.assertEqual(groups[0][1][0][0],'fmt/1')
        self.assertEqual(groups[0][1][0][1][0][:2],('fmt/1 · Demo',12))
        self.assertIsNone(groups[1][1][0][1][0][1])
        self.assertEqual(groups[2][1][0][1][0][1],'Avvik')
        parts=[{'title':'A','folders':0,'registrations':2,'descriptions':None,'objects':4}]
        bar=d.archive_part_groups(parts,[0])[0][1][0]
        self.assertEqual([seg[1] for seg in bar[1]],[0,2,None,4])
        self.assertEqual(bar[2],0)

    def test_puid_stack_only_reconciled(self):
        inv={'files':10,'groups':[{'puid':'fmt/1','count':3},{'puid':'fmt/1','count':2},
            {'puid':'fmt/2','count':4},{'puid':'','count':1}]}
        self.assertEqual(d.puid_segments(inv,1),[('fmt/1',5),('Øvrige PUID',5)])
        self.assertEqual(sum(n for _,n in d.puid_segments(inv)),10)
        self.assertEqual(d.puid_segments({**inv,'files':11}),[])
        self.assertEqual(d.puid_segments(None),[])

    @unittest.skipUnless(find_spec('PySide6'),'PySide6 ikke installert')
    def test_qt_dynamic_content_and_scope(self):
        import os,tempfile
        os.environ.setdefault('QT_QPA_PLATFORM','offscreen')
        from PySide6.QtCore import QSettings
        from PySide6.QtWidgets import QApplication
        from gui_qt.extraction_home_v031_a5 import ExtractionHomePanel
        from gui_qt.analysis_overview_v030_a22 import selected
        app=QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as tmp:
            prefs=QSettings(tmp+'/local.ini',QSettings.Format.IniFormat)
            prefs.setValue('qt/extraction_layout/a35r02/mode/assessments','chart')
            with patch('gui_qt.extraction_home_v031_a5.QSettings',return_value=prefs):
                panel=ExtractionHomePanel()
                panel.resize(1800,900);panel.show()
                m=project(snapshot(),'5.0')
                panel._show_model(m);app.processEvents()
                panel.content_buttons['assessments'].click()
                self.assertEqual(panel._panel_modes['assessments'],'table')
                self.assertFalse(panel.extra_tables['assessments'].isHidden())
                panel.global_modes['chart'].click()
                self.assertEqual(panel._panel_modes['assessments'],'table')
                picker=panel.metric_choices['assessments']
                picker.setCurrentIndex(picker.findData('KS-funn'))
                panel._view_buttons['assessments']['chart'].click()
                self.assertTrue(panel._charts['assessments'].isHidden())
                self.assertTrue(panel.extra_tables['assessments'].isHidden())
                self.assertFalse(panel._panel_notes['assessments'].isHidden())
                self.assertIn('KS-status ikke verifisert',panel._panel_notes['assessments'].text())
                panel._view_buttons['assessments']['table'].click()
                self.assertFalse(panel.extra_tables['assessments'].isHidden())
                panel.content_buttons['assessments'].click()
                panel.content_buttons['journal'].click()
                self.assertFalse(panel.extra_boxes['journal'].isHidden())
                panel.global_modes['table'].click()
                self.assertFalse(panel._bar_delegates['journal'].enabled)
                self.assertTrue(panel.annual_chart.isHidden())
                panel._view_buttons['journal']['chart'].click()
                self.assertFalse(panel._bar_delegates['journal'].enabled)
                self.assertTrue(panel.extra_tables['journal'].isHidden())
                self.assertFalse(panel._charts['journal'].isHidden())
                for mode in ('vertical','horizontal','auto'):
                    panel._orientation_buttons['journal'].click()
                    app.processEvents()
                    self.assertEqual(panel._charts['journal'].preference,mode)
                    if mode!='auto':self.assertEqual(panel._charts['journal'].orientation,mode)
                self.assertEqual(prefs.value('qt/extraction_layout/a35r03/orientation/journal'),'auto')
                panel.global_modes['combined'].click()
                self.assertFalse(panel.extra_tables['journal'].isColumnHidden(0))
                self.assertFalse(panel.annual_chart.isHidden())
                self.assertFalse(panel.annual_table.isHidden())
                panel.content_buttons['parts'].click()
                self.assertTrue(panel.parts_box.isHidden())
                panel.scope_choice.setCurrentIndex(2)
                self.assertEqual(selected(panel.parts),1)
                self.assertTrue(panel.extra_boxes['journal'].title().endswith('B'))
                panel.layout_buttons['years'].click()
                self.assertEqual(selected(panel.parts),1)
                self.assertFalse(panel.extra_boxes['journal'].isHidden())
                panel.focus_choice.setCurrentIndex(panel.focus_choice.findData('journal'))
                self.assertTrue(panel.outer_split.isHidden())
                panel.scope_choice.setCurrentIndex(0)
                self.assertIsNone(selected(panel.parts))
                self.assertEqual(panel.extra_boxes['journal'].title(),'Journalposter')
                self.assertIn('journal',prefs.value('qt/extraction_layout/a35/panels'))
                panel._reset();self.assertEqual(panel.extra_tables['journal'].rowCount(),0)
                panel.close()
