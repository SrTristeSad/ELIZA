"""Pack and verify the Studio dataset for independent GitHub Actions runs."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
from studio.shared.io import sha, read_json, write_json
from studio.tokenizacao.prepared import load_prepared

FILES = ('cleaned.json', 'clean-report.json', 'split.json', 'prepared.json')

def origin(path, repo, run_id):
    data=read_json(path)
    if (str(data.get('id'))!=str(run_id) or data.get('conclusion')!='success'
        or data.get('status')!='completed' or data.get('head_branch')!='main'
        or data.get('path','').split('@')[0]!='.github/workflows/prepare-studio.yml'
        or data.get('repository',{}).get('full_name','').lower()!=repo.lower()
        or data.get('head_repository',{}).get('full_name','').lower()!=repo.lower()
        or data.get('event') not in ('push','workflow_dispatch')
        or not re.fullmatch(r'[0-9a-f]{40}',data.get('head_sha',''))):
        raise ValueError('Origem deve ser uma execucao concluida com sucesso do Studio 01 na main do mesmo repositorio.')
    return data

def prepare(root, commit, run_id):
    if not re.fullmatch(r'[0-9a-f]{40}',commit) or not re.fullmatch(r'[0-9]+',run_id):
        raise ValueError('Identificadores de origem invalidos.')
    target=root/'package';target.mkdir(exist_ok=False)
    for name in FILES:
        source=(root/'clean'/name) if name.startswith('clean') else root/name
        shutil.copyfile(source,target/name)
    data=read_json(target/'split.json')
    load_prepared(target/'prepared.json',target/'split.json',data)
    report=read_json(target/'clean-report.json')
    if report['pending'] or report['rejected']:raise ValueError('Corpus autoral precisa de revisao.')
    manifest={'format':'eliza-studio-cloud-1','source_commit':commit,'source_run':run_id,
              'files':{name:sha(target/name) for name in FILES}}
    write_json(target/'manifest.json',manifest)
    prepared=read_json(target/'prepared.json',64*1024*1024)
    counts=prepared['statistics']
    summary=['## Studio 01 - Dados preparados','',f'Execucao: {run_id}',f'Commit: {commit}',
             '', '| Conjunto | Pares | Tokens |','|---|---:|---:|']
    for k,v in counts.items():summary.append(f"| {k} | {v['pairs']} | {v['tokens']} |")
    summary.extend(['',f"Vocabulario: {len(prepared['vocabulary'])} tokens.",
                    'O treinamento neural nao foi iniciado.',
                    'Confira os arquivos do artifact eliza-studio-prepared. Para treinar, informe este ID no Studio 02.'])
    text='\n'.join(summary)+'\n'
    print(text)
    if os.getenv('GITHUB_STEP_SUMMARY'):
        with open(os.environ['GITHUB_STEP_SUMMARY'],'a',encoding='utf-8') as f:f.write(text)

def verify(folder, origin_path):
    run=read_json(origin_path);manifest=read_json(folder/'manifest.json')
    if manifest.get('format')!='eliza-studio-cloud-1' or manifest.get('source_commit')!=run.get('head_sha') or manifest.get('source_run')!=str(run.get('id')):
        raise ValueError('Manifesto nao corresponde a execucao selecionada.')
    if set(manifest.get('files',{}))!=set(FILES):raise ValueError('Lista de arquivos invalida.')
    for name in FILES:
        p=folder/name
        if p.is_symlink() or not p.is_file() or p.stat().st_size>64*1024*1024 or sha(p)!=manifest['files'][name]:
            raise ValueError('Integridade invalida: '+name)
    data=read_json(folder/'split.json');load_prepared(folder/'prepared.json',folder/'split.json',data)
    print('Pacote verificado: '+manifest['source_run'])

def main():
    p=argparse.ArgumentParser();s=p.add_subparsers(dest='cmd',required=True)
    a=s.add_parser('prepare');a.add_argument('root',type=Path);a.add_argument('commit');a.add_argument('run_id')
    a=s.add_parser('origin');a.add_argument('file',type=Path);a.add_argument('repo');a.add_argument('run_id')
    a=s.add_parser('verify');a.add_argument('folder',type=Path);a.add_argument('origin',type=Path)
    a=p.parse_args()
    if a.cmd=='prepare':prepare(a.root,a.commit,a.run_id)
    elif a.cmd=='origin':origin(a.file,a.repo,a.run_id)
    else:verify(a.folder,a.origin)

if __name__=='__main__':main()
