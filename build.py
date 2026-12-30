#!/usr/bin/env python3
"""Sestaví celý web ze složek obsah/ a sablony/. Spuštění: python3 build.py
Pro ostrý web: python3 build.py --ostre (povolí vyhledávače)."""
import json,re,sys,html,hashlib,struct
from pathlib import Path
from datetime import date,datetime,timezone
from zoneinfo import ZoneInfo
PRAHA=ZoneInfo('Europe/Prague')
Z=Path(__file__).parent
OSTRE='--ostre' in sys.argv
VER={f:hashlib.md5((Z/f).read_bytes()).hexdigest()[:8] for f in('styl.css','web.js')}  # po změně si prohlížeč stáhne nový soubor
WEB='https://zahumenistreetband.cz/'
NAHLED='https://hermarek-80.github.io/zahumeni-street-band-web/'
OBRAZY=WEB if OSTRE else NAHLED   # náhledové obrázky pro sdílení musí ležet tam, kde web právě běží
STARE=WEB+'wp-content/uploads/'   # alba z let 2024 a 2025 zůstávají na hostingu
data=lambda n:json.loads((Z/'obsah'/f'{n}.json').read_text('utf-8'))
K,REP,ALBA,CLEN=data('koncerty'),data('repertoar'),data('alba'),data('clenove')
K.sort(key=lambda k:(k['datum'],k['cas'].zfill(5)),reverse=True)
DNES=datetime.now(PRAHA).date().isoformat()
MES='ledna února března dubna května června července srpna září října listopadu prosince'.split()
DNY='pondělí úterý středa čtvrtek pátek sobota neděle'.split()
E=lambda t:html.escape(t,quote=False)
A=lambda t:html.escape(t,quote=True)
D=lambda k:date.fromisoformat(k['datum'])
kratce=lambda k:f"{D(k).day}. {D(k).month}."
dlouze=lambda k:f"{D(k).day}. {MES[D(k).month-1]} {D(k).year}"
def zacatek(k):
    """Začátek koncertu v pražském čase včetně letního času, nebo None, když čas neznáme. U dvou časů platí první."""
    m=re.match(r'(\d{1,2}):(\d\d)',k['cas'])
    return datetime(D(k).year,D(k).month,D(k).day,int(m[1]),int(m[2]),tzinfo=PRAHA) if m else None

def rozmery(p):
    """Šířka a výška JPG ze souboru, bez dalších knihoven."""
    b=(Z/p).read_bytes();i=2
    while i<len(b):
        znacka,delka=b[i+1],struct.unpack('>H',b[i+2:i+4])[0]
        if 0xC0<=znacka<=0xCF and znacka not in(0xC4,0xC8,0xCC): v,s=struct.unpack('>HH',b[i+5:i+9]);return s,v
        i+=2+delka
    raise ValueError(p)

# WebP připravuje fotky.py. Když se JPG od té doby změnil, použije se raději JPG.
WEBP={p:z for p,z in data('webp').items() if (Z/p).exists() and hashlib.md5((Z/p).read_bytes()).hexdigest()[:8]==z['otisk']}
SIZES={'ulice':'(max-width: 820px) 125vw, 1700px'}   # ostatní zmenšeniny jsou portréty v mřížce členů
def webp(t):
    """Ve značkách <img> vymění JPG za WebP. Odkazy na velké fotky a obrázky pro sdílení zůstávají v JPG."""
    def znacka(m):
        x=m[0]
        if 'srcset=' not in x and (s:=re.search(r'src="([^"]*?)(img/([\w-]+)\.jpg)"',x)) and (z:=WEBP.get(s[2],{})).get('mensi') and (s[3] in SIZES or 'data-mrizka' in x):
            R,p,n=s.groups();velka=p[:-3]+('webp' if z.get('webp') else 'jpg')
            x=x.replace(s[0],f'{s[0]} srcset="{R}img/{n}-{z["mensi"]}.webp {z["mensi"]}w, {R}{velka} {z["w"]}w" sizes="{SIZES.get(n,"(max-width: 820px) 50vw, 25vw")}"')
        x=x.replace(' data-mrizka','')
        return re.sub(r'(img/[\w/-]+)\.jpg',lambda q:q[1]+'.webp' if WEBP.get(q[0],{}).get('webp') else q[0],x)
    return re.sub(r'<img\b[^>]*>',znacka,t)
VEN=' target="_blank" rel="noopener"'

