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
        self.assertEqual(rows[0]['prompt'],'Oi!')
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

    def test_whatsapp_free_text_header_and_multiline(self):
        raw='[5/1/26, 3:46:23 PM] Pessoa A: O bilhete ficou azul.\n[5/1/26, 3:47:01 PM] Pessoa B: Que curioso: como aconteceu?\nEla contou mais detalhes.\n[5/1/26, 3:48:00 PM] Pessoa A: <Mídia oculta>'
        text,report=clean_with_report(raw)
        self.assertEqual(text,'O bilhete ficou azul.\n\nQue curioso: como aconteceu?\nEla contou mais detalhes.')
        self.assertEqual(report['cabecalhos_whatsapp_removidos'],3)
        self.assertNotIn('Pessoa A',text)
        self.assertNotIn('3:46',text)

    def test_american_date_and_no_space_after_colon(self):
        raw='[5/31/26, 3:46:23 PM] Pessoa A:Como foi?\n[5/31/26, 3:47:01 PM] Pessoa B: Foi ótimo.'
        rows,_=import_pairs(raw,'Pessoa B','chat-003',True)
        self.assertEqual(rows[0]['prompt'],'Como foi?')
        self.assertEqual(rows[0]['reply'],'Foi ótimo.')

    def test_android_free_text_and_story_colon(self):
        text,report=clean_with_report('31/05/2026 15:46 - Pessoa A: Vamos conversar.\n31/05/2026 15:47 - Pessoa B: Claro!')
        self.assertEqual(text,'Vamos conversar.\n\nClaro!')
        self.assertEqual(report['cabecalhos_whatsapp_removidos'],2)
        text,_=clean_with_report('Maria: Hoje vou ao mercado.')
        self.assertEqual(text,'Maria: Hoje vou ao mercado.')

    def test_flattened_export_with_preamble(self):
        raw='Aviso de criptografia. [5/1/26, 3:46:23 PM] Pessoa A: O jardim ficou bonito. [5/1/26, 3:47:23 PM] Pessoa B: Que bom! [5/1/26, 3:48:23 PM] Pessoa A: <imagem ocultada> [5/1/26, 3:49:23 PM] Pessoa B: <mensagem de voz omitida> [5/1/26, 3:50:23 PM] Pessoa A: <figurinha omitida> [5/1/26, 3:51:23 PM] Pessoa B: Veja: o sol saiu.'
        text,report=clean_with_report(raw)
        self.assertEqual(text,'O jardim ficou bonito.\n\nQue bom!\n\nVeja: o sol saiu.')
        self.assertEqual(report['cabecalhos_whatsapp_removidos'],6)
        self.assertEqual(report['midias_whatsapp_removidas'],3)

    def test_flattened_dialogue(self):
        raw='Aviso inicial. [5/1/26, 3:46:23 PM] Pessoa A: Tudo bem? [5/1/26, 3:47:23 PM] Pessoa B: Sim, tudo certo.'
        rows,_=import_pairs(raw,'Pessoa B','chat-004',True)
        self.assertEqual(rows[0]['prompt'],'Tudo bem?')
        self.assertEqual(rows[0]['reply'],'Sim, tudo certo.')

    def test_flattened_large_regression(self):
        raw='Aviso inicial. '+' '.join('[5/1/26, 3:46:23 PM] Pessoa A: A árvore está florida.' for _ in range(1000))
        text,report=clean_with_report(raw)
        self.assertEqual(report['cabecalhos_whatsapp_removidos'],1000)
        self.assertNotIn('3:46',text)
        self.assertNotIn('Pessoa A',text)
        self.assertIn('A árvore está florida.',text)
