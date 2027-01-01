#!/usr/bin/env python3
"""Builds the site into _site/. Needs only Python 3.9+.

  python3 bou.py                    build poems dated today or earlier
  python3 bou.py --datum 2027-01-05 build as if it were that day
  python3 bou.py --voorskou f.html  also write the whole site as one preview file
"""
import argparse, base64, datetime as dt, html, os, re, shutil, sys
from pathlib import Path
R = Path(__file__).resolve().parent
NAAM = 'Digter'
BESKRYF = 'Afrikaanse gedigte'
WEBWERF = os.environ.get('WEBWERF', 'https://digter.co.za').rstrip('/')
INSTA = 'gedigvandiedag'
VORM = ''   # link to the submission form; submissions show as "coming soon" until this is filled in
BEKEND, NUUT = 'bekend', 'nuwe stemme'
# backgrounds, in turn, from the oldest poem to the newest
KLEURE = ['#f5ecc2', '#b4cdc2', '#fdd4bd', '#a5c8d1', '#ebd3a2']
MAANDE = 'Januarie Februarie Maart April Mei Junie Julie Augustus September Oktober November Desember'.split()
e = html.escape
datum = lambda d: f'{d.day} {MAANDE[d.month-1]} {d.year}'

def lees(pad):
    """Read one poem file and refuse it if the rights are not clear."""
    fout = lambda s: sys.exit(f'{pad.name}: {s}')
    m = re.match(r'---\n(.*?)\n---\n(.*)', pad.read_text('utf-8'), re.S) or fout('no header between --- lines')
    g = {k.strip(): v.strip() for k, v in (r.split(':', 1) for r in m[1].splitlines() if ':' in r)}
    for k in ('titel', 'digter', 'datum', 'regte'):
        g.get(k) or fout(f'"{k}" is missing')
    g['datum'] = dt.date.fromisoformat(g['datum'])
    g['afdeling'] = g.get('afdeling') or BEKEND
    if g['afdeling'] not in (BEKEND, NUUT): fout(f'"afdeling" must be "{BEKEND}" or "{NUUT}"')
    if g['afdeling'] == NUUT and g['regte'] != 'toestemming': fout('a submitted poem needs "regte: toestemming"')
    if g['regte'] == 'publieke domein':
        if g['digter'] != 'Anoniem':
            g.get('oorlede') or fout('add "oorlede" (year the poet died)')
            if g['datum'].year <= int(g['oorlede']) + 70:
                fout(f"{g['digter']} died in {g['oorlede']}: still protected under the 70-year rule")
    elif g['regte'] == 'toestemming':
        g.get('toestemming') or fout('add "toestemming" (who gave permission, and when)')
    else:
        fout('"regte" must be "publieke domein" or "toestemming"')
    g['slug'] = re.sub(r'^\d{4}-\d\d-\d\d-', '', pad.stem)
    dele = re.split(r'^## (.+)$', m[2], flags=re.M)
    g['blokke'] = [b.strip('\n').rstrip() for b in re.split(r'\n\s*\n', dele[0]) if b.strip()]
    g['afd'] = {dele[i].strip(): dele[i+1].strip() for i in range(1, len(dele), 2)}
    return g

BEELD = re.compile(r'!\[(.*?)\]\((.+?)\)')
def teken(blok, stil=False):
    alt, f = BEELD.fullmatch(blok).groups()
    s = (R/'tekeninge'/f).read_text('utf-8').strip()
    return s.replace('<svg ', '<svg aria-hidden="true" ' if stil else f'<svg role="img" aria-label="{e(alt)}" ', 1)
eerste = lambda g: next((b for b in g['blokke'] if BEELD.fullmatch(b)), None)
onder = lambda g: g.get('soort') or g['digter']

def reel(x):
    """One line of verse; every two spaces in front indent it by one step."""
    n = (len(x) - len(x.lstrip())) // 2
    return f'<span{f" style={chr(34)}--i:{n}{chr(34)}" if n else ""}>{e(x.strip())}</span>'

