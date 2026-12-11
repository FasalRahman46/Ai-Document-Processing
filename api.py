from fastapi import FastAPI, File, UploadFile, HTTPException
from extractor import MAX_BYTES
from pipeline import process

app=FastAPI(title='DocIntel local extraction API',version='1.0')
@app.get('/health')
def health(): return {'status':'ok'}

@app.post('/extract')
def extract(file: UploadFile=File(...)):
    # Offline only; no external data transfer or persistence through this endpoint.
    try:
        data=file.file.read(MAX_BYTES+1)
        r=process(data,file.filename or '')
        return {'filename':r.filename,'method':r.method,'engine':r.engine,'status':'needs_review' if r.issues else 'ready_for_review','document':r.document.model_dump(mode='json') if r.document else None,'issues':r.issues}
    except (ValueError,RuntimeError) as e: raise HTTPException(400,str(e)) from None
    except Exception: raise HTTPException(422,'Unable to extract document; check format or OCR installation.') from None
