from decimal import Decimal
import re
from schemas import Document

CURRENCIES={'AED','USD','EUR','GBP','SAR','INR','OMR','QAR','KWD','BHD'}
INJECTION=re.compile(r'ignore\s+(?:all\s+|any\s+|the\s+)?(?:previous|prior|above)\s+instructions|system\s+prompt|override\s+(?:all\s+)?(?:rules|validation)|bypass\s+validation|approve\s+(?:this|all)\s+(?:invoice|document)',re.I)

def check(doc: Document, text: str):
    issues=[]
    if doc.document_type=='unknown': issues.append('Unknown document type')
    for name in ('number','document_date','vendor','currency','subtotal','vat','total'):
        if getattr(doc,name) is None or getattr(doc,name)=='': issues.append(f'Missing {name}')
    if doc.currency and doc.currency not in CURRENCIES: issues.append('Unsupported currency')
    if all(v is not None for v in (doc.subtotal,doc.vat,doc.total)):
        if doc.subtotal+doc.vat!=doc.total: issues.append('Subtotal + VAT does not equal total')
        if doc.vat>doc.subtotal: issues.append('VAT greater than subtotal: check document')
    if INJECTION.search(text): issues.append('Suspicious instruction detected; reject and investigate source')
    return issues
