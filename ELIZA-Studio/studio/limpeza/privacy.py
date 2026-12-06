"""Best-effort local masking. This is not a guarantee of anonymization."""
import re
from studio.limpeza.cleaner import PII

URL=re.compile(r'https?://[^\s<>]+|www\.[^\s<>]+',re.I)
# Preserve ordinary numbers, dates, and recipe measurements. Mask explicit labels
# and long identifiers; CPF/phone/email are also covered by existing PII.
LABELED=re.compile(r'\b(?:cpf|rg|telefone|celular|whatsapp|cep|pix)\s*[:=]\s*[+\d][\d.() \t-]{5,}\d',re.I)
LONG=re.compile(r'(?<!\w)\d{11,}(?!\w)')

def mask_text(text):
    count=0
    for pattern,replacement in ((URL,'[link]'),(LABELED,'[dado pessoal]'),(PII,'[dado pessoal]'),(LONG,'[dado pessoal]')):
        text,n=pattern.subn(replacement,text)
        count+=n
    return text,count
