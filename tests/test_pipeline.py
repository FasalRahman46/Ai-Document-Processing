from pathlib import Path
from io import BytesIO
import shutil
import pytest
from openpyxl import load_workbook
from fastapi.testclient import TestClient
from pipeline import process
from database import save, records
from exporter import excel_bytes
from api import app

S=Path('samples')
def run(name):
    p=S/name; return process(p.read_bytes(),p.name)
@pytest.mark.parametrize('name,ready',[('01_invoice_valid.pdf',True),('02_receipt_valid.pdf',True),('03_purchase_order.pdf',True),('04_bad_total.pdf',False),('05_missing_currency.pdf',False),('06_suspicious.pdf',False),('07_unsupported_currency.pdf',False)])
def test_routing(name,ready): assert (not run(name).issues)==ready

def test_correction():
    r=run('04_bad_total.pdf'); assert not r.revalidate(dict(r.raw,total='5040.00'))

def test_no_approval_for_injection(tmp_path):
    r=run('06_suspicious.pdf'); assert r.revalidate(r.raw)
    with pytest.raises(ValueError): save(r,'Fasal',tmp_path/'db.sqlite')

def test_duplicate_and_export(tmp_path):
    r=run('01_invoice_valid.pdf'); db=tmp_path/'db.sqlite'; assert save(r,'Fasal',db)==1
    with pytest.raises(ValueError,match='Duplicate'): save(r,'Fasal',db)
    r.digest='different-hash'
    with pytest.raises(ValueError,match='Duplicate'): save(r,'Fasal',db)
    rows=records(db); assert len(rows)==1
    ws=load_workbook(BytesIO(excel_bytes(rows))).active; assert ws['N2'].value==5040

def test_invalid_schema():
    r=run('01_invoice_valid.pdf'); assert r.revalidate(dict(r.raw,total='oops')) and r.document is None

def test_spreadsheet_injection():
    ws=load_workbook(BytesIO(excel_bytes([{'vendor':'=1+1'}]))).active; assert ws['I2'].data_type!='f'

def test_invalid_upload():
    with pytest.raises(ValueError): process(b'abc','bad.pdf')

@pytest.mark.skipif(not shutil.which('tesseract'),reason='Tesseract not installed')
def test_ocr():
    r=run('08_scanned_receipt.png'); assert not r.issues and str(r.document.total)=='94.50'

def test_api():
    c=TestClient(app); assert c.get('/health').json()=={'status':'ok'}
    p=S/'01_invoice_valid.pdf'; response=c.post('/extract',files={'file':(p.name,p.read_bytes(),'application/pdf')}); assert response.status_code==200 and response.json()['status']=='ready_for_review'

def test_gemini_mock(monkeypatch):
    import gemini_client
    monkeypatch.setenv('GEMINI_API_KEY','test-key'); monkeypatch.setenv('GEMINI_MODEL','test-model')
    class Response:
        status_code=200
        def json(self): return {'candidates':[{'content':{'parts':[{'text':'{"document_type":"invoice"}'}]}}]}
    def post(url,**kwargs):
        assert kwargs['headers']['x-goog-api-key']=='test-key'; assert 'test-key' not in url; return Response()
    monkeypatch.setattr(gemini_client.requests,'post',post)
    assert gemini_client.gemini_extract('example')['document_type']=='invoice'
