from unittest import TestCase
from unittest.mock import patch
from local_worker import Worker
import subprocess,sys

class WorkerLifecycle(TestCase):
    def test_reuse_expire_restart(self):
        launch=subprocess.Popen
        def start(args,**kwargs):
            script="import sys,json\nfor line in sys.stdin:\n print(line.strip(),flush=True)"
            return launch([sys.executable,'-u','-c',script],**kwargs)
        worker=Worker('stub',idle=10)
        try:
            with patch('local_worker.subprocess.Popen',side_effect=start):
                self.assertEqual(worker.request(sys.executable,key='a'),{'key':'a'})
                proc=worker.proc
                self.assertEqual(worker.request(sys.executable,key='b'),{'key':'b'})
                self.assertIs(worker.proc,proc)
                proc.kill()
                proc.wait(timeout=3)
                worker.idle=.1
                self.assertEqual(worker.request(sys.executable,key='c'),{'key':'c'})
                self.assertIsNot(worker.proc,proc)
                worker.timer.join(timeout=5)
                self.assertIsNone(worker.proc)
        finally:worker.close()