def nb(t):
    """Pevné mezery po jednopísmenných slovech, v datech a u čísel. Mění jen text, ne značky."""
    def u(x):
        for _ in 0,1: x=re.sub(r'(^|[\s(„>\u00a0;])([vkszouaiVKSZOUAI]) (?=\S)','\\1\\2\u00a0',x)
        x=re.sub(r'(\d\.) (?=\d|%s)'%'|'.join(MES),'\\1\u00a0',x)
        return re.sub(r'(\d) (?=(let|skladeb|fotek|Kč|vystoupení)\b)','\\1\u00a0',x)
    p=re.split(r'(<(?:script|style)\b.*?</(?:script|style)>|<[^>]+>)',t,flags=re.S)
    return ''.join(x if x.startswith('<') else u(x) for x in p)

MENU=[('kdy-hrajeme/','Koncerty'),('o-nas/','Kapela'),('repertoar/','Repertoár'),('ep-na-prahu-new-orleans/','EP'),('videos/','Foto a video'),('pro-poradatele/','Pro pořadatele'),('kontakt/','Kontakt')]
KAPELA={"@type":"MusicGroup","@id":WEB+"#kapela","name":"Záhumení Street Band","url":WEB,"genre":["Dixieland","Tradiční jazz"],"foundingDate":"2019-12","foundingLocation":{"@type":"Place","name":"Hvozdná"},"image":WEB+"img/louka-1200.jpg","logo":WEB+"img/logo-512.png","email":"info@zahumenistreetband.cz","telephone":"+420777574679","member":[{"@type":"Person","name":c['jmeno']} for c in CLEN],"sameAs":["https://www.facebook.com/zahumenistreetband","https://www.instagram.com/zahumenistreetband/","https://www.youtube.com/@zahumenistreetband","https://open.spotify.com/artist/1hV2CBHR0K5Xvs3EnWrGv3","https://music.apple.com/cz/artist/1833264790"]}
STRANKY=[]
def stranka(cesta,titul,popis,obsah,sekce='',ld=None,obraz='img/louka-1200.jpg',popis_obr='Sedm členů kapely s nástroji na louce nad Hvozdnou',rozmer=None,trida='pod',index=True):
    R='../'*cesta.count('/') or './'
    if cesta=='404.html': R='/' if OSTRE else '/zahumeni-street-band-web/'
    nav=''.join(f'<a href="{R}{h}"'+(' aria-current="page"' if h==cesta else ' class="tu"' if h==sekce else '')+f'>{n}</a>' for h,n in MENU)
    ld=[KAPELA]+(ld or []) if cesta in('','o-nas/') else (ld or [])
    robots='' if OSTRE and index else '<meta name="robots" content="noindex">\n'
    obr=obraz if obraz.startswith('http') else OBRAZY+obraz
    sirka,vyska=rozmer or rozmery(obraz)
    karta='summary_large_image' if sirka>vyska*1.2 else 'summary'   # fotky na výšku a čtverec by velká karta ořízla
    t=f'''<!doctype html>
<html lang="cs">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{E(titul)}</title>
<meta name="description" content="{A(popis)}">
{robots}<link rel="canonical" href="{WEB}{cesta}">
<meta property="og:type" content="website"><meta property="og:locale" content="cs_CZ"><meta property="og:site_name" content="Záhumení Street Band">
<meta property="og:title" content="{A(titul)}"><meta property="og:description" content="{A(popis)}"><meta property="og:url" content="{WEB}{cesta}"><meta property="og:image" content="{obr}"><meta property="og:image:width" content="{sirka}"><meta property="og:image:height" content="{vyska}"><meta property="og:image:alt" content="{A(popis_obr)}">
<meta name="twitter:card" content="{karta}"><meta name="twitter:title" content="{A(titul)}"><meta name="twitter:description" content="{A(popis)}"><meta name="twitter:image" content="{obr}"><meta name="twitter:image:alt" content="{A(popis_obr)}">
<meta name="theme-color" content="#0b0b0b">
<link rel="icon" type="image/png" sizes="96x96" href="{R}img/ikona-96.png">
<link rel="apple-touch-icon" href="{R}img/apple-touch-icon.png">
<link rel="preload" href="{R}fonts/raleway-latin.woff2" as="font" type="font/woff2" crossorigin>
<link rel="stylesheet" href="{R}styl.css?{VER['styl.css']}">
{'<script type="application/ld+json">'+json.dumps({"@context":"https://schema.org","@graph":ld},ensure_ascii=False)+'</script>' if ld else ''}
</head>
<body class="{trida}">
<a class="preskocit" href="#obsah">Přejít na obsah</a>
<header>
<a class="znak" href="{R}" aria-label="Záhumení Street Band, úvod"><img src="{R}img/logo.svg" width="150" height="148" alt=""></a>
<a class="tel" href="tel:+420777574679">Zavolat</a>
<button class="menu" type="button" aria-expanded="false" aria-controls="menu">Menu</button>
<nav class="nav" id="menu" aria-label="Hlavní menu">{nav}</nav>
</header>
<main id="obsah">
{obsah}
</main>
<footer>
<a href="{R}" aria-label="Úvod"><img loading="lazy" src="{R}img/logo.svg" alt="Záhumení Street Band" width="130" height="128"></a>
<p>Marek Herman, manažer<br><a href="tel:+420777574679">777 574 679</a><br><a href="mailto:info@zahumenistreetband.cz">info@zahumenistreetband.cz</a></p>
<nav aria-label="Sociální sítě"><a href="https://www.facebook.com/zahumenistreetband"{VEN}>Facebook</a><a href="https://www.instagram.com/zahumenistreetband/"{VEN}>Instagram</a><a href="https://www.youtube.com/@zahumenistreetband/videos"{VEN}>YouTube</a><a href="https://open.spotify.com/artist/1hV2CBHR0K5Xvs3EnWrGv3"{VEN}>Spotify</a></nav>
</footer>
<script src="{R}web.js?{VER['web.js']}"></script>
</body>
</html>
'''.replace('{R}',R)
    t=re.sub(r'(</(?:a|dt|dd|li|h2|h3)>)(?=<(?:a|dt|dd|li|p|ol)\b)',r'\1 ',t)  # mezery pro čtečky a vyhledávače
    f=Z/(cesta if cesta.endswith('.html') else cesta+'index.html');f.parent.mkdir(parents=True,exist_ok=True);f.write_text(nb(webp(t)).replace('777 574 679','777\u00a0574\u00a0679'),'utf-8')
    if cesta!='404.html': STRANKY.append(cesta)

