import json
import tempfile
import unittest
from pathlib import Path
from translate_corpus import read_pairs, translate_rows, write_new

ROW={'id':'a','group':'g','source':'bst','mode':'normal','category':'dia','prompt':'Good morning!','reply':'Hello!','reviewed':True}

class TranslationTest(unittest.TestCase):
    def test_preserve(self):
        result=translate_rows([ROW],lambda _:['Bom dia!','Ola!'])[0]
        self.assertEqual(result['original'],{'prompt':ROW['prompt'],'reply':ROW['reply']})
        self.assertEqual(result['source'],'bst')
        self.assertEqual(result['group'],'g')
        self.assertFalse(result['reviewed'])
        self.assertEqual(result['language'],'pt-BR')
    def test_batch(self):
        calls=[]
        def backend(items):
            calls.append(len(items));return ['traduzido']*len(items)
        translate_rows([ROW]*5,backend,2)
        self.assertEqual(calls,[4,4,2])
    def test_flags(self):
        r=translate_rows([ROW],lambda _:[ROW['prompt'],'a'*1001])[0]
        self.assertEqual(set(r['translation_flags']),{'unchanged_text','above_corpus_limit'})
    def test_incomplete(self):
        with self.assertRaises(ValueError):translate_rows([ROW],lambda _:['ola'])
    def test_empty(self):
        with self.assertRaises(ValueError):translate_rows([ROW],lambda _:['','ola'])
    def test_input(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'input.json';p.write_text(json.dumps([ROW]),encoding='utf-8')
            self.assertEqual(read_pairs(p),[ROW])
            for bad in [{**ROW,'source':'dailydialog'},{**ROW,'language':'pt-BR'},{**ROW,'original':ROW},{**ROW,'prompt':'x'*501}]:
                p.write_text(json.dumps([bad]),encoding='utf-8')
                with self.assertRaises(ValueError):read_pairs(p)
            p.write_text(json.dumps([ROW,ROW]),encoding='utf-8')
            with self.assertRaises(ValueError):read_pairs(p)
    def test_no_overwrite(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'result.json';write_new(p,[ROW]);self.assertEqual(json.loads(p.read_text()),[ROW])
            with self.assertRaises(FileExistsError):write_new(p,[])

if __name__=='__main__':unittest.main()
