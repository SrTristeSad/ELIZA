import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[2]

class StartupTests(unittest.TestCase):
    def test_diagnostic_and_missing_module_log(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/'Studio teste'
            root.mkdir()
            shutil.copy2(ROOT/'iniciar.py',root/'iniciar.py')
            shutil.copytree(ROOT/'studio',root/'studio')
            r=subprocess.run([sys.executable,str(root/'iniciar.py'),'--diagnostico'],cwd=temp,capture_output=True,text=True,encoding='utf-8',timeout=25,env={**os.environ,'PYTHONUTF8':'1'})
            self.assertEqual(r.returncode,0,r.stderr)
            self.assertIn('Diagnostico OK',r.stdout)
            self.assertIn('Diagnostico OK',(root/'studio-startup.log').read_text(encoding='utf-8'))
            (root/'studio'/'visual'/'server.py').unlink()
            r=subprocess.run([sys.executable,str(root/'iniciar.py'),'--diagnostico'],cwd=temp,capture_output=True,text=True,encoding='utf-8',timeout=25,env={**os.environ,'PYTHONUTF8':'1'})
            self.assertNotEqual(r.returncode,0)
            self.assertIn('Traceback',(root/'studio-startup.log').read_text(encoding='utf-8'))
