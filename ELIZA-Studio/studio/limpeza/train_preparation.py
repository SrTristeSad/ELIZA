"""Reproducible offline MLP training on synthetic examples. Standard library only."""
import argparse
import json
import math
from pathlib import Path
from studio.limpeza.neural import DIM,HIDDEN,LABELS,features,predict,MODEL

def train(path,output):
    data=json.loads(path.read_text(encoding='utf-8'))
    state=42
    def rand():
        nonlocal state
        state=(state*1664525+1013904223)&0xffffffff
        return state/4294967296
    m={'format':'eliza-preparation-mlp-1','labels':list(LABELS),
       'w1':[[rand()*.16-.08 for _ in range(DIM)] for _ in range(HIDDEN)],'b1':[0.]*HIDDEN,
       'w2':[[rand()*.3-.15 for _ in range(HIDDEN)] for _ in LABELS],'b2':[0.]*3}
    rows=[(features(t),i) for i,k in enumerate(LABELS) for t in data['train'][k]]
    for epoch in range(100):
        for i in range(len(rows)-1,0,-1):
            j=int(rand()*(i+1));rows[i],rows[j]=rows[j],rows[i]
        for ids,y in rows:
            h=[math.tanh(b+sum(row[i] for i in ids)) for row,b in zip(m['w1'],m['b1'])]
            z=[b+sum(a*v for a,v in zip(row,h)) for row,b in zip(m['w2'],m['b2'])]
            e=[math.exp(x-max(z)) for x in z];s=sum(e);delta=[v/s-(i==y) for i,v in enumerate(e)]
            dh=[(1-h[j]**2)*sum(delta[i]*m['w2'][i][j] for i in range(3)) for j in range(HIDDEN)]
            lr=.025
            for i in range(3):
                m['b2'][i]-=lr*delta[i]
                for j in range(HIDDEN):m['w2'][i][j]-=lr*delta[i]*h[j]
            for j in range(HIDDEN):
                m['b1'][j]-=lr*dh[j]
                for k in ids:m['w1'][j][k]-=lr*dh[j]
    for key in ('w1','w2'):m[key]=[[round(v,7) for v in row] for row in m[key]]
    for key in ('b1','b2'):m[key]=[round(v,7) for v in m[key]]
    report={}
    for name,examples in data.items():
        matrix={k:{j:0 for j in LABELS} for k in LABELS}
        for k in LABELS:
            for t in examples[k]:
                p=predict(t,m);matrix[k][max(p,key=p.get)]+=1
        total=sum(sum(row.values()) for row in matrix.values())
        report[name]={'examples':total,'accuracy':sum(matrix[k][k] for k in LABELS)/total,'confusion':matrix}
    m['report']=report;m['parameters']=HIDDEN*DIM+HIDDEN+3*HIDDEN+3
    output.write_text(json.dumps(m,separators=(',',':'))+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',type=Path,default=Path(__file__).with_name('preparation-data.json'));p.add_argument('--output',type=Path,default=MODEL);a=p.parse_args();train(a.data,a.output)
