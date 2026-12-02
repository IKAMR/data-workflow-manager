"""A36: shared presentation of the current repair without changing history."""
from types import SimpleNamespace
import unittest

from app.aftercare_v027_a15 import STATE_KEY
from app.additional_subjobs_v027_a14 import EXTRA_KEY, SIEGFRIED
from app.run_protection_v027_a35 import current_rows, overall_status, operation_tone
from app.workflow_dependencies_v022_a7 import dependency_label
from app.depot_binding_v027_a36 import A250, A260


class A36StatusTests(unittest.TestCase):
    def setUp(self):
        self.state = dict(source_operation=SIEGFRIED, source_completed=True,
                          source_run_id='dwm', evidence_run_id='sf',
                          status='blocked', done=[A250], pending=[A260],
                          error=dependency_label(A260) + ' feilet')
        self.job = SimpleNamespace(status='Ferdig', progress=1.0,
                                   next_operation_index=2, workflow_ids=[A250, A260],
                                   operation_params={STATE_KEY: self.state,
                                       EXTRA_KEY: {'operation_ids': [SIEGFRIED]}})
        self.rows = [(1, 'A250', 'Fullført', A250), (2, 'A260', 'Fullført', A260)]

    def test_a260_failure_does_not_relabel_verified_a140_as_failed(self):
        self.assertEqual(overall_status(self.job), ('Etterkontroll gjenstår (1)', 'warning'))
        rows = current_rows(self.job, self.rows)
        self.assertEqual(rows[0][2], 'Fullført')
        self.assertEqual(operation_tone(rows[1][2]), 'error')
        self.assertEqual(operation_tone(rows[2][2]), 'success')
        self.assertEqual(self.job.next_operation_index, 2)
        self.assertEqual(self.job.progress, 1.0)
        self.assertEqual(self.rows[1][2], 'Fullført')

    def test_old_document_scope_not_green(self):
        self.state.pop('evidence_run_id')
        self.assertEqual(operation_tone(current_rows(self.job, self.rows)[-1][2]), 'warning')

    def test_completed_aftercare_requires_no_pending_or_error(self):
        self.state.update(status='current', pending=[], done=[A250, A260], error='')
        self.assertEqual(overall_status(self.job), ('Etterkontroll oppdatert', 'success'))
        self.state['error'] = 'missing verification'
        self.assertEqual(overall_status(self.job)[1], 'warning')

    def test_running_and_unfinished_parent(self):
        self.state['status'] = 'running'
        self.assertEqual(overall_status(self.job), ('Etterkontroll pågår (1)', 'warning'))
        self.job.next_operation_index = 1
        self.assertEqual(overall_status(self.job), ('', ''))


if __name__ == '__main__':
    unittest.main()
