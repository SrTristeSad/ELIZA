"""CLI de treinamento e inferência. Importa dependências pesadas só quando utilizadas."""
import argparse
from pathlib import Path

def main():
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='command',required=True);t=s.add_parser('train');t.add_argument('input',type=Path);t.add_argument('output',type=Path);t.add_argument('--epochs',type=int,default=20,choices=range(1,61));t.add_argument('--hidden',type=int,default=448,choices=[64,128,256,448]);t.add_argument('--prepared',type=Path,help='Use previously prepared tokenizer and cached token IDs');g=s.add_parser('generate');g.add_argument('model',type=Path);g.add_argument('prompt');g.add_argument('--alpha',type=float,default=.35);g.add_argument('--seed',type=int,default=42);a=p.parse_args()
    if a.command=='train':
        from studio.treinamento.trainer import train
        train(a)
    else:
        from studio.runtime.model import Runtime
        print(Runtime(a.model).generate(a.prompt,a.alpha,a.seed))
if __name__=='__main__':main()