def url(p): return ('{R}'+p if p.startswith('img/') else STARE+p)
def yt(i,t): return f'<iframe data-video loading="lazy" src="https://www.youtube-nocookie.com/embed/{i}?rel=0&amp;playsinline=1&amp;enablejsapi=1" title="{A(t)}" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen referrerpolicy="strict-origin-when-cross-origin"></iframe>'
def galerie(a,kolik=None,od=0):
    fs=a['fotky'] if kolik is None else [a['fotky'][a['titulni']]]+[f for i,f in enumerate(a['fotky']) if i!=a['titulni']][:kolik-1]
    return '<div class="fotky">'+''.join(f'<a href="{url(f["foto"])}" style="--p:{f["w"]/f["h"]:.3f}"><img loading="lazy" src="{url(f["nahled"])}" width="{f["w"]}" height="{f["h"]}" alt="{A(a["nazev"])}, {A(a["kdy"])}, fotka {i}"></a>' for i,f in enumerate(fs,1))+'</div>'
AL={a['slug']:a for a in ALBA}
soukroma=lambda k:re.match(r'(Soukrom|Svatba|Firemní)',k['nazev'])
detail=lambda k:'event/'+(k.get('detail') or k['odkaz'])+'/' if k.get('detail') or k.get('odkaz') else 'photo-album/'+k['album']+'/' if k.get('album') else ''

# --- úvod
bud=[k for k in reversed(K) if k['datum']>=DNES]
radek=lambda k:f'<li data-den="{k["datum"]}"><b>{kratce(k)} <small>{D(k).year}</small></b> <strong><a href="{{R}}{detail(k)}">{E(k["nazev"])}</a></strong> <span>{E(k["misto"])}{", "+k["cas"] if k["cas"] else ""}</span></li>' if detail(k) else f'<li data-den="{k["datum"]}"><b>{kratce(k)} <small>{D(k).year}</small></b> <strong>{E(k["nazev"])}</strong> <span>{E(k["misto"])}{", "+k["cas"] if k["cas"] else ""}</span></li>'
stranka('','Záhumení Street Band, dixieland z Hvozdné','Dixielandová kapela z Hvozdné u Zlína. Tradiční jazz na svatbách, plesech, festivalech a firemních akcích.',(Z/'sablony/uvod.html').read_text('utf-8').replace('{{KONCERTY}}','\n'.join(map(radek,bud))),trida='uvodni')

# --- koncerty
def velky(k): return f'<li data-den="{k["datum"]}"><b>{kratce(k)} <small>{DNY[D(k).weekday()]} {D(k).year}</small></b><div><h2>'+(f'<a href="{{R}}{detail(k)}">{E(k["nazev"])}</a>' if detail(k) else E(k['nazev']))+f'</h2><p>{E(k["misto"])}{", "+k["cas"] if k["cas"] else ""}</p></div></li>'
def maly(k): return f'<li data-den="{k["datum"]}"><b>{kratce(k)}</b> <span>'+(f'<a href="{{R}}{detail(k)}">{E(k["nazev"])}</a>' if detail(k) else E(k['nazev']))+f'</span> <span>{E(k["misto"])}</span></li>'
roky=[]
for r in sorted({k['datum'][:4] for k in K if k['datum']<DNES},reverse=True):
    roky.append(f'<section class="rok" data-rok="{r}"><h3>{r}</h3><ol>'+'\n'.join(maly(k) for k in K if k['datum'][:4]==r and k['datum']<DNES)+'</ol></section>')
