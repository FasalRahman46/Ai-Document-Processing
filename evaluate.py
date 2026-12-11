from pathlib import Path
import json
from pipeline import process
EXPECTED={'01_invoice_valid':True,'02_receipt_valid':True,'03_purchase_order':True,'04_bad_total':False,'05_missing_currency':False,'06_suspicious':False,'07_unsupported_currency':False,'08_scanned_receipt':True}

def run():
    results=[]
    for p in sorted(Path('samples').iterdir()):
        if p.stem not in EXPECTED: continue
        try:
            r=process(p.read_bytes(),p.name); ready=not r.issues
            results.append({'file':p.name,'expected_ready':EXPECTED[p.stem],'actual_ready':ready,'passed':ready==EXPECTED[p.stem],'issues':r.issues})
        except Exception as e: results.append({'file':p.name,'passed':False,'error':str(e)})
    return {'evaluated':len(results),'passed':sum(r['passed'] for r in results),'results':results}
if __name__=='__main__':
    report=run(); print(json.dumps(report,indent=2)); Path('outputs').mkdir(exist_ok=True); Path('outputs/evaluation.json').write_text(json.dumps(report,indent=2)); raise SystemExit(0 if report['passed']==report['evaluated'] and report['evaluated']==len(EXPECTED) else 1)
