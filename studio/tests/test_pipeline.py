import json
from pathlib import Path
import tempfile
import unittest
from studio.limpeza.cleaner import clean
from studio.divisao.splitter import split_rows, check_split
from studio.tokenizacao.prepared import tokenize_split, load_prepared
from studio.shared.io import write_json, sha
from studio.importacao.reader import read_rows

def row(i,p,a,**kw):
    return dict(id=str(i),source='test',group=str(i),mode='normal',category='social',prompt=p,reply=a,reviewed=True,**kw)

class PipelineTests(unittest.TestCase):
    def fixture(self):
        return [row(i,'Pergunta '+str(i),'Resposta '+str(i)) for i in range(1,21)]
    def test_clean_unicode_and_whitespace(self):
        good,pending,report=clean([row(1,'  Cafe\u0301\tbom! ',' Tudo bem? ')])
        self.assertEqual(good[0]['prompt'],'Café bom!')
        self.assertEqual(good[0]['reply'],'Tudo bem?')
        self.assertEqual(report['approved'],1)
    def test_reject_and_pending(self):
        rows=[row(1,'Oi','Olá'),row(2,'E-mail a@b.com','Oi'),row(3,'<b>Olá</b>','Oi'),row(4,'Oi\u200b','Ok')]
        rows.append({**row(5,'Tudo bem?','Tudo!'),'reviewed':False})
        good,pending,report=clean(rows)
        self.assertEqual((len(good),len(pending),report['rejected']),(1,1,3))
        self.assertNotIn('a@b.com',json.dumps(report))
        with self.assertRaises(ValueError):split_rows(good+pending)
    def test_duplicates_preserve_group_links(self):
        rows=[row(1,'Oi!','Olá.'),row(2,'oi','ola'),row(3,'Bom dia','Bom dia')]
        good,_,report=clean(rows)
        self.assertEqual(report['reasons']['par_duplicado'],1)
        self.assertEqual(good[0]['related_groups'],[['test','1'],['test','2']])
    def test_split_deterministic_and_no_leakage(self):
        rows=self.fixture()+[row(21,'Pergunta 1','Outra resposta')]
        good,_,_=clean(rows);data=split_rows(good)
        self.assertEqual(data,split_rows(good));check_split(data)
        owner={r['id']:k for k,v in data.items() for r in v}
        self.assertEqual(owner['1'],owner['21'])
        self.assertEqual(sum(map(len,data.values())),21)
    def test_train_only_bpe_and_roundtrip(self):
        data=split_rows(clean(self.fixture())[0])
        from studio.tokenizacao.bpe import ByteBPE
        expected=ByteBPE.fit((r[f] for r in data['train'] for f in ('prompt','reply')),300,2)
        b=tokenize_split(data,'hash',300,2)
        self.assertEqual(b['merges'],expected.merges)
        self.assertTrue(all(1 not in r[f] for rows in b['splits'].values() for r in rows for f in ('prompt','reply')))
    def test_load_and_integrity(self):
        data=split_rows(clean(self.fixture())[0])
        with tempfile.TemporaryDirectory() as d:
            s=Path(d)/'split.json';p=Path(d)/'tokens.json';write_json(s,data)
            b=tokenize_split(data,sha(s));write_json(p,b)
            tok=load_prepared(p,s,data);r=data['test'][0]
            self.assertEqual(tok.encode(r['prompt']),b['splits']['test'][0]['prompt'])
            with self.assertRaises(FileExistsError):write_json(p,b)
            bad=Path(d)/'bad.json';b['split_sha256']='bad';write_json(bad,b)
            with self.assertRaises(ValueError):load_prepared(bad,s,data)
    def test_tsv_requires_review(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'input.tsv';p.write_text('Oi\tOlá!\n',encoding='utf-8')
            with self.assertRaises(ValueError):read_rows(p)
            good,pending,_=clean(read_rows(p,'manual'))
            self.assertEqual(len(good),0);self.assertEqual(len(pending),1)
    def test_long_tokens_fail_not_truncate(self):
        data=split_rows(clean(self.fixture())[0])
        data['test'][0]['reply']='x'*300
        with self.assertRaises(ValueError):tokenize_split(data,'hash',261)

if __name__=='__main__':unittest.main()
