from pathlib import Path
import json, hashlib
root=Path(__file__).resolve().parent
data=root/'data'
sources=json.loads((data/'sources.json').read_text(encoding='utf-8-sig'))
docs=data/'documents'; docs.mkdir(exist_ok=True)
for s in sources:
 (docs/(s['id']+'.txt')).write_text(s['title']+'\n'+s['section']+'\n'+s['summary'],encoding='utf-8')
print('documents',len(sources))
