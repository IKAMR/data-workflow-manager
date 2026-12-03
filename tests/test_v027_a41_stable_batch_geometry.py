"""A41: zero-pixel layout reservation under repeated legacy Qt show() ticks."""
from types import SimpleNamespace as N
import unittest
from gui_qt.status_emphasis_v027_a40 import _apply_stable_batch

class Button:
    def __init__(self, text='Fortsett og kjør resterende (1)', visible=False):
        self._visible=visible
        self._size=(16777215, 16777215)
        self._text=text
        self.sizes=[]
    def text(self): return self._text
    def isVisible(self): return self._visible
    def setVisible(self,value): self._visible=value
    def maximumSize(self): return self._size
    def setMaximumSize(self,*args):
        self._size=args if len(args)==2 else args[0]
        self.sizes.append(self._size)
    def maximumWidth(self): return self._size[0]
    def maximumHeight(self): return self._size[1]

class StableBatchTests(unittest.TestCase):
    def make(self):
        button=Button()
        action=Button()
        window=N(v025_a3_basic_button=button,v025_a3_action=action,
                 _worker=None, api=N(running=False))
        return window,button,action
    def test_single_job_legacy_show_cannot_take_visual_space(self):
        w,b,_=self.make()
        _apply_stable_batch(w,[N(job_id='JOB-001')])
        self.assertEqual(b.maximumSize(),(0,0))
        for _ in range(20):
            b.setVisible(True) # simulate late A15 callback on every tick
            self.assertEqual(b.maximumSize(),(0,0))
            _apply_stable_batch(w,[N(job_id='JOB-001')])
            self.assertFalse(b.isVisible())
        self.assertEqual(b.sizes,[(0,0)])
    def test_two_jobs_restore_size_and_continue_batch(self):
        w,b,action=self.make()
        _apply_stable_batch(w,[N()])
        _apply_stable_batch(w,[N(),N()])
        self.assertEqual(b.maximumSize(),(16777215,16777215))
        self.assertTrue(b.isVisible())
        self.assertTrue(action.isVisible())
    def test_zero_eligible_keeps_batch_hidden_with_two_jobs(self):
        w,b,_=self.make()
        b._text='Fortsett og kjør resterende (0)'
        _apply_stable_batch(w,[N(),N()])
        self.assertFalse(b.isVisible())
    def test_no_new_timer_or_runner_changes(self):
        from gui_qt.status_emphasis_v027_a40 import extend_status_v40
        class Fake:
            _a39_basic_status=True
            def _a39_refresh(self): pass
            def _continue_job(self): return 17
        self.assertIs(extend_status_v40(Fake)._continue_job, Fake._continue_job)

if __name__=='__main__': unittest.main()
