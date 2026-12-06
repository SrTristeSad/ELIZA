"""CLI de treinamento e inferência. Importa dependências pesadas só quando utilizadas."""
import argparse
from pathlib import Path

def main():
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='command',required=True);t=s.add_parser('train');t.add_argument('input',type=Path);t.add_argument('output',type=Path);t.add_argument('--epochs',type=int,default=20,choices=range(1,61));t.add_argument('--hidden',type=int,default=448,choices=[64,128,256,448]);t.add_argument('--prepared',type=Path,help='Use previously prepared tokenizer and cached token IDs');t.add_argument('--allow-train-only',action='store_true',help='Allow training without independent evaluation');t.add_argument('--pretrained',type=Path,help='Initialize from causal pretraining');p2=s.add_parser('pretrain');p2.add_argument('input',type=Path);p2.add_argument('output',type=Path);p2.add_argument('--epochs',type=int,default=10,choices=range(1,61));p2.add_argument('--hidden',type=int,default=128,choices=[64,128,256,448]);g=s.add_parser('generate');g.add_argument('model',type=Path);g.add_argument('prompt');g.add_argument('--alpha',type=float,default=.35);g.add_argument('--seed',type=int,default=42);h=s.add_parser('hardware');h.add_argument('--device',default=None)
    for parser in (t,p2):
        parser.add_argument('--device',default='cpu');parser.add_argument('--batch',type=int,choices=[1,2,4,8,16,32],default=8);parser.add_argument('--resume',action='store_true')
    a=p.parse_args()
    if a.command=='train':
        from studio.treinamento.trainer import train
        train(a)
    elif a.command=='pretrain':
        from studio.treinamento.pretrain import pretrain
        pretrain(a)
    elif a.command=='hardware':
        import json
        from studio.treinamento.hardware import devices,probe
        print(json.dumps(probe(a.device) if a.device else devices(),ensure_ascii=False))
    else:
        from studio.runtime.model import Runtime
        print(Runtime(a.model).generate(a.prompt,a.alpha,a.seed))
if __name__=='__main__':main()
