from dataclasses import dataclass
from hashlib import sha256
from pydantic import ValidationError
from schemas import Document
from extractor import extract_text, offline_extract
from gemini_client import gemini_extract
from validator import check, INJECTION

@dataclass
class Result:
    filename: str
    digest: str
    text: str
    method: str
    engine: str
    raw: dict
    document: Document | None
    issues: list[str]

    def revalidate(self, raw):
        self.raw=raw
        try:
            self.document=Document.model_validate(raw)
            self.issues=check(self.document,self.text)
        except ValidationError as exc:
            self.document=None
            self.issues=[f"{'.'.join(map(str,e['loc']))}: {e['msg']}" for e in exc.errors()]
        return self.issues

def process(data,filename,engine='offline'):
    if engine not in ('offline','gemini'): raise ValueError('Unknown extraction engine')
    text,method=extract_text(data,filename)
    # Obvious injection is not forwarded to an LLM. Regex is only a heuristic.
    if INJECTION.search(text):
        raw=offline_extract(text); used='offline (blocked suspicious text)'
    else:
        raw=gemini_extract(text) if engine=='gemini' else offline_extract(text); used=engine
    result=Result(filename,sha256(data).hexdigest(),text,method,used,raw,None,[])
    result.revalidate(raw)
    return result