def ldk(k):
    d={"@type":"MusicEvent","name":f"Záhumení Street Band: {k['nazev']}","startDate":z.isoformat() if (z:=zacatek(k)) else k['datum'],"eventAttendanceMode":"https://schema.org/OfflineEventAttendanceMode","location":{"@type":"Place","name":k['misto'],"address":k['misto']},"performer":{"@type":"MusicGroup","name":"Záhumení Street Band","url":WEB},"image":WEB+"img/louka-1200.jpg"}
    if k['datum']>=DNES: d['eventStatus']='https://schema.org/EventScheduled'   # pro odehrané akce Schema.org žádný stav nemá, poznají se podle startDate
    if k.get('detail'): d['url']=WEB+'event/'+k['detail']+'/'
    return d
stranka('kdy-hrajeme/','Kdy hrajeme, koncerty Záhumení Street Band','Termíny koncertů dixielandové kapely Záhumení Street Band a přehled míst, kde jsme už hráli.',f'''<section class="terminy">
<h1>Kdy hrajeme</h1>
<ol>{''.join(map(velky,bud))}</ol>
<p class="zadny" hidden>Další termíny právě připravujeme.</p>
</section>
<section class="archiv">
<div class="archiv-uvod"><h2>Kde jsme hráli</h2><p>Přes sto vystoupení za sedm let. U podtržených najdete fotky a podrobnosti.</p></div>
{''.join(roky)}
</section>
<template id="budouci">{''.join(map(maly,bud))}</template>''',ld=[ldk(k) for k in bud])

for k in K:
    if not k.get('detail'): continue
    minule=k['datum']<DNES;a=AL.get(k.get('album'))
    dalsi=[x for x in bud if x is not k][:3]
    ics=''
    if not minule:
        utc=lambda t:t.astimezone(timezone.utc).strftime('%Y%m%dT%H%M%SZ');od=zacatek(k)
        c='DTSTART:'+utc(od) if od else 'DTSTART;VALUE=DATE:'+k['datum'].replace('-','')
        cist=lambda t:re.sub(r'([\\;,])',r'\\\1',t)
        p=Z/'event'/k['detail'];p.mkdir(parents=True,exist_ok=True)
        (p/'koncert.ics').write_text('\r\n'.join(['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Zahumeni Street Band//CS','BEGIN:VEVENT',f"UID:{k['detail']}@zahumenistreetband.cz",'DTSTAMP:'+utc(datetime.now(timezone.utc)),c]+(['DURATION:PT2H'] if od else [])+["SUMMARY:Záhumení Street Band: "+cist(k['nazev']),'LOCATION:'+cist(k['misto']),f"URL:{WEB}event/{k['detail']}/",'END:VEVENT','END:VCALENDAR','']),'utf-8',newline='')
        ics=f'<a class="jenbud" href="koncert.ics">Přidat do kalendáře</a>'
    al=''
    for s in (k.get('album'),):
        if not s: continue
        b=AL[s];cele=b['kdy'][-4:]==k['datum'][:4];foto='Foto: '+E(b['foto']) if b.get('foto') else ''
        if cele: al+=f'<div class="album-pas"><h2>Fotky</h2>{"<p>"+foto+"</p>" if foto else ""}</div>{galerie(b)}'
        else: al+=f'<div class="album-pas"><h2>Fotky z minula</h2><p>{E(b["nazev"])}, {b["kdy"]}. <a href="{{R}}photo-album/{s}/">Celé album, {len(b["fotky"])} fotek</a>{"<br>"+foto if foto else ""}</p></div>{galerie(b,6)}'
    stranka(f'event/{k["detail"]}/',f'{k["nazev"]}, {dlouze(k)}',f'Záhumení Street Band: {k["nazev"]}, {k["misto"]}, {dlouze(k)}{" od "+k["cas"] if k["cas"] else ""}. {k["text"]}',f'''<article class="akce" data-den="{k['datum']}">
<p class="kdy"><b>{kratce(k)}</b> {D(k).year}, {DNY[D(k).weekday()]}{"<br>od "+k["cas"] if k["cas"] else ""}</p>
<div><h1>{E(k['nazev'])}</h1><p class="kde">{E(k['misto'])}</p><p>{E(k['text'])}</p><p class="odkazy">{ics}<a href="{{R}}kdy-hrajeme/">Všechny koncerty</a></p></div>
</article>
{f'<div class="akce-video">{yt(k["video"],k["nazev"])}</div>' if k.get('video') else ''}
{f'<section class="akce-fotky">{al}</section>' if al else ''}
{f'<section class="koncerty dalsi"><h2>Další termíny</h2><div><ol>{"".join(map(radek,dalsi))}</ol></div></section>' if dalsi else ''}''',sekce='kdy-hrajeme/',ld=[ldk(k)])

