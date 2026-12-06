import tempfile
import unittest
from pathlib import Path
from studio.textos.library import Library
from studio.textos.corpus import clean_with_report,validate_bundle
from studio.visual.workspace import Workspace
from studio.shared.io import read_json
from studio.tokenizacao.prepared import load_prepared
from studio.divisao.splitter import check_split

class AutomaticTests(unittest.TestCase):
    def test_mask_and_one_document(self):
        with tempfile.TemporaryDirectory() as d:
            lib=Library(d)
            lib.add(dict(title='Receita',category='culinária',source='caderno',text='2 ovos. E-mail: teste@example.com. Telefone: 11999999999.'))
            self.assertNotIn('teste@example.com',lib.data['documents'][0]['text'])
            self.assertNotIn('11999999999',lib.data['documents'][0]['text'])
            self.assertIn('2 ovos',lib.data['documents'][0]['text'])
            lib.prepare(300,automatic=True)
            info=lib.state()['prepared']
            self.assertEqual(info['evaluation'],'train-only')
            self.assertEqual(info['statistics']['test']['tokens'],0)
            validate_bundle(read_json(Path(d)/'hybrid-output'/info['run']/'text-prepared.json'))
    def test_single_conversation(self):
        with tempfile.TemporaryDirectory() as d:
            w=Workspace(d)
            w.import_text('Oi!','single','local','Tudo bem?')
            info=w.prepare(300,automatic=True)
            self.assertEqual(info['evaluation'],'train-only')
            folder=Path(d)/'hybrid-output'/info['run']
            data=read_json(folder/'split.json')
            check_split(data,True)
            load_prepared(folder/'prepared.json',folder/'split.json',data,True)
            with self.assertRaises(ValueError):check_split(data)
    def test_mask_dialogue(self):
        with tempfile.TemporaryDirectory() as d:
            w=Workspace(d)
            w.import_text('Meu e-mail é teste@example.com','single','local','Qual o contato?')
            self.assertEqual(w.state()['pending'],1)
            self.assertNotIn('teste@example.com',str(w.data))