class Bou:
    def __init__(s, een, nuut): s.een, s.nuut = een, nuut
    def pad(s, naam, diep=0):
        if s.een: return '#' + (naam or 'nuutste')
        return '../'*diep + (naam + '/' if naam else '') or './'
    def kop(s, hier, diep):
        n = ''.join(f'<a href="{s.pad(p, diep)}"{" aria-current=page" if p == hier else ""}>{t}</a>' for p, t in (('', 'Nuutste'), ('bekende-gedigte', 'Bekend'), *((('nuwe-stemme', 'Nuwe stemme'),) if s.nuut else ()), ('oor', 'Oor')))
        return f'<header class="wyd kop"><a class="merk" href="{s.pad("", diep)}">{NAAM}<span>{BESKRYF}</span></a><nav aria-label="Hoofkieslys">{n}</nav></header>'
    def voet(s):
        return f'<footer class="voet"><div class="wyd"><span>{NAAM} · {BESKRYF}</span><a href="https://www.instagram.com/{INSTA}/">@{INSTA} op Instagram</a></div></footer>'
    def gedig(s, g, diep, hier='', vorige=None, volgende=None):
        bl = list(g['blokke']); fig = ''
        if bl and BEELD.fullmatch(bl[0]): fig = f'<figure>{teken(bl.pop(0))}</figure>'
        rye, v = [], []
        def ry(f=''):
            if v or f: rye.append(f'<div class="wyd strook{"" if f else " alleen"}{" midde" if g.get("uitleg") == "gesentreer" else ""}"><div class="vers">{"".join(v)}</div>{f}</div>'); v.clear()
        for b in bl:
            if BEELD.fullmatch(b): ry(f'<figure>{teken(b)}</figure>')
            else: v.append('<p>' + ''.join(reel(x) for x in b.splitlines()) + '</p>')
        ry()
        k = ''.join(f'<p>{e(p)}</p>' for p in re.split(r'\n\s*\n', g['afd'].get('Konteks') or g['afd'].get('Van die digter', '')) if p)
        nuut = g['afdeling'] == NUUT
        w = ''.join('<dt>{}</dt><dd>{}</dd>'.format(*(e(x.strip()) for x in r.split(':', 1))) for r in g['afd'].get('Woorde', '').splitlines() if ':' in r)
        reg = '<em>In die publieke domein.</em>' if g['regte'] == 'publieke domein' else f"<em>Met toestemming: {e(g['toestemming'])}.</em>"
        if nuut: reg = f"© {e(g['digter'])}. <em>Met die {'familie' if g.get('nagelaat') else 'digter'} se toestemming geplaas.</em>"
        if g.get('bron'): reg = 'Bron: ' + re.sub(r'\*(.+?)\*', r'<cite>\1</cite>', e(g['bron'])) + '.<br>' + reg
        bla = ''.join(f'<a href="{s.pad(x["slug"], diep)}">{t}: {e(x["titel"])}</a>' for x, t in ((vorige, 'Vorige'), (volgende, 'Volgende')) if x)
        return f'''<div class="blad" style="--bg:{g['kleur']}">{s.kop(hier, diep)}<main>
<article><div class="wyd opening"><div><p class="datum"><time datetime="{g['datum']}">{datum(g['datum'])}</time></p><h1>{e(g['titel'])}</h1><p>{e(onder(g))}</p></div>{fig}</div>
{''.join(rye)}
<div class="wyd lees"><section>{f'<h2>{"Van die digter" if nuut else "Oor die gedig"}</h2>' + k if k else ''}<p class="regte">{reg}</p></section>{f'<section><h2>Woorde</h2><dl>{w}</dl></section>' if w else ''}</div></article>
{f'<nav class="wyd blaai" aria-label="Ander gedigte">{bla}</nav>' if bla else ''}</main></div>'''
    def rooster(s, gg, diep, vol=False, kop=None):
        """Newest first, like the Instagram grid."""
        li = ''.join(f'<li style="--bg:{g["kleur"]}" data-s="{e((g["titel"]+" "+g["digter"]).lower())}"><a href="{s.pad(g["slug"], diep)}"><strong>{e(g["titel"])}</strong><small>{e(onder(g))}</small>{teken(eerste(g), True) if eerste(g) else f'<span>{e(g["blokke"][0].splitlines()[0].strip())}</span>'}</a></li>' for g in gg)
        soek = '<label>Soek <input class="soek" id="soek" type="search" placeholder="titel of digter"></label>' if vol and len(gg) > 11 else ''
        h = 'h1' if vol else 'h2'
        return f'<section class="argief"><div class="wyd"><div class="bo"><{h}>{kop or ("Bekende gedigte" if vol else "Onlangse gedigte")}</{h}>{soek}</div><ul class="rooster">{li}</ul></div></section>'
    def nooi(s, diep):
        return f'<p><a class="knop" href="{s.pad("stuur-in", diep)}">Stuur jou gedig in</a></p>' if VORM else '<p>Binnekort kan jy ook jou eie gedig instuur.</p>'
    def band(s, nn):
        lees_ = f'<p>“{e(nn[0]["titel"])}” deur {e(nn[0]["digter"])}</p><p><a class="knop" href="{s.pad(nn[0]["slug"])}">Lees die gedig</a></p>' if nn else '<p>Hier plaas ons gedigte deur ons lesers.</p>' + s.nooi(0)
        return f'''<section class="blad band" style="--bg:{nn[0]["kleur"] if nn else KLEURE[1]}"><div class="wyd opening"><div><h2>Nuwe stemme</h2>{lees_}</div><figure>{teken((nn and eerste(nn[0])) or '![](blad-en-pen.svg)', True)}</figure></div></section>'''
    def stemme(s, gg, diep):
        leeg = '' if gg else '<p class="wyd leeg">Die eerste plek is nog oop.</p>'
        return f'''<div class="blad" style="--bg:{KLEURE[1]}">{s.kop('nuwe-stemme', diep)}<main><div class="wyd opening"><div><h1>Nuwe stemme</h1><p>Gedigte deur ons lesers en hul mense, van eerste pogings tot jare se skryfwerk. Elke digter behou die kopiereg op sy of haar werk.</p>{s.nooi(diep)}</div><figure>{teken('![](blad-en-pen.svg)', True)}</figure></div>
<div class="onder"></div>{s.rooster(gg, diep, kop='Ingestuurde gedigte') if gg else leeg}</main></div>'''
    def stuur(s, diep):
        return f'''<div class="blad" style="--bg:{KLEURE[1]}">{s.kop('nuwe-stemme', diep)}<main class="wyd oor"><h1>Stuur jou gedig in</h1>
<p>Skryf jy self? Ons lees graag jou werk, of dit nou jou eerste gedig is of jou honderdste.</p>
<h2>Voor jy stuur</h2><ul><li>Die gedig is jou eie werk, in Afrikaans.</li><li>Stuur tot drie gedigte op ’n slag, elk hoogstens 40 reëls.</li><li>Jy is 18 of ouer, of jou ouer of voog stuur dit namens jou in.</li><li>Jy mag ’n skuilnaam gebruik.</li></ul>
<h2>Die gedig bly joune</h2><p>Jy behou die kopiereg. Jy gee Digter net toestemming om die gedig met jou naam of skuilnaam op hierdie webwerf en op @{INSTA} te plaas. Verander jy later van plan? Laat weet ons, dan haal ons dit af.</p>
<h2>Wat gebeur dan?</h2><p>’n Mens lees elke gedig voordat iets verskyn. Ons kan nie alles plaas nie, maar ons laat weet jou as ons joune kies. Ons verander niks sonder om jou te vra nie.</p>
<p>Ons gebruik jou e-posadres net om jou oor jou gedig te kontak. Dit verskyn nooit op die webwerf nie.</p>
<p class="aksie"><a class="knop" href="{e(VORM)}">Maak die vorm oop</a></p></main></div>'''
    def oor(s, diep):
        return f'''<div class="blad">{s.kop('oor', diep)}<main class="wyd oor"><h1>Oor Digter</h1>
<p>’n Groeiende versameling Afrikaanse gedigte, elk met ’n klein bietjie konteks en ’n stil lyntekening. Van ou volksverse tot die groot digters van die vorige eeu.</p>
<h2>Watter gedigte?</h2><p>Ons plaas net volledige gedigte wat in die publieke domein is, of waarvoor ons toestemming het. As ’n reël ons ontbreek of ’n bron verkeerd is, hoor ons graag van jou.</p>{f'<h2>Nuwe stemme</h2><p>Hier plaas ons gedigte wat ons lesers self skryf.</p>' + s.nooi(diep) if s.nuut else ''}
<h2>Kontak</h2><p>Stuur ’n boodskap aan <a href="https://www.instagram.com/{INSTA}/">@{INSTA}</a> op Instagram. Is jy ’n regtehouer en het jy ’n vraag oor ’n gedig? Laat weet ons, dan kyk ons dadelik daarna.</p></main></div>'''