# --- kapela
stranka('o-nas/','O kapele, Záhumení Street Band z Hvozdné','Jak vznikla dixielandová kapela z Hvozdné u Zlína, kdo v ní hraje a co má za sebou.',f'''<section class="onas">
<div><h1>Dali jsme se dohromady kvůli hudbě, kterou kolem nás nikdo neposlouchal</h1>
<p>Kapelník David Dominik začínal v dechovce a k tradičnímu jazzu se dostal náhodou. V prosinci 2019 dal na popud tehdejšího učitele hudby Jaroslava Derky dohromady dixielandovou kapelu. Pojmenovali jsme ji po ulici Záhumení ve Hvozdné.</p>
<p>Někteří z nás se znají už od školky a šest z osmi členů pochází přímo z Hvozdné. Většinu skladeb pro nás David aranžuje přímo na míru.</p>
<p>Hrajeme Spencera Williamse a Duka Ellingtona, věci, které proslavil Louis Armstrong nebo Original Dixieland Jazz Band, a k tomu Jaroslava Ježka, Jana Hammera a Ivana Mládka.</p></div>
<img src="{{R}}img/dechy.jpg" width="1300" height="1950" alt="Trubky, klarinet, pozoun a suzafon na pódiu Sono Centra v Brně">
</section>
<section class="cesta">
<h2>Od prvních sedmi hraní ke stovce</h2>
<ol>
<li><b>2019</b><p>V prosinci zakládáme kapelu.</p></li>
<li><b>2020</b><p>V únoru hrajeme poprvé, na soukromé oslavě. První veřejné vystoupení máme 28. června na zahradě u fary ve Hvozdné. Bez ozvučení a s nejmladším členem, kterému bylo třináct. Do konce září jich stihneme sedm.</p></li>
<li><b>2022</b><p>V září si jedeme jen tak zahrát na kolonádu do Luhačovic. Od té doby nás tam zvou každý rok.</p></li>
<li><b>2024</b><p>V listopadu natáčíme ve zlínském Studiu V první EP.</p></li>
<li><b>2025</b><p>V restauraci Na Pinduli potkáváme Ivana Mládka a zpívá s námi Brno je zlatá loď. V srpnu křtíme ve Hvozdné <a href="{{R}}ep-na-prahu-new-orleans/">EP Na Prahu New Orleans</a>.</p></li>
<li><b>2026</b><p>V dubnu hrajeme na Mládkově <a href="{{R}}event/vernisaz-ivan-mladek/">vernisáži v Praze</a>, v červenci podruhé na <a href="{{R}}event/letni-koncert-zahumeni-street-band/">Lovce</a> a v říjnu na <a href="{{R}}event/kristian-sebek-a-slawinski-orchestra-na-turne/">turné s Kristiánem Šebkem</a>. Téhož měsíce máme za sebou sté vystoupení. Pro Divadlo Hvozdná natáčíme hudbu k inscenaci Je třeba zabít Sekala.</p></li>
</ol>
</section>
<section class="kdo" id="clenove">
<h2>Kdo hraje</h2>
<ul>{''.join(f'<li><a href="{{R}}o-nas/{c["slug"]}/"><img data-mrizka loading="lazy" src="{{R}}img/{c["slug"]}.jpg" width="{rozmery(f"img/{c['slug']}.jpg")[0]}" height="{rozmery(f"img/{c['slug']}.jpg")[1]}" alt="{A(c["jmeno"])}"><strong>{E(c["jmeno"])}</strong> <span>{E(c["nastroj"])}</span></a></li>' for c in CLEN)}</ul>
</section>''')
for c in CLEN:
    stranka(f'o-nas/{c["slug"]}/',f'{c["jmeno"]}, {c["nastroj"]}',f'{c["jmeno"]} ({c["nastroj"]}) ze Záhumení Street Band: jak se dostal k nástroji, co rád hraje a na který koncert vzpomíná.',f'''<article class="clen">
<img src="{{R}}img/{c['slug']}.jpg" width="{rozmery(f'img/{c["slug"]}.jpg')[0]}" height="{rozmery(f'img/{c["slug"]}.jpg')[1]}" alt="{A(c['jmeno'])}, {A(c['nastroj'])}"{' class="sirsi"' if c['slug']=='jaroslav-derka' else ''}>
<div><p class="nastroj">{E(c['nastroj'][0].upper()+c['nastroj'][1:])}</p><h1>{E(c['jmeno'])}</h1>
{''.join(f'<h2>{E(q["o"])}</h2><p>{E(q["r"])}</p>' for q in c['odpovedi'])}
<p class="vedle"><a href="{{R}}o-nas/#clenove">Zpět na seznam členů</a></p></div>
</article>''',sekce='o-nas/',obraz=f'img/{c["slug"]}.jpg',popis_obr=f'{c["jmeno"]}, {c["nastroj"]}')

