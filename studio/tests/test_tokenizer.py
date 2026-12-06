import unittest
from studio.tokenizacao.bpe import ByteBPE, normalize

class TokenizerTests(unittest.TestCase):
    def setUp(self):
        self.tok=ByteBPE.fit(['Olá, tudo bem?','Tudo bem por aqui.','Olá! Tudo certo.']*4,300)
    def test_roundtrip(self):
        for text in ['Olá, você está bem?', 'palavra nunca vista: coração', 'Ação, café e emoji 😀', 'A_B - 42!','  duas\tpalavras\n']:
            with self.subTest(text=text):
                ids=self.tok.encode(text)
                self.assertNotIn(1,ids)
                self.assertEqual(self.tok.decode(ids),normalize(text))
    def test_determinism(self):
        other=ByteBPE.fit(['Olá, tudo bem?','Tudo bem por aqui.','Olá! Tudo certo.']*4,300)
        self.assertEqual(self.tok.words,other.words)
        self.assertEqual(self.tok.merges,other.merges)
    def test_export_reload(self):
        other=ByteBPE(self.tok.words,self.tok.merges)
        self.assertEqual(other.encode('Olá!'),self.tok.encode('Olá!'))
    def test_merges_compress(self):
        self.assertLess(len(self.tok.encode('tudo bem')),len('tudo bem'.encode()))
    def test_bad_merge(self):
        with self.assertRaises(ValueError):
            ByteBPE(self.tok.words,[[-1,5]]+self.tok.merges[1:])
    def test_unknown_unicode(self):
        self.assertEqual(self.tok.decode(self.tok.encode('漢字')), '漢字')
    def test_invalid_utf8(self):
        with self.assertRaises(UnicodeDecodeError):
            self.tok.decode([5+255])
if __name__=='__main__':unittest.main()
