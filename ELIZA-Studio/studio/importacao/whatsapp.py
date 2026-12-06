"""Read exported WhatsApp TXT, locally. Never access the account or store raw export."""
from collections import Counter
from datetime import datetime
import re
import unicodedata
import uuid
from studio.limpeza.cleaner import PII, clean_row, MARKUP
from studio.limpeza.neural import discard_reason

DATE=r'(\d{1,2}[/. -]\d{1,2}[/. -]\d{2,4})'
TIME=r'(\d{1,2}:\d{2}(?::\d{2})?(?:\s*[AP]M)?)'
ANDROID=re.compile(r'^'+DATE+r',?\s+'+TIME+r'\s+-\s+(.*)$',re.I)
IOS=re.compile(r'^\['+DATE+r',?\s+'+TIME+r'\]\s*(.*)$',re.I)
MEDIA=re.compile(r'^(?:<?(?:mídia|media|imagem|image|vídeo|video|áudio|audio|figurinha|sticker|documento|document|gif|arquivo|file)(?:\s+(?:ocultad[oa]|omitid[oa]|omitted|attached|anexad[oa]))?>?|<attached:.*>|mensagem apagada|esta mensagem foi apagada|you deleted this message|this message was deleted|mensagem de voz|chamada de voz perdida|missed (?:voice|video) call|.*\.(?:vcf|opus|jpg|jpeg|png|mp4|pdf|webp)\s*\(arquivo anexado\))$',re.I)
LINK=re.compile(r'https?://\S+|www\.\S+',re.I)
NUMBER=re.compile(r'(?<!\w)\+?\d[\d\s().-]{6,}\d(?!\w)')
SYSTEM=re.compile(r'^(?:as mensagens e as chamadas|messages and calls|security code|o código de segurança|você bloqueou|you blocked|você desbloqueou|you unblocked|mensagens temporárias|disappearing messages)',re.I)
STAMP_PREFIX=re.compile(r'^\[?\d{1,2}[/. -]\d{1,2}[/. -]\d{2,4}[,\s]')

def timestamp(date,time):
    date=re.sub(r'[. -]','/',date)
    time=time.strip().upper()
    for d in ('%d/%m/%Y','%d/%m/%y'):
        for t in ('%H:%M','%H:%M:%S','%I:%M %p','%I:%M:%S %p'):
            try:return datetime.strptime(date+' '+time,d+' '+t)
            except ValueError:pass
    return None

def parse(raw):
    raw=''.join(c for c in raw if c in '\n\t\r' or unicodedata.category(c) not in ('Cf','Cc','Cs'))
    events=[];recognized=0
    for line in raw.splitlines():
        line=line.strip()
        m=ANDROID.match(line) or IOS.match(line)
        if m:
            recognized+=1
            date,time,body=m.groups()
            author,sep,msg=body.partition(': ')
            when=timestamp(date,time)
            if not sep or not author or SYSTEM.match(body) or when is None:
                events.append(None);continue
            events.append([when,author.strip(),msg])
        elif STAMP_PREFIX.match(line) or SYSTEM.match(line):
            events.append(None)
        elif line and events and events[-1] is not None:
            events[-1][2]+='\n'+line
    if not recognized:raise ValueError('Formato WhatsApp não reconhecido. Exporte a conversa como TXT sem mídia.')
    return events

def import_pairs(raw, speaker, source, confirmed):
    if confirmed is not True:raise ValueError('Confirme a autorização dos participantes e a revisão de privacidade.')
    if not isinstance(speaker,str) or not speaker.strip():raise ValueError('Informe o nome exato de quem fornecerá as respostas da ELIZA.')
    if not isinstance(source,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,80}',source):
        raise ValueError('Use um código anônimo para a conversa, por exemplo chat-001.')
    if PII.search(source) or re.search(r'\d{7,}',source):raise ValueError('O código não deve conter telefone ou dados pessoais.')
    events=parse(raw)
    names={e[1] for e in events if e is not None}
    speaker=speaker.strip()
    if len(names)!=2 or speaker not in names:raise ValueError('Importe uma conversa de duas pessoas e informe o nome exato do participante de resposta. Grupos não são suportados.')
    if any(n.casefold() in source.casefold() for n in names if len(n)>=3):raise ValueError('Use um código que não contenha nomes dos participantes.')
    counts=Counter()
    turns=[];current=None
    def flush():
        nonlocal current
        if current is not None:turns.append(current);current=None
    for event in events:
        if event is None:
            counts['sistema_ou_formato']+=1;flush();turns.append(None);continue
        when,author,msg=event
        msg=' '.join(msg.split())
        if not msg or MEDIA.fullmatch(msg) or SYSTEM.match(msg) or LINK.search(msg) or PII.search(msg) or NUMBER.search(msg) or MARKUP.search(msg):
            counts['midia_links_ou_privacidade']+=1;flush();turns.append(None);continue
        if discard_reason(msg):
            counts['descartes_neurais']+=1;flush();turns.append(None);continue
        for name in sorted(names,key=len,reverse=True):
            if len(name)>=2:msg=re.sub(r'(?<!\w)'+re.escape(name)+r'(?!\w)','',msg,flags=re.I)
        msg=' '.join(msg.split());msg=re.sub(r'[,;]\s*([.!?])',r'\1',re.sub(r' +([,.!?])',r'\1',msg)).strip()
        if not any(c.isalnum() for c in msg):flush();turns.append(None);continue
        if current and (when-current[2]).total_seconds() not in range(0,1801):
            flush();turns.append(None)
        role=author==speaker
        if current and current[0]==role:
            current[1]+=' '+msg;current[2]=when
        else:
            flush();current=[role,msg,when]
    flush()
    rows=[];previous=None;prefix=uuid.uuid4().hex
    for t in turns:
        if t is None:previous=None;continue
        if previous and not previous[0] and t[0] and 0<=(t[2]-previous[2]).total_seconds()<=1800:
            row=dict(id=f'wa-{prefix}-{len(rows)}',source='whatsapp-'+source,group='chat-'+source,mode='normal',
                     category='whatsapp',prompt=previous[1],reply=t[1],reviewed=False)
            try:rows.append(clean_row(row))
            except ValueError:counts['pares_invalidos_ou_longos']+=1
        previous=t
    if not rows:raise ValueError('Nenhum par de diálogo útil encontrado. Confira o participante e o formato.')
    return rows,dict(counts,pares_extraidos=len(rows),mensagens_reconhecidas=sum(e is not None for e in events))