# --- repertoár
pocet=sum(len(g['skladby']) for g in REP)
stranka('repertoar/','Repertoár, tradiční jazz a české písničky','Skladby, které hraje Záhumení Street Band: klasika z New Orleans, swing, Ježek i Mládek.',f'''<section class="rep">
<div class="rep-uvod"><h1>Co hrajeme</h1><p>Máme nacvičeno {pocet} skladeb a pořád přidáváme. Většinu aranžuje David Dominik. U skladeb se zlatým odkazem si můžete rovnou poslechnout naši nahrávku.</p></div>
{''.join(f'<section><h2>{E(g["skupina"])}</h2><ol>'+''.join(f'<li><strong{" class=dlouhy" if len(x["nazev"])>36 else ""}>{E(x["nazev"])}</strong> <span>{E(x["autor"])}{", " if x["autor"] and x["rok"] else ""}{x["rok"]}</span>'+(f' <a href="https://www.youtube.com/watch?v={A(x["youtube"])}"{VEN} aria-label="Poslechnout {A(x["nazev"])}">Poslechnout</a>' if x['youtube'] else '')+'</li>' for x in g['skladby'])+'</ol></section>' for g in REP)}
</section>''')

# --- EP
u=(Z/'sablony/uvod.html').read_text('utf-8');ep=re.search(r'<section id="ep".*?</section>',u,re.S).group(0)
ep=re.sub(r'<h2>(.*?)</h2>',r'<h1>\1</h1>',ep,count=1);ep=re.sub(r'<p>Naše první EP.*?</p>','<p>Naše první EP. Pět skladeb, čtrnáct minut. Vyberte skladbu a hned ji uslyšíte.</p>',ep,flags=re.S);ep=ep.replace('<h3>Poslechnout jinde</h3>','<h2 class="jinde">Poslechnout jinde</h2>');ep=re.sub(r'\n<p><a href="\{R\}ep-na.*?</p>','',ep)
stranka('ep-na-prahu-new-orleans/','Na Prahu New Orleans, EP Záhumení Street Band','První EP dixielandové kapely z Hvozdné. Pět skladeb k poslechu, Spotify, Apple Music, Tidal a YouTube.',ep+f'''
<section class="vznik">
<img loading="lazy" src="{{R}}img/lovka-2025.jpg" width="1600" height="992" alt="David Dominik zpívá na křtu EP v areálu Lovka">
<div><h2>Jak EP vzniklo</h2>
<p>Natočili jsme ho v listopadu 2024 ve zlínském Studiu V a pokřtili 1. srpna 2025 v areálu Lovka ve Hvozdné. Ve stejném studiu nahrávali i Mňága a Žďorp, Buty nebo AG Flek. Kmotry EP jsou ředitel ZUŠ Morava Libor Mikl a starosta Hvozdné Josef Říha. <a href="{{R}}event/krest-alba-na-prahu-new-orleans/">Fotky z křtu</a></p>
<dl><dt>Hrají</dt><dd>David Dominik, Martin Cuřín, Jaroslav Chlud, Kryštof Březík, Tomáš Kozmík, Štěpán Dominik, Marek Herman ml., Jaroslav Derka j. h.</dd><dt>Zvuk</dt><dd>Marcel Gabriel, Studio V</dd><dt>Mastering</dt><dd>Adam Karlík, Studio SONO</dd></dl></div>
</section>''',obraz='img/obal.jpg',popis_obr='Obal EP Na Prahu New Orleans',ld=[{"@type":"MusicAlbum","name":"Na Prahu New Orleans","albumReleaseType":"https://schema.org/EPRelease","datePublished":"2025","byArtist":{"@type":"MusicGroup","name":"Záhumení Street Band","url":WEB},"image":WEB+"img/obal.jpg","track":[{"@type":"MusicRecording","name":n} for n in ("Sweet Sue / Trochu v hlavě mám","Mackie Messer","Down By the Riverside","Starej pán","Tiger Rag")]}])