def bladsye(b, gg, nn):
    """(path, title, description, body, image). gg: known poems, nn: submitted poems"""
    d = 0 if b.een else 1; g = gg[0]
    yield '', f'{NAAM} – {BESKRYF}', "’n Groeiende versameling Afrikaanse gedigte, met konteks en lyntekeninge.", b.gedig(g, 0) + (b.rooster(gg[:9], 0) if len(gg) > 1 else '') + (b.band(nn) if b.nuut else ''), g.get('beeld')
    for lys in (gg, nn):
        for i, x in enumerate(lys):
            yield x['slug'], f"{x['titel']} – {onder(x)} | {NAAM}", x.get('kort', ''), b.gedig(x, d, '-', lys[i+1] if i+1 < len(lys) else None, lys[i-1] if i else None), x.get('beeld')
    yield 'bekende-gedigte', f'Bekende gedigte | {NAAM}', 'Volksverse en gedigte deur bekende Afrikaanse digters.', f'<div class="blad" style="--bg:#fff">{b.kop("bekende-gedigte", d)}<main>{b.rooster(gg, d, True)}</main></div>', None
    if b.nuut:
        yield 'nuwe-stemme', f'Nuwe stemme | {NAAM}', 'Afrikaanse gedigte deur ons lesers.', b.stemme(nn, d), None
        if VORM: yield 'stuur-in', f'Stuur jou gedig in | {NAAM}', 'Stuur jou eie Afrikaanse gedig vir Digter in.', b.stuur(d), None
    yield 'oor', f'Oor – {BESKRYF} | {NAAM}', 'Oor hierdie versameling Afrikaanse gedigte.', b.oor(d), None

