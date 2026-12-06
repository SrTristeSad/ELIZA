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
# Recognize bracketed timestamps at any position, even after whitespace
# normalization has collapsed an entire export onto one line.
INLINE_IOS=re.compile(r'\['+DATE+r',?\s+'+TIME+r'\]\s*',re.I)
MEDIA_TAG=re.compile(r'<(?:mídia|media|imagem|image|vídeo|video|áudio|audio|figurinha|sticker|documento|document|gif|arquivo|file|mensagem de voz|voice message)\s+(?:ocultad[oa]|ocult[oa]|omitid[oa]|omitted|attached|anexad[oa])>|<attached:[^<>\n]*>',re.I)
LINK=re.compile(r'https?://\S+|www\.\S+',re.I)
NUMBER=re.compile(r'(?<!\w)\+?\d[\d\s().-]{6,}\d(?!\w)')
SYSTEM=re.compile(r'^(?:as mensagens e as chamadas|messages and calls|security code|o código de segurança|você bloqueou|you blocked|você desbloqueou|you unblocked|mensagens temporárias|disappearing messages)',re.I)
STAMP_PREFIX=re.compile(r'^\[?\d{1,2}[/. -]\d{1,2}[/. -]\d{2,4}[,\s]')

def normalized_export(raw):
    text=''.join(c for c in raw if c in '\n\t\r' or unicodedata.category(c) not in ('Cf','Cc','Cs'))
    return INLINE_IOS.sub(lambda m:'\n'+m[0],text)

def header(line):
    return ANDROID.match(line.strip()) or IOS.match(line.strip())

def date_order(raw):
    # AM/PM exports normally use month/day/year. Unambiguous dates take
    # priority over locale inference. No date is retained in training text.
    month_first=day_first=ampm=0
    for line in raw.splitlines():
        m=header(line)
        if m:
            date,time,_=m.groups()
            a,b,_=map(int,re.split(r'[/. -]',date))
            month_first+=b>12 and a<=12
            day_first+=a>12 and b<=12
            ampm+=bool(re.search(r'[AP]M$',time,re.I))
    return 'mdy' if month_first>day_first or (month_first==day_first==0 and ampm) else 'dmy'

def timestamp(date,time,order='dmy'):
    date=re.sub(r'[. -]','/',date)
    time=' '.join(time.upper().split())
    time=re.sub(r'(?<=\d)([AP]M)$',r' \1',time)
    formats=('%m/%d/%Y','%m/%d/%y') if order=='mdy' else ('%d/%m/%Y','%d/%m/%y')
    for d in formats:
        for t in ('%H:%M','%H:%M:%S','%I:%M %p','%I:%M:%S %p'):
            try:return datetime.strptime(date+' '+time,d+' '+t)
            except ValueError:pass
    return None

def body_parts(body):
    # Split only the first sender delimiter, not punctuation inside a message.
    author,sep,msg=body.partition(':')
    if not sep or not author.strip() or len(author)>160 or author.lstrip().startswith('-') or SYSTEM.match(body):
        return None
    return author.strip(),msg.lstrip()

def strip_export(raw):
    """Strip metadata even if a WhatsApp export is pasted into free text.
    Return input unchanged when there is no recognized header.
    """
    normalized=normalized_export(raw)
    if not any(header(line) for line in normalized.splitlines()):
        return raw,{}
    messages=[];names=set();current=None;counts=Counter()
    def flush():
        nonlocal current
        if current is not None:messages.append(current)
        current=None
    for line in normalized.splitlines():
        m=header(line)
        if m:
            flush()
            counts['cabecalhos_whatsapp_removidos']+=1
            parts=body_parts(m[3])
            if parts is None:
                counts['mensagens_sistema_whatsapp']+=1
                continue
            author,msg=parts
            names.add(author)
            if MEDIA.fullmatch(msg.strip()) or MEDIA_TAG.fullmatch(msg.strip()) or SYSTEM.match(msg):
                counts['midias_whatsapp_removidas']+=1
                continue
            current=msg
        elif STAMP_PREFIX.match(line.strip()) or SYSTEM.match(line.strip()):
            flush()
            counts['linhas_whatsapp_ignoradas']+=1
        elif current is not None:
            current+='\n'+line
    flush()
    clean=[]
    for msg in messages:
        msg,n=MEDIA_TAG.subn('',msg)
        counts['midias_whatsapp_removidas']+=n
        for name in sorted(names,key=len,reverse=True):
            if len(name)>=2:
                msg,n=re.subn(r'(?<!\w)'+re.escape(name)+r'(?!\w)','',msg,flags=re.I)
                counts['nomes_whatsapp_removidos']+=n
        msg='\n'.join(' '.join(line.split()) for line in msg.splitlines()).strip()
        msg=re.sub(r' +([,.!?])',r'\1',msg)
        msg=re.sub(r'[,;]\s*([.!?])',r'\1',msg)
        if any(c.isalnum() for c in msg):clean.append(msg)
    return '\n\n'.join(clean),dict(counts)

def parse(raw):
    raw=normalized_export(raw)
    order=date_order(raw)
    events=[];recognized=0
    for line in raw.splitlines():
        line=line.strip()
        m=header(line)
        if m:
            recognized+=1
            date,time,body=m.groups()
            parts=body_parts(body)
            when=timestamp(date,time,order)
            if parts is None or when is None:
                events.append(None);continue
            author,msg=parts
            events.append([when,author,msg])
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
        if not msg or MEDIA.fullmatch(msg) or MEDIA_TAG.search(msg) or SYSTEM.match(msg) or LINK.search(msg) or PII.search(msg) or NUMBER.search(msg) or MARKUP.search(msg):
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
