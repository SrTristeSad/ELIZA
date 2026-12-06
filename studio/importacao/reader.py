"""Leitura de pares de diálogo, sem aprovação automática."""
import json
from studio.shared.io import MAX_BYTES, MAX_ROWS, SPLITS, read_json

def read_rows(path, source=None):
    if path.stat().st_size > MAX_BYTES:
        raise ValueError('Entrada acima de 16 MiB.')
    if path.suffix.lower() == '.jsonl':
        rows = []
        with path.open(encoding='utf-8-sig') as f:
            for line in f:
                if line.strip():
                    rows.append(json.loads(line))
                    if len(rows) > MAX_ROWS: raise ValueError('Limite de pares excedido.')
    elif path.suffix.lower() in ('.txt','.tsv'):
        if not source or not source.strip(): raise ValueError('TXT/TSV exige --source; um par pergunta TAB resposta por linha.')
        rows = []
        with path.open(encoding='utf-8-sig') as f:
            for i,line in enumerate(f,1):
                if not line.strip(): continue
                parts = line.rstrip('\r\n').split('\t')
                if len(parts) != 2: raise ValueError(f'Linha {i}: esperado pergunta TAB resposta.')
                ident=f'import-{i}'
                rows.append(dict(id=ident,group=ident,source=source,mode='normal',category='importado',
                                 prompt=parts[0],reply=parts[1],reviewed=False))
                if len(rows)>MAX_ROWS:raise ValueError('Limite de pares excedido.')
    else:
        rows = read_json(path)
        if isinstance(rows,dict) and set(rows)==set(SPLITS):
            if not all(isinstance(rows[k],list) for k in SPLITS):raise ValueError('Divisões inválidas.')
            rows=[r for k in SPLITS for r in rows[k]]
    if not isinstance(rows,list) or not 0<len(rows)<=MAX_ROWS:
        raise ValueError('Esperado 1 a 20.000 pares em JSON, JSONL ou TSV.')
    return rows
