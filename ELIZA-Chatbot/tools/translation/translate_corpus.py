"""Optional offline translation of authorized English dialogue pairs."""
import argparse
import json
from pathlib import Path
import tempfile

MODEL = 'Helsinki-NLP/opus-mt-tc-big-en-pt'
REVISION = '9f2863d'
def resolve_data(root):
    current = root / 'data'
    legacy = root.parent / 'data'
    def has_private(directory):
        return directory.exists() and any(p.name not in ('README.md', '.gitkeep') for p in directory.iterdir())
    if root.name == 'ELIZA-Chatbot' and (root.parent / 'ELIZA-Studio' / 'README.md').is_file() and has_private(legacy):
        if has_private(current):
            raise ValueError('Existem dados nas pastas antiga e nova. Faça backup e resolva o conflito antes de continuar.')
        return legacy
    return current

DEFAULT_DIR = resolve_data(Path(__file__).resolve().parents[2]) / 'translation-model'
ALLOWED = {'oasst1', 'bst', 'local-authorized'}
MODES = {'normal', 'romantico', 'flerte'}


def read_pairs(path):
    if path.stat().st_size > 16_000_000:
        raise ValueError('Entrada acima de 16 MB.')
    rows = json.loads(path.read_text(encoding='utf-8-sig'))
    if not isinstance(rows, list) or not rows or len(rows) > 10000:
        raise ValueError('Use uma lista de 1 a 10.000 pares em JSON.')
    ids = set()
    for row in rows:
        if not isinstance(row, dict) or row.get('source') not in ALLOWED or row.get('mode') not in MODES:
            raise ValueError('Origem ou modo nao autorizado.')
        for field, limit in [('id',160), ('group',160), ('category',40), ('prompt',500), ('reply',1000)]:
            value = row.get(field)
            if not isinstance(value, str) or not value.strip() or len(value) > limit:
                raise ValueError('Campo invalido: ' + field)
        if row['id'] in ids:
            raise ValueError('ID duplicado: ' + row['id'])
        ids.add(row['id'])
        if row.get('translation') or row.get('original') or row.get('language', 'en') != 'en':
            raise ValueError('A entrada deve conter apenas originais em ingles.')
    return rows


def prepare(dest):
    from huggingface_hub import snapshot_download
    from transformers import AutoTokenizer
    from ctranslate2.converters import TransformersConverter
    if dest.exists():
        raise ValueError('Diretorio de modelo ja existe. Use outro destino ou remova-o manualmente.')
    dest.parent.mkdir(parents=True, exist_ok=True)
    source = snapshot_download(MODEL, revision=REVISION, allow_patterns=[
        'config.json', 'generation_config.json', 'model.safetensors', 'source.spm',
        'target.spm', 'vocab.json', 'tokenizer_config.json', 'special_tokens_map.json', 'README.md'])
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        stage = Path(tmp) / 'model'
        TransformersConverter(source).convert(str(stage), quantization='int8')
        AutoTokenizer.from_pretrained(source, local_files_only=True).save_pretrained(stage)
        (stage / 'eliza-model.json').write_text(json.dumps({'model':MODEL,'revision':REVISION,'target':'pt-BR','quantization':'int8'}), encoding='utf-8')
        stage.rename(dest)


class Translator:
    def __init__(self, model_dir, threads):
        import ctranslate2
        from transformers import AutoTokenizer
        meta = json.loads((model_dir / 'eliza-model.json').read_text(encoding='utf-8'))
        if meta != {'model':MODEL,'revision':REVISION,'target':'pt-BR','quantization':'int8'}:
            raise ValueError('Modelo local incompativel.')
        self.tokenizer = AutoTokenizer.from_pretrained(str(model_dir), local_files_only=True)
        self.model = ctranslate2.Translator(str(model_dir), device='cpu', compute_type='int8', intra_threads=threads, inter_threads=1)

    def __call__(self, texts):
        tok = self.tokenizer
        tokens = [tok.convert_ids_to_tokens(tok.encode('>>pob<< ' + text, truncation=False)) for text in texts]
        if any(len(t) > 512 for t in tokens):
            raise ValueError('Frase acima de 512 tokens; divida-a antes de traduzir.')
        result = self.model.translate_batch(tokens, beam_size=3, max_input_length=512, max_decoding_length=512)
        return [tok.decode(tok.convert_tokens_to_ids(r.hypotheses[0]), skip_special_tokens=True).strip() for r in result]


def translate_rows(rows, backend, batch=8, progress=None):
    if not 1 <= batch <= 32:
        raise ValueError('Lote deve estar entre 1 e 32 pares.')
    out = []
    for start in range(0, len(rows), batch):
        chunk = rows[start:start+batch]
        results = backend([r[field] for r in chunk for field in ('prompt','reply')])
        if len(results) != 2 * len(chunk) or any(not isinstance(t,str) or not t.strip() for t in results):
            raise ValueError('Traducao vazia ou lote incompleto.')
        for i, row in enumerate(chunk):
            p, a = results[2*i:2*i+2]
            flags = []
            if len(p)>500 or len(a)>1000:
                flags.append('above_corpus_limit')
            if p.strip()==row['prompt'].strip() or a.strip()==row['reply'].strip():
                flags.append('unchanged_text')
            out.append({**row,'prompt':p.strip(),'reply':a.strip(),'language':'pt-BR','reviewed':False,
                        'original':{'prompt':row['prompt'],'reply':row['reply']},
                        'translation':{'model':MODEL,'revision':REVISION,'from':'en','to':'pt-BR'},'translation_flags':flags})
        if progress:
            progress(len(out),len(rows))
    return out


def write_new(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('x', encoding='utf-8') as file:
        try:
            json.dump(rows, file, ensure_ascii=False, indent=2)
            file.write('\n')
        except BaseException:
            file.close()
            path.unlink(missing_ok=True)
            raise


def main():
    parser=argparse.ArgumentParser(description='ELIZA: traducao neural local EN -> PT-BR')
    sub=parser.add_subparsers(dest='command',required=True)
    prep=sub.add_parser('prepare');prep.add_argument('--model-dir',type=Path,default=DEFAULT_DIR)
    run=sub.add_parser('translate');run.add_argument('input',type=Path);run.add_argument('output',type=Path)
    run.add_argument('--model-dir',type=Path,default=DEFAULT_DIR);run.add_argument('--batch',type=int,default=8);run.add_argument('--threads',type=int,default=2)
    args=parser.parse_args()
    if args.command=='prepare':
        prepare(args.model_dir);print('Modelo INT8 preparado.');return
    if not 1<=args.threads<=8 or not 1<=args.batch<=32:
        parser.error('Threads: 1-8; batch: 1-32.')
    if args.output.resolve()==args.input.resolve() or args.output.exists():
        parser.error('Escolha um novo arquivo de saida.')
    rows=read_pairs(args.input)
    backend=Translator(args.model_dir,args.threads)
    output=translate_rows(rows,backend,args.batch,lambda n,total:print(f'{n}/{total}',flush=True))
    write_new(args.output,output)
    print('Traducao candidata salva. Revise antes de ativar; nenhum par foi aprovado automaticamente.')


if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,ImportError,RuntimeError) as exc:
        raise SystemExit(str(exc)) from exc
