#!/usr/bin/env python3
"""Připraví úsporné WebP verze fotek. Spustit jen po přidání nebo výměně fotek: python3 fotky.py
Potřebuje knihovnu Pillow (pip install pillow). Původní JPG zůstávají beze změny.
Bez spuštění web funguje dál, jen se u nových fotek načte JPG."""
import hashlib,json
from pathlib import Path
from PIL import Image
Z=Path(__file__).parent
MENSI={'ulice':1200,**{c['slug']:600 for c in json.loads((Z/'obsah/clenove.json').read_text('utf-8')) if c['slug']!='jaroslav-derka'}}  # zmenšené verze pro srcset, fotka na šířku by v portrétní mřížce nestačila
seznam={}
for p in sorted([*Z.glob('img/*.jpg'),*Z.glob('img/alba/*/*-m.jpg')]):
    im=Image.open(p).convert('RGB');jpg=p.stat().st_size;w=p.with_suffix('.webp')
    im.save(w,'WEBP',quality=82,method=6)
    z={'otisk':hashlib.md5(p.read_bytes()).hexdigest()[:8],'w':im.width}
    if w.stat().st_size<jpg*.95: z['webp']=True
    else: w.unlink()   # WebP by nic neušetřil
    if p.parent.name=='img' and p.stem in MENSI:
        s=MENSI[p.stem];im.resize((s,round(im.height*s/im.width)),Image.LANCZOS).save(p.with_name(f'{p.stem}-{s}.webp'),'WEBP',quality=82,method=6);z['mensi']=s
    if len(z)>2: seznam[p.relative_to(Z).as_posix()]=z
(Z/'obsah/webp.json').write_text(json.dumps(seznam,indent=1,ensure_ascii=False)+'\n','utf-8')
print(len(seznam),'fotek má WebP')
