"""Limites e I/O compartilhados pelo Studio."""
import hashlib
import json

SPLITS = ('train', 'validation', 'test')
MAX_ROWS = 20000
MAX_BYTES = 16 * 1024 * 1024
MAX_TOKENS = 160

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read_json(path, limit=MAX_BYTES):
    if path.stat().st_size > limit:
        raise ValueError('Arquivo acima do limite.')
    return json.loads(path.read_text(encoding='utf-8-sig'))

def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8', newline='\n') as f:
        json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')
