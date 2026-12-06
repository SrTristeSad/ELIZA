import tempfile
import unittest
from pathlib import Path
from studio.textos.corpus import document, prepare_documents, validate_bundle, divide, clean_text
from studio.textos.library import Library

def fixture():
    return [document(str(i),'Título '+str(i),'literatura','Obra '+str(i),text,True) for i,text in enumerate([
        'A farinha é misturada com água.\n\nO forno aquece devagar.',
        'O jardim recebe a luz da manhã. As folhas dançam.',
        'A biblioteca guarda muitos livros. A janela está aberta.',
        'Uma viagem começa cedo. A estrada segue pelo campo.'])]

class TextTests(unittest.TestCase):
    def test_clean_and_preserve(self):
        self.assertEqual(clean_text(' Cafe\u0301 \r\n\r\n  O bolo! '),'Café\n\nO bolo!')
        self.assertEqual(clean_text('e-mail a@b.com'),'e-mail [dado pessoal]')
    def test_library_review_and_persistence(self):
        with tempfile.TemporaryDirectory() as root:
            lib=Library(root)
            for d in fixture():lib.add(d)
            with self.assertRaises(ValueError):lib.prepare(300)
            for d in list(lib.data['documents']):lib.edit({**d,'approved':True})
            lib.prepare(300)
            self.assertEqual(Library(root).state()['approved'],4)
            self.assertTrue((Path(root)/'hybrid-output'/lib.data['prepared']['run']/'text-prepared.json').exists())
            with self.assertRaises(ValueError):lib.add(fixture()[0])
    def test_group_split_and_causal_tokens(self):
        docs=fixture()
        docs.append(document('x','Capítulo','literatura',docs[0]['source'],'Uma passagem diferente.',True))
        split=divide(docs)
        keys={d['id']:k for k,rows in split.items() for d in rows}
        self.assertEqual(keys['0'],keys['x'])
        b=prepare_documents(docs,300);v=validate_bundle(b)
        self.assertGreaterEqual(len(v.words),261)
        self.assertTrue(all(2<=len(r['ids'])<=129 for rows in b['splits'].values() for r in rows))
    def test_long_document_window(self):
        docs=fixture()
        docs[0]=document('0','Longo','literatura','Obra 0','palavra '*800,True)
        b=prepare_documents(docs,261)
        seq=[r['ids'] for rows in b['splits'].values() for r in rows if r['document']=='0']
        self.assertGreater(len(seq),1)
        self.assertEqual(seq[0][0],2);self.assertEqual(seq[-1][-1],4)
        self.assertTrue(all(a[-1]==c[0] for a,c in zip(seq,seq[1:])))
        validate_bundle(b)
