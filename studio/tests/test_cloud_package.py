import tempfile
from pathlib import Path
import unittest
from studio.limpeza.cleaner import clean
from studio.divisao.splitter import split_rows
from studio.tokenizacao.prepared import tokenize_split
from studio.shared.io import sha, write_json
from studio.exportacao.cloud_package import origin,prepare,verify

class CloudPackageTests(unittest.TestCase):
    def test_prepare_verify_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);commit='a'*40;run='123'
            rows=[dict(id=str(i),group=str(i),source='test',category='social',mode='normal',reviewed=True,prompt=f'Pergunta {i}',reply=f'Resposta {i}') for i in range(1,21)]
            good,_,report=clean(rows)
            write_json(root/'clean'/'cleaned.json',good);write_json(root/'clean'/'clean-report.json',report)
            split=split_rows(good);write_json(root/'split.json',split)
            write_json(root/'prepared.json',tokenize_split(split,sha(root/'split.json'),300))
            prepare(root,commit,run)
            meta=dict(id=int(run),head_sha=commit,status='completed',conclusion='success',head_branch='main',path='.github/workflows/prepare-studio.yml',repository={'full_name':'SrTristeSad/ELIZA'},head_repository={'full_name':'SrTristeSad/ELIZA'},event='push')
            write_json(root/'origin.json',meta)
            origin(root/'origin.json','SrTristeSad/ELIZA',run)
            verify(root/'package',root/'origin.json')
            with self.assertRaises(ValueError):origin(root/'origin.json','other/repo',run)
            with (root/'package'/'prepared.json').open('a',encoding='utf-8') as f:f.write(' ')
            with self.assertRaises(ValueError):verify(root/'package',root/'origin.json')