# --- foto a video
V=[('Oqnxk0VYUdI','Marnivá sestřenice','Letní koncert na Lovce, červenec 2026'),('QkJVj3fCU-U','Až nám bude dvakrát tolik','Letní koncert na Lovce, červenec 2026'),('LISwvfaxLUM','V Sono Centru Brno','Turné s Kristiánem Šebkem, říjen 2026'),('YBv7iDwkvSM','Tiger Rag','Natáčení ve zlínském Studiu V'),('TmAZvMRVC4U','Kdo jsme a jak kapela vznikla','Natočeno se ZUŠ Morava')]
def karta(a):
    f=a['fotky'][a['titulni']];return f'<li><a href="{{R}}photo-album/{a["slug"]}/"><img loading="lazy" src="{url(f["nahled"])}" width="{f["w"]}" height="{f["h"]}" alt=""><strong>{E(a["nazev"])}</strong> <span>{a["kdy"]}, {len(a["fotky"])} fot{"ky" if len(a["fotky"])<5 else "ek"}</span></a></li>'
stranka('videos/','Foto a video, Záhumení Street Band','Videa z koncertů a ze studia a fotky z vystoupení dixielandové kapely Záhumení Street Band.',f'''<section class="filmy">
<h1>Foto a video</h1>
<div>{''.join(f'<figure>{yt(i,t)}<figcaption>{E(t)} <span>{E(p)}</span></figcaption></figure>' for i,t,p in V)}</div>
</section>
<section class="alba" id="fotky"><h2>Fotky</h2><ul>{''.join(map(karta,ALBA))}</ul></section>''')
for i,a in enumerate(ALBA):
    n=ALBA[(i+1)%len(ALBA)];f=a['fotky'][a['titulni']];mistni=f['foto'].startswith('img/')
    stranka(f'photo-album/{a["slug"]}/',f'{a["nazev"]}, fotky',f'Fotky Záhumení Street Band: {a["nazev"]}, {a["kdy"]}.',f'''<section class="album"><div class="album-uvod"><h1>{E(a['nazev'])}</h1><p>{a['kdy']}</p>{'<p>Foto: '+E(a['foto'])+'</p>' if a.get('foto') else ''}</div>{galerie(a)}<p class="odkazy"><a href="{{R}}photo-album/{n['slug']}/">Další album: {E(n['nazev'])}</a><a href="{{R}}videos/#fotky">Všechna alba</a></p></section>''',sekce='videos/',obraz=f['foto'] if mistni else url(f['nahled']),popis_obr=f'{a["nazev"]}, {a["kdy"]}',rozmer=None if mistni else (f['w'],f['h']))

# --- pro pořadatele
stranka('pro-poradatele/','Pro pořadatele, dixieland na vaši akci','Dixielandová kapela na městské slavnosti, festivaly, svatby, plesy a firemní akce. Kontakt, stage plán, logo a fotky.',f'''<section class="porad">
<div><h1>Dixieland na vaši akci</h1>
<p class="velky">Hrajeme na městských slavnostech, festivalech, firemních akcích, svatbách, plesech i soukromých oslavách. Na pódiu, v průvodu i na ulici.</p>
<p>Napište nám datum, místo a co chystáte. Ozve se vám manažer kapely Marek Herman a domluví s vámi program i cenu.</p>
<p class="kontakt"><a class="tel-velky" href="tel:+420777574679">777 574 679</a> <a href="mailto:info@zahumenistreetband.cz">info@zahumenistreetband.cz</a></p>
<div class="stahnout"><h2>Ke stažení</h2><ul>
<li><a href="https://drive.google.com/drive/folders/1krxPISIWcUtWBqLEAdXEu13V9wKZUXGO?usp=sharing"{VEN}>Logo kapely</a></li>
<li><a href="https://drive.google.com/drive/folders/1yerjWkvu9x0QzGDzNB2KGl9AsWBo8WBE?usp=sharing"{VEN}>Promo fotky kapely</a></li>
<li><a href="{{R}}soubory/stage-plan-zsb-2026.pdf"{VEN}>Stage plán pro zvukaře</a></li></ul></div></div>
<img src="{{R}}img/megafon.jpg" width="1000" height="1275" alt="Trumpetista s megafonem v předsálí">
</section>
<section class="fakta" aria-label="Informace o vystoupení">
<dl><dt>Obsazení</dt><dd>Pozoun, dvě trumpety, klarinet, tuba, banjo, klavír a bicí.</dd>
<dt>Program</dt><dd>Hodina, dvě nebo tři. Vybíráme z více než 40 skladeb podle typu akce i publika. <a href="{{R}}repertoar/">Náš repertoár</a></dd>
<dt>Zvuk</dt><dd>Ozvučení můžeme zajistit sami. Disponujeme vlastní aparaturou pro ozvučení menších akcí a oslav. Pokud máte vlastního zvukaře, zde je <a href="{{R}}soubory/stage-plan-zsb-2026.pdf"{VEN}>stage plán ke stažení</a>.</dd>
<dt>Kde jsme hráli</dt><dd>Sono Centrum Brno, Parkhotel Plzeň, Galerie Portheimka v Praze, Městské divadlo Zlín, Kongresové centrum Zlín, FEDO Zlín, Barum Czech Rally Zlín, Otevírání pramenů Luhačovice, Valašské záření Vsetín a další. <a href="{{R}}kdy-hrajeme/">Kompletní přehled koncertů</a></dd></dl></section>''')

