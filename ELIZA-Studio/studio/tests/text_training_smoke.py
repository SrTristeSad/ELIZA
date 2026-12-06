"""Small real pretraining + transfer integration smoke on synthetic everyday prose."""
from pathlib import Path
from types import SimpleNamespace
import json
from studio.textos.corpus import document,prepare_documents
from studio.shared.io import write_json
from studio.treinamento.pretrain import pretrain
from studio.treinamento.trainer import train
from studio.limpeza.cleaner import clean
from studio.divisao.splitter import split_rows

def main():
    root=Path('hybrid-output/text-smoke')
    docs=[document(str(i),'Texto '+str(i),'autoral','Obra '+str(i),s,True) for i,s in enumerate([
        'A manhã está tranquila. O café está quente.','O cachorro corre pelo jardim. A tarde é clara.',
        'A biblioteca está aberta. Os livros estão na estante.','A chuva molha as folhas. O vento sopra.'])]
    data=prepare_documents(docs,300)
    write_json(root/'text.json',data)
    pretrain(SimpleNamespace(input=root/'text.json',output=root/'pretrained',epochs=1,hidden=64))
    rows=[dict(id=str(i),group=str(i),source='smoke',mode='normal',category='social',prompt=p,reply=a,reviewed=True) for i,(p,a) in enumerate([
        ('Oi','Olá!'),('Como vai?','Tudo bem.'),('Até amanhã','Até logo!'),('Você gosta de café?','Gosto do aroma.'),('Que dia bonito','O sol está brilhando.'),('Qual livro?','Um conto curto.')])]
    good,_,_=clean(rows);write_json(root/'dialogues.json',split_rows(good))
    train(SimpleNamespace(input=root/'dialogues.json',output=root/'adjusted',epochs=1,hidden=64,prepared=None,pretrained=root/'pretrained'))
    assert json.loads((root/'adjusted'/'report.json').read_text())['pretrained_sha256']
    one=prepare_documents(docs[:1],300,allow_train_only=True)
    write_json(root/'one-text.json',one)
    pretrain(SimpleNamespace(input=root/'one-text.json',output=root/'one-pretrained',epochs=1,hidden=64))
    assert json.loads((root/'one-pretrained'/'report.json').read_text())['test_nll'] is None
    pretrain(SimpleNamespace(input=root/'one-text.json',output=root/'one-pretrained',epochs=2,hidden=64,resume=True))
    assert len(json.loads((root/'one-pretrained'/'report.json').read_text())['curve'])==2
    from studio.treinamento.hardware import probe,gru_class
    assert probe('cpu')['probe']=='forward-backward-optimizer'
    import torch
    native=torch.nn.GRU(8,8,batch_first=True);portable=gru_class('directml:0')(8,8,batch_first=True)
    portable.load_state_dict(native.state_dict());x=torch.randn(2,5,8)
    torch.testing.assert_close(native(x)[0],portable(x)[0],rtol=1e-5,atol=1e-6)
    write_json(root/'one-dialogue.json',split_rows(good[:1],allow_train_only=True))
    train(SimpleNamespace(input=root/'one-dialogue.json',output=root/'one-adjusted',epochs=1,hidden=64,prepared=None,pretrained=None,allow_train_only=True))
    assert json.loads((root/'one-adjusted'/'report.json').read_text())['evaluation']=='train-only'
if __name__=='__main__':main()
