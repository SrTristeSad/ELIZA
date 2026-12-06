import unittest
import json
import tempfile
from pathlib import Path
from studio.limpeza.neural import predict, discard_reason,load_model
from studio.limpeza.privacy import mask_text
from studio.textos.corpus import clean_with_report
from studio.textos.library import Library

class NeuralPreparationTests(unittest.TestCase):
    def test_weights_and_predictions(self):
        m=load_model()
        self.assertEqual(m['parameters'],9315)
        p=predict('Minha senha do aplicativo é segredo exemplo.')
        self.assertAlmostEqual(sum(p.values()),1)
        self.assertGreater(p['private'],.9)
        self.assertEqual(discard_reason('Minha senha do aplicativo é segredo exemplo.'),'privacidade_neural')
        self.assertIsNone(discard_reason('O personagem leu o anúncio em voz alta.'))
    def test_no_markers_or_sensitive_values(self):
        text,n=mask_text('Contato: teste@example.invalid. Telefone: 11999999999. [dado pessoal] [link] [pessoa]')
        self.assertGreaterEqual(n,5)
        for private in ('teste@example.invalid','11999999999','[dado pessoal]','[link]','[pessoa]'):
            self.assertNotIn(private,text)
    def test_real_pipeline(self):
        text,r=clean_with_report('A chuva caiu durante a noite.\nMinha senha do aplicativo é segredo exemplo.\nO personagem leu o anúncio em voz alta.')
        self.assertIn('A chuva caiu',text)
        self.assertIn('O personagem',text)
        self.assertNotIn('segredo exemplo',text)
        self.assertEqual(r['privacidade_neural'],1)
        with tempfile.TemporaryDirectory() as d:
            lib=Library(d)
            lib.add(dict(title='Texto',source='obra',category='literatura',text='A chuva caiu durante a noite.\nMinha senha do aplicativo é segredo exemplo.'))
            lib.prepare(300,automatic=True)
            self.assertNotIn('segredo exemplo',str(lib.data))