# --- kontakt
stranka('kontakt/','Kontakt, Záhumení Street Band','Kontakt na manažera kapely Záhumení Street Band: Marek Herman, 777 574 679, info@zahumenistreetband.cz.',f'''<section class="kon"><h1>Kontakt</h1>
<div><p>Marek Herman, manažer kapely</p><p><a class="tel-velky" href="tel:+420777574679">777 574 679</a></p><p class="velky"><a href="mailto:info@zahumenistreetband.cz">info@zahumenistreetband.cz</a></p>
<div class="fakt"><div><h2>Fakturační údaje</h2><p>Marek Herman<br>Komenského 454<br>763 16 Fryšták<br>IČO 87111233<br>Účet 2285376093/0800</p></div>
<div><h2>Sledujte nás</h2><p><a href="https://www.facebook.com/zahumenistreetband"{VEN}>Facebook</a><br><a href="https://www.instagram.com/zahumenistreetband/"{VEN}>Instagram</a><br><a href="https://www.youtube.com/@zahumenistreetband/videos"{VEN}>YouTube</a></p></div></div></div></section>
<img class="pas" loading="lazy" src="{{R}}img/lovka-2026.jpg" width="1600" height="1067" alt="Kapela s hosty po letním koncertu na Lovce">''')
stranka('404.html','Stránka nenalezena, Záhumení Street Band','Tahle stránka tu není.','''<section class="kon"><h1>Tady nehrajeme</h1><div><p class="velky">Stránka, kterou hledáte, tu není.</p><p class="odkazy"><a href="{R}kdy-hrajeme/">Kdy hrajeme</a><a href="{R}">Úvodní stránka</a></p></div></section>''',index=False)

# --- mapa webu, robots, přesměrování
(Z/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'+''.join(f'<url><loc>{WEB}{s}</loc></url>\n' for s in STRANKY)+'</urlset>\n','utf-8')
(Z/'robots.txt').write_text(f'User-agent: *\nAllow: /\nSitemap: {WEB}sitemap.xml\n')
mam={k['detail'] for k in K if k.get('detail')}
STAR=json.loads((Z/'obsah/stare-adresy.json').read_text('utf-8'))
pres=[f'RedirectMatch 301 ^/event/{s}/?$ {"/event/"+c+"/" if c else "/kdy-hrajeme/"}' for s,c in STAR['akce'].items() if s not in mam]
(Z/'.htaccess').write_text('''# vygenerováno skriptem build.py
DirectoryIndex index.html
ErrorDocument 404 /404.html
Options -Indexes
AddType text/calendar .ics
AddType image/webp .webp
<IfModule mod_expires.c>
ExpiresActive On
ExpiresByType image/jpeg "access plus 1 month"
ExpiresByType image/webp "access plus 1 month"
ExpiresByType image/svg+xml "access plus 1 month"
ExpiresByType font/woff2 "access plus 1 year"
</IfModule>
# staré adresy
'''+'\n'.join(pres)+'''
RedirectMatch 301 ^/event/?$ /kdy-hrajeme/
RedirectMatch 301 ^/(upcoming-events|past-events)/?$ /kdy-hrajeme/
RedirectMatch 301 ^/photo-album/krest-alba-2-hvozdna-1-8-2025/?$ /photo-album/krest-alba-hvozdna-1-8-2025/
RedirectMatch 301 ^/photo-album/?$ /videos/#fotky
RedirectMatch 301 ^/clenove/?$ /o-nas/#clenove
# zbytky ukázkového obsahu staré šablony
RedirectMatch 410 ^/(blog|my-account|news-[234]-columns|20(13|14)/.*)/?$
''','utf-8')
print(len(STRANKY),'stránek','OSTRÝ WEB' if OSTRE else 'náhled (noindex)')
