import json
from pathlib import Path
from decimal import Decimal
import streamlit as st
from pipeline import process
from database import records,save
from exporter import excel_bytes

st.set_page_config(page_title='DocIntel | Document Processing',page_icon='📄',layout='wide')
st.title('DocIntel — Intelligent Document Processing')
st.caption('Fasal Rahman P | AI engineering portfolio • Local demo, not a production accounting system')
engine=st.sidebar.radio('Extraction engine',['offline','gemini'],help='Offline uses labeled fields; Gemini sends extracted text to Google.')
consent=st.sidebar.checkbox('I authorize sending extracted document text to Gemini') if engine=='gemini' else True
st.sidebar.info('Use synthetic or authorized documents only. PDF and image limit: 10 MB; PDFs up to 10 pages.')
rows=records(); totals={}
for row in rows:
    totals[row['currency']]=totals.get(row['currency'],Decimal(0))+Decimal(row['total'])
a,b,c=st.columns(3); a.metric('Approved documents',len(rows)); b.metric('Currencies',len(totals)); c.metric('Engine',engine.title())
review,archive=st.tabs(['Extract & review','Approved records'])
with review:
    files=sorted(Path('samples').glob('*.pdf'))+sorted(Path('samples').glob('*.png'))
    source=st.radio('Document source',['Sample document','Upload file'],horizontal=True)
    if source=='Sample document':
        chosen=st.selectbox('Choose a sample',files,format_func=lambda p:p.name) if files else None
        data=chosen.read_bytes() if chosen else None; name=chosen.name if chosen else ''
    else:
        upload=st.file_uploader('PDF, PNG or JPG',type=['pdf','png','jpg','jpeg']); data=upload.getvalue() if upload else None; name=upload.name if upload else ''
    if st.button('Extract document',type='primary',disabled=not data or not consent):
        st.session_state.pop('result',None); st.session_state.pop('approved',None); st.session_state['review_confirmed']=False
        try:
            with st.spinner('Extracting and validating…'):
                result=process(data,name,engine)
            st.session_state.result=result
            st.session_state.editor=json.dumps(result.raw,indent=2,default=str)
        except Exception as e: st.error(str(e) if isinstance(e,(ValueError,RuntimeError)) else 'Extraction failed. Check file or OCR installation.')
    result=st.session_state.get('result')
    if result:
        st.subheader(f'Review: {result.filename}'); st.caption(f'{result.method} / {result.engine}')
        left,right=st.columns(2)
        with left: st.text_area('Source text',result.text,height=360,disabled=True,key='source_'+result.digest)
        with right:
            edited=st.text_area('Extracted JSON — edit if necessary',key='editor',height=360)
            reviewer=st.text_input('Reviewer name')
            confirmed=st.checkbox('I compared the extracted fields to the original document',key='review_confirmed')
            # Validate the currently visible edits on every rerun, not stale state.
            try:
                raw=json.loads(edited)
                issues=result.revalidate(raw) if isinstance(raw,dict) else ['JSON object required']
            except (ValueError,TypeError): issues=['Invalid JSON']
            if issues:
                st.warning('Needs review'); [st.write('• '+i) for i in issues]
            else: st.success('Business rules passed — human approval required')
            if st.button('Approve & save',disabled=bool(issues) or not confirmed or not reviewer.strip() or bool(st.session_state.get('approved'))):
                try:
                    rec_id=save(result,reviewer); st.session_state.approved=rec_id; st.rerun()
                except ValueError as e: st.error(str(e))
            if st.session_state.get('approved'): st.success(f"Saved record #{st.session_state.approved}")
with archive:
    if rows:
        st.dataframe(rows,use_container_width=True,hide_index=True)
        st.subheader('Approved totals by currency')
        st.table([{'Currency':k,'Total':str(v)} for k,v in sorted(totals.items())])
        st.download_button('Download Excel',excel_bytes(rows),'approved_documents.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        st.download_button('Download JSON',json.dumps(rows,indent=2),'approved_documents.json','application/json')
    else: st.info('No approved documents yet. Process a sample to get started.')