SOEK = '''<script>{const s=document.getElementById('soek');if(s)s.addEventListener('input',()=>{const q=s.value.trim().toLowerCase();document.querySelectorAll('.rooster li').forEach(l=>l.hidden=!(l.dataset.s||'').includes(q))})}</script>'''

def main():
    a = argparse.ArgumentParser(); a.add_argument('--datum'); a.add_argument('--voorskou'); a.add_argument('--voorbeeld', help='extra poem file to show in the preview only'); a = a.parse_args()
    nou = dt.date.fromisoformat(a.datum) if a.datum else dt.date.today()
    alles = sorted((lees(p) for p in (R/'gedigte').glob('*.md')), key=lambda g: g['datum'], reverse=True)
    bek, nuw = ([g for g in alles if g['afdeling'] == a_] for a_ in (BEKEND, NUUT))
    def dub(w, wat):
        x = {str(i) for i in w if w.count(i) > 1}
        if x: sys.exit(f'two poems share the same {wat}: {", ".join(x)}')
    dub([g['slug'] for g in alles] + ['bekende-gedigte', 'nuwe-stemme', 'stuur-in', 'oor', 'fonts', 'beelde'], 'name')
    dub([g['datum'] for g in bek], 'date')
    def kies(lys, begin=0):
        for i, g in enumerate(reversed(lys)): g['kleur'] = KLEURE[(i + begin) % 5]
        return [g for g in lys if g['datum'] <= nou]
    gg, nn = kies(bek) or bek[-1:], kies(nuw, 3)    # before launch: show the first poem
    if not gg: sys.exit('no poems in gedigte/')
    U = R/'_site'; shutil.rmtree(U, ignore_errors=True); U.mkdir()
    for x in ('fonts', 'beelde'): shutil.copytree(R/x, U/x)
    shutil.copy(R/'styl.css', U); (U/'.nojekyll').touch()
    b = Bou(False, bool(VORM or nn)); urls = []
    for pad, t, kort, lyf, beeld in bladsye(b, gg, nn):
        p = '../' if pad else ''; url = f'{WEBWERF}/{pad + "/" if pad else ""}'; urls.append(url)
        og = f'<meta property="og:image" content="{WEBWERF}/beelde/{e(beeld)}">' if beeld else ''
        (U/pad).mkdir(exist_ok=True)
        (U/pad/'index.html').write_text(f'''<!DOCTYPE html>
<html lang="af"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(t)}</title><meta name="description" content="{e(kort)}"><link rel="canonical" href="{url}">
<meta property="og:title" content="{e(t)}"><meta property="og:description" content="{e(kort)}">{og}
<link rel="icon" href="{p}beelde/logo.svg"><link rel="alternate" type="application/rss+xml" title="{NAAM}" href="{p}voer.xml"><link rel="stylesheet" href="{p}styl.css"></head>
<body>{lyf}{b.voet()}{SOEK if 'id="soek"' in lyf else ''}</body></html>''', 'utf-8')
    (U/'sitemap.xml').write_text('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + ''.join(f'<url><loc>{u}</loc></url>' for u in urls) + '</urlset>', 'utf-8')
    it = ''.join(f'<item><title>{e(g["titel"])}</title><link>{WEBWERF}/{g["slug"]}/</link><guid>{WEBWERF}/{g["slug"]}/</guid><pubDate>{g["datum"]:%d %b %Y} 00:00:00 +0200</pubDate><description>{e(g.get("kort", ""))}</description></item>' for g in sorted(gg + nn, key=lambda g: g['datum'], reverse=True)[:30])
    (U/'voer.xml').write_text(f'<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{NAAM}</title><link>{WEBWERF}/</link><description>’n Groeiende versameling Afrikaanse gedigte</description>{it}</channel></rss>', 'utf-8')
    if a.voorskou:
        b = Bou(True, bool(VORM or nn)); css = re.sub(r'url\((fonts/.+?)\)', lambda m: 'url(data:font/woff2;base64,' + base64.b64encode((R/m[1]).read_bytes()).decode() + ')', (R/'styl.css').read_text('utf-8'))
        if a.voorbeeld: x = lees(Path(a.voorbeeld)); x['kleur'] = KLEURE[2]; nn = [x] + nn
        sek = ''.join(f'<div data-p="{p or "nuutste"}"{" hidden" if p else ""}>{l}</div>' for p, _, _, l, _ in bladsye(b, gg, nn))
        Path(a.voorskou).write_text(f'''<!DOCTYPE html>
<html lang="af"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>{NAAM}</title>
<meta name="claude:search" content="Preview of a website that collects Afrikaans poems. It shows the newest poem with quiet line drawings, context and a word list, plus a section of known poems, a section for poems sent in by readers with submission guidelines, and an about page. A poetry website or online anthology in Afrikaans.">
<style>{css}[hidden]{{display:none!important}}body{{color-scheme:light}}</style></head><body>{sek}{b.voet()}
<script>{{const go=()=>{{const h=location.hash.slice(1),a=[...document.querySelectorAll('[data-p]')],t=a.find(x=>x.dataset.p===h)||a[0];a.forEach(x=>x.hidden=x!==t);scrollTo(0,0)}};addEventListener('hashchange',go);go()}}</script></body></html>''', 'utf-8')
    print(f'{len(gg) + len(nn)} of {len(alles)} poems, {len(urls)} pages -> _site/')
main()
