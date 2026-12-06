import tempfile
import unittest
from studio.textos.corpus import clean_with_report
from studio.importacao.whatsapp import import_pairs
from studio.visual.workspace import Workspace

CHAT="""12/05/2025 10:00 - As mensagens e as chamadas são protegidas.
12/05/2025 10:01 - Ana: Oi, Bruno!
12/05/2025 10:02 - Bruno: Tudo bem?
12/05/2025 10:03 - Bruno: Como foi seu dia?
12/05/2025 10:04 - Ana: Veja https://example.com
12/05/2025 10:05 - Bruno: Certo.
12/05/2025 10:06 - Ana: Você gosta de livros?
12/05/2025 10:07 - Bruno: Gosto de ficção.
12/05/2025 10:08 - Ana: <Mídia oculta>
12/05/2025 10:09 - Bruno: Olha só.
12/05/2025 10:10 - Ana: Meu telefone é 11999999999.
12/05/2025 10:11 - Bruno: Entendi.
12/05/2025 10:12 - Ana: Até amanhã.
12/05/2025 15:20 - Bruno: Até logo!
"""

class CleanupWhatsAppTests(unittest.TestCase):
    def test_clean_preserves_story(self):
        p='O personagem chegou à cidade antes do anoitecer.'
        raw='Publicidade\n<p>'+p+'</p>\n\n'+p+'\n\nPágina 4 de 10\nhttps://example.com\n\nEla disse: não quero ir.\n\n2 ovos'
        text,r=clean_with_report(raw)
        self.assertEqual(text.count(p),1)
        self.assertIn('Ela disse: não quero ir.',text)
        self.assertIn('2 ovos',text)
        self.assertNotIn('Publicidade',text)
        self.assertEqual(r['paragrafos_duplicados'],1)
        self.assertEqual(r['links_isolados'],1)
    def test_android_roles_privacy_and_gaps(self):
        rows,report=import_pairs(CHAT,'Bruno','chat-001',True)
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0]['prompt'],'Oi, [pessoa]!')
        self.assertIn('Como foi seu dia?',rows[0]['reply'])
        self.assertTrue(all(not r['reviewed'] for r in rows))
        self.assertEqual(len({r['group'] for r in rows}),1)
        self.assertNotIn('11999999999',str(rows))
        self.assertNotIn('Bruno',str(rows))
        self.assertEqual(report['pares_extraidos'],2)
    def test_ios_and_workspace(self):
        raw='[12/05/2025, 10:01:00] Ana: Oi\n[12/05/2025, 10:02:00] Bruno: Olá!\n'
        with tempfile.TemporaryDirectory() as d:
            w=Workspace(d)
            w.import_whatsapp(dict(text=raw,speaker='Bruno',source='chat-002',confirmed=True))
            self.assertEqual(w.state()['pending'],1)
            self.assertEqual(w.state()['report']['whatsapp']['pares_extraidos'],1)
        with self.assertRaises(ValueError):import_pairs(raw,'Bruno','chat-002',False)
        with self.assertRaises(ValueError):import_pairs(raw+'[12/05/2025, 10:03:00] Carlos: Oi','Bruno','chat-002',True)
