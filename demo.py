import argparse,json
from pathlib import Path
from pipeline import process

if __name__=='__main__':
    parser=argparse.ArgumentParser(description='Extract a document locally without saving it')
    parser.add_argument('file',nargs='?',default='samples/01_invoice_valid.pdf')
    args=parser.parse_args(); path=Path(args.file); r=process(path.read_bytes(),path.name)
    print(json.dumps({'engine':r.engine,'method':r.method,'document':r.document.model_dump(mode='json') if r.document else None,'issues':r.issues,'status':'needs_review' if r.issues else 'ready_for_review'},indent=2))
