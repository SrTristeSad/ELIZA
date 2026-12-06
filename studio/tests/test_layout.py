import sys
import unittest
from studio import pipeline, train

class LayoutTests(unittest.TestCase):
    def test_cli_does_not_load_heavy_dependencies(self):
        self.assertNotIn('torch',sys.modules)
        self.assertNotIn('numpy',sys.modules)
