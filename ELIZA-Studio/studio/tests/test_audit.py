import unittest
from studio.textos.corpus import document,prepare_documents,validate_bundle
from studio.tokenizacao.bpe import ByteBPE

class AuditTests(unittest.TestCase):
    def test_bpe_cache_equivalence(self):
        b=ByteBPE.fit(['uma palavra uma palavra uma palavra'],300)
        first=b.encode('uma palavra');self.assertEqual(first,b.encode('uma palavra'))
        self.assertGreater(b._encode_chunk.cache_info().hits,0)
        self.assertEqual(b.decode(first),'uma palavra')

    def test_reject_old_header(self):
        d=document('doc','Texto','literatura','obra','Uma árvore cresceu.',True)
        bundle=prepare_documents([d],300,allow_train_only=True)
        v=ByteBPE(bundle['vocabulary'],bundle['merges'])
        bundle['splits']['train']=[{'document':'doc','ids':[2]+v.encode('[5/1/26, 3:46:23 PM] Pessoa: Oi')+[4]}]
        with self.assertRaisesRegex(ValueError,'metadados WhatsApp'):validate_bundle(bundle)

    def test_reject_discontinuous_window(self):
        d=document('doc','Texto','literatura','obra','palavra '*500,True)
        b=prepare_documents([d],261,allow_train_only=True)
        b['splits']['train'][1]['ids'][0]=7
        with self.assertRaisesRegex(ValueError,'Janela descontínua'):validate_bundle(b)
