"""Delete detected private data and URLs. No placeholders are learned."""
import re
from studio.limpeza.cleaner import PII

URL=re.compile(r'https?://[^\s<>]+|www\.[^\s<>]+',re.I)
LABELED=re.compile(r'\b(?:cpf|rg|telefone|celular|whatsapp|cep|pix|passaporte|matrícula)\s*[:=]\s*[+\d][\d.() \t-]{5,}\d',re.I)
LONG=re.compile(r'(?<!\w)\d{11,}(?!\w)')
SECRET=re.compile(r'\b(?:minha senha|meu token|chave privada|chave de api|código de verificação|senha do wi-fi|senha da conta|senha do banco|chave pix|meu endereço(?: residencial| completo| de casa)?|minha conta corrente|meu nome completo|meu cartão|meu passaporte|minha data de nascimento)\s*(?:é|:|=|fica(?: na| no)?|são)\s*[^.!?\n]+',re.I)
OLD=re.compile(r'\[(?:dado pessoal|link|pessoa)\]',re.I)

def mask_text(text):
    # Historical function name preserved for callers; now removes instead of masks.
    count=0
    for pattern in (SECRET,URL,LABELED,PII,LONG,OLD):
        text,n=pattern.subn('',text);count+=n
    text='\n'.join(re.sub(r'[ \t]{2,}',' ',line).strip() for line in text.split('\n'))
    text=re.sub(r' +([,.;!?])',r'\1',text)
    return text.strip(),count
