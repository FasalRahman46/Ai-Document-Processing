import io, re
import pdfplumber
from PIL import Image

MAX_BYTES = 10 * 1024 * 1024
MAX_PAGES = 10
MAX_CHARS = 40000
Image.MAX_IMAGE_PIXELS = 20_000_000

def ocr(image):
    import os, pytesseract
    if os.getenv('TESSERACT_CMD'):
        pytesseract.pytesseract.tesseract_cmd = os.environ['TESSERACT_CMD']
    return pytesseract.image_to_string(image, timeout=30)

def extract_text(data: bytes, name: str) -> tuple[str,str]:
    if not data or len(data)>MAX_BYTES:
        raise ValueError('File must be non-empty and at most 10 MB.')
    if data.startswith(b'%PDF-') and name.lower().endswith('.pdf'):
        chunks, used_ocr = [], False
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            if len(pdf.pages)>MAX_PAGES:
                raise ValueError('Maximum 10 PDF pages.')
            for page in pdf.pages:
                text = page.extract_text() or ''
                if len(text.strip())<20:
                    if page.width*page.height > 2_000_000:
                        raise ValueError('PDF page too large for OCR.')
                    text = ocr(page.to_image(resolution=180).original)
                    used_ocr = True
                chunks.append(text)
        text = '\n'.join(chunks)
        method = 'pdf+ocr' if used_ocr else 'pdf_text'
    elif name.lower().endswith(('.png','.jpg','.jpeg')):
        with Image.open(io.BytesIO(data)) as image:
            if image.format not in ('PNG','JPEG') or image.width*image.height>20_000_000:
                raise ValueError('Unsupported or oversized image.')
            text = ocr(image.convert('RGB'))
        method = 'ocr'
    else:
        raise ValueError('Upload a PDF, PNG or JPEG.')
    if not text.strip() or len(text)>MAX_CHARS:
        raise ValueError('No readable text, or document exceeds text limit.')
    return text, method

def offline_extract(text):
    """Deterministic baseline for labeled, English-language documents."""
    def field(*names):
        for name in names:
            m=re.search(r'^\s*'+re.escape(name)+r'\s*[:#]\s*(.+?)\s*$',text,re.I|re.M)
            if m: return m.group(1)
        return None
    def amount(*names):
        v=field(*names)
        if v is None: return None
        m=re.fullmatch(r'(?:(?:AED|USD|EUR|GBP|SAR)\s*)?([0-9][0-9,]*(?:\.\d{1,2})?)(?:\s*(?:AED|USD|EUR|GBP|SAR))?',v,re.I)
        return m.group(1).replace(',','') if m else None
    heading=' '.join(text.splitlines()[:3]).lower()
    kind=next((v for k,v in [('purchase order','purchase_order'),('receipt','receipt'),('invoice','invoice')] if k in heading),'unknown')
    return dict(document_type=kind, number=field('Document Number','Invoice Number','Receipt Number','PO Number'),document_date=field('Date','Invoice Date'),vendor=field('Vendor','Supplier','Merchant'),customer=field('Customer','Buyer'),currency=field('Currency'),subtotal=amount('Subtotal','Net Amount'),vat=amount('VAT','Tax'),total=amount('Total','Grand Total'))
