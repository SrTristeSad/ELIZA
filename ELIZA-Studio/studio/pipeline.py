"""CLI leve de preparação: importar, limpar, dividir e tokenizar."""
import argparse
import json
from pathlib import Path
import sys
from studio.shared.io import read_json, write_json, sha
from studio.importacao.reader import read_rows
from studio.limpeza.cleaner import clean
from studio.divisao.splitter import split_rows
from studio.tokenizacao.prepared import tokenize_split

def main():
    p=argparse.ArgumentParser(description='ELIZA Studio: limpeza, divisão e tokenização sem PyTorch.')
    sub=p.add_subparsers(dest='command',required=True)
    c=sub.add_parser('clean');c.add_argument('input',type=Path);c.add_argument('output',type=Path);c.add_argument('--source')
    s=sub.add_parser('split');s.add_argument('input',type=Path);s.add_argument('output',type=Path)
    t=sub.add_parser('tokenize');t.add_argument('input',type=Path);t.add_argument('output',type=Path)
    t.add_argument('--vocab',type=int,default=512,choices=range(261,1025));t.add_argument('--min-count',type=int,default=3,choices=range(2,21))
    a=p.parse_args()
    try:
        if a.command=='clean':
            approved,pending,report=clean(read_rows(a.input,a.source))
            a.output.mkdir(parents=True,exist_ok=False)
            write_json(a.output/'cleaned.json',approved);write_json(a.output/'pending.json',pending)
            write_json(a.output/'clean-report.json',report)
            print(json.dumps({k:v for k,v in report.items() if k!='rejected_records'},ensure_ascii=False))
        elif a.command=='split':
            result=split_rows(read_json(a.input));write_json(a.output,result)
            print(json.dumps({k:len(v) for k,v in result.items()}))
        else:
            data=read_json(a.input);bundle=tokenize_split(data,sha(a.input),a.vocab,a.min_count)
            write_json(a.output,bundle);print(json.dumps({'vocabulary':len(bundle['vocabulary']),'splits':bundle['statistics']},ensure_ascii=False))
    except (ValueError,OSError,KeyError,TypeError) as exc:
        print(f'Falha: {exc}',file=sys.stderr);return 1
    return 0

if __name__=='__main__':sys.exit(main())
