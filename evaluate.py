import json
from pathlib import Path
from rag import search
root=Path(__file__).resolve().parent
cases=json.loads((root/'tests'/'cases.json').read_text(encoding='utf-8-sig'))
hits=0; results=[]
for c in cases:
 found=search(c['question'],top_k=5,threshold=0.25)
 ok=any(x['document_id']==c['expected_document_id'] for x in found)
 hits+=int(ok)
 results.append(dict(c,hit=ok,actual=[x['document_id'] for x in found]))
from rag import INDEX
backend=(INDEX/'backend.txt').read_text(encoding='utf-8').strip()
report={'backend':backend,'total':len(cases),'hits':hits,'hit_at_5':hits/len(cases),'results':results}
(root/'evaluation_report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
print(f'Hit@5: {hits}/{len(cases)} = {hits/len(cases):.1%}')

