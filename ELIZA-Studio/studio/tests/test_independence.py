from pathlib import Path
import json
import unittest

class IndependenceTests(unittest.TestCase):
    def test_seed_is_local_and_frozen(self):
        root=Path(__file__).resolve().parents[2]
        data=json.loads((root/'datasets'/'seed.json').read_text(encoding='utf-8'))
        self.assertEqual({k:len(v) for k,v in data.items()},{'train':269,'validation':34,'test':33})
        self.assertTrue(all(r['reviewed'] for rows in data.values() for r in rows))
