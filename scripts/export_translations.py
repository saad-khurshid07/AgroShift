"""Regenerate the native reviewer export from checked-in locale files."""
from pathlib import Path
import json,csv
folder=Path('frontend/src/locales')
langs='en ur pa sd ps skr bal'.split()
def load(code):
    def read(p):return json.loads((p/(code+'.json')).read_text(encoding='utf8'))
    return {**read(folder),'glossary':read(folder/'glossary')}
data={l:load(l) for l in langs}
with Path('docs/TRANSLATION_REVIEW.csv').open('w',encoding='utf-8-sig',newline='') as file:
    rows=csv.writer(file)
    rows.writerow(['namespace','source_key',*langs,'reviewer','corrections','status'])
    for ns,entries in data['en'].items():
        for key in entries:
            rows.writerow([ns,key,*[data[l].get(ns,{}).get(key,'') for l in langs],'','','unverified'])
for lang,d in data.items():print(lang,sum(map(len,d.values())))
