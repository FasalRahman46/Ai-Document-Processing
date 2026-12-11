from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

HEADERS=['id','filename','engine','reviewer','approved_at','document_type','number','document_date','vendor','customer','currency','subtotal','vat','total']

def excel_bytes(rows):
    wb=Workbook(); ws=wb.active; ws.title='Approved documents'; ws.append(HEADERS)
    for cell in ws[1]:
        cell.font=Font(bold=True,color='FFFFFF'); cell.fill=PatternFill('solid',fgColor='174B64')
    for row in rows:
        values=[]
        for k in HEADERS:
            v=row.get(k)
            if k in ('subtotal','vat','total') and v is not None: v=float(v)
            elif isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')): v="'"+v
            values.append(v)
        ws.append(values)
        for cell in ws[ws.max_row][-3:]: cell.number_format='#,##0.00'
    for idx,k in enumerate(HEADERS,1): ws.column_dimensions[get_column_letter(idx)].width=24 if k in ('filename','vendor','customer','approved_at') else 18
    ws.freeze_panes='A2'; ws.auto_filter.ref=ws.dimensions
    out=BytesIO(); wb.save(out); return out.getvalue()
