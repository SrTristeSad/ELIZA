"""Conservative, deterministic cleanup; never paraphrases literary content."""
from collections import Counter
import re
import unicodedata
from studio.limpeza.neural import discard_reason
from studio.importacao.whatsapp import strip_export

NOISE=re.compile(r'^(?:publicidade|advertisement|anúncio|anuncios|anúncios|continua após a publicidade|continue lendo|leia também|compartilhe (?:este|esta) (?:texto|artigo|receita)|inscreva-se na newsletter|aceitar todos os cookies|todos os direitos reservados)[.!:\s]*$',re.I)
PAGE=re.compile(r'^(?:página|page)\s+\d+(?:\s+(?:de|of)\s+\d+)?$',re.I)
URL=re.compile(r'https?://[^\s<>]+|www\.[^\s<>]+',re.I)
TAG=re.compile(r'</?(?:p|div|span|br|strong|em|b|i|h[1-6]|ul|ol|li|a)(?:\s+[^<>]{0,400})?\s*/?>',re.I)
SEPARATOR=re.compile(r'^[\s*_=~#\-]{3,}$')

def scrub(raw):
    if not isinstance(raw,str):raise ValueError('Texto inválido.')
    raw,whatsapp_report=strip_export(raw)
    counts=Counter(whatsapp_report)
    text=unicodedata.normalize('NFC',raw.replace('\r\n','\n').replace('\r','\n'))
    chars=[]
    for c in text:
        if c not in '\n\t' and unicodedata.category(c) in ('Cc','Cf','Cs'):
            counts['caracteres_invisiveis']+=1
        else:chars.append(c)
    text=''.join(chars)
    # Remove only known HTML tags; preserve text content and paragraph breaks.
    def tag(m):
        counts['marcacao_html']+=1
        return '\n' if re.match(r'</?(?:p|div|br|li|h[1-6])\b',m[0],re.I) else ''
    text=TAG.sub(tag,text)
    lines=[]
    for line in text.split('\n'):
        line=' '.join(line.split())
        if NOISE.fullmatch(line) or PAGE.fullmatch(line) or SEPARATOR.fullmatch(line):
            counts['linhas_de_ruido']+=1
            continue
        if URL.fullmatch(line):
            counts['links_isolados']+=1
            continue
        reason=discard_reason(line)
        if reason:
            counts[reason]+=1
            continue
        lines.append(line)
    text=re.sub(r'\n{3,}','\n\n','\n'.join(lines)).strip()
    # Only adjacent identical paragraphs, not repeated dialogue or distant refrains.
    out=[]
    for paragraph in re.split(r'\n\s*\n',text):
        if out and len(paragraph)>=40 and paragraph==out[-1]:
            counts['paragrafos_duplicados']+=1
            continue
        out.append(paragraph)
    text='\n\n'.join(out)
    return text,dict(counts)
