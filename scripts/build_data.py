#!/usr/bin/env python3
"""Construit data/ : la grille des chaînes gratuites, un petit fichier JSON par jour.

Source : XML TV Fr (https://xmltvfr.fr), fichier xmltv_fr.xml.gz (~400 chaînes).
Lancé chaque jour par .github/workflows/data.yml.
"""
import datetime as dt, gzip, json, os, sys, urllib.request
import xml.etree.ElementTree as ET
from zoneinfo import ZoneInfo

SRC = 'https://xmltvfr.fr/xmltv/xmltv_fr.xml.gz'
TZ = ZoneInfo('Europe/Paris')
FREE = [('TF1.fr', 'TF1'), ('France2.fr', 'France 2'), ('France3.fr', 'France 3'), ('France5.fr', 'France 5'), ('M6.fr', 'M6'), ('Arte.fr', 'Arte'), ('LaChaineParlementaire.fr', 'LCP'), ('W9.fr', 'W9'), ('TMC.fr', 'TMC'), ('NT1.fr', 'TFX'), ('Gulli.fr', 'Gulli'), ('France4.fr', 'France 4'), ('BFMTV.fr', 'BFM TV'), ('CNews.fr', 'CNews'), ('CStar.fr', 'CStar'), ('T18.fr', 'T18'), ('NOVO19.fr', 'NOVO19'), ('TF1SeriesFilms.fr', 'TF1 Séries-Films'), ('LEquipe21.fr', "La chaîne L'Équipe"), ('6ter.fr', '6ter'), ('Numero23.fr', 'RMC Story'), ('RMCDecouverte.fr', 'RMC Découverte'), ('Cherie25.fr', 'RMC Life'), ('LCI.fr', 'LCI'), ('FranceInfo.fr', 'franceinfo:'), ('France24.fr', 'France 24'), ('TV5Monde.fr', 'TV5Monde'), ('Euronews.fr', 'Euronews'), ('I24news.fr', 'i24news'), ('BFMBusiness.fr', 'BFM Business'), ('BFM2.fr', 'BFM 2'), ('01TV.fr', 'Tech&Co'), ('Europe1TV.fr', 'Europe 1 TV'), ('IDF1.fr', '20 Minutes TV'), ('ViaGrandParis.fr', 'Le Figaro TV'), ('KTO.fr', 'KTO'), ('LaChaineMeteo.fr', 'La Chaîne Météo'), ('SportEnFrance.fr', 'Sport en France'), ('Equidia.fr', 'Equidia'), ('FranceTVDocs.fr', 'France TV Docs'), ('FranceTVSeries.fr', 'France TV Séries'), ('BFMGrandsReportages.fr', 'BFM Grands Reportages'), ('BFMJiraiDormirChezVous.fr', "RMC J'irai dormir chez vous"), ('RMCMystere.fr', 'RMC Mystère'), ('RMCAlerteSecours.fr', 'RMC Alerte Secours'), ('RMCMecanic.fr', 'RMC Mécanic'), ('RMCWOW.fr', 'RMC WOW'), ('RMCTalkInfo.fr', 'RMC Talk Info')]


def xtime(s):
    s = s.strip()
    t = dt.datetime.strptime(s[:14], '%Y%m%d%H%M%S')
    off = s[14:].strip()
    if off:
        sign = -1 if off[0] == '-' else 1
        t -= sign * dt.timedelta(hours=int(off[1:3]), minutes=int(off[3:5]))
    return int(t.replace(tzinfo=dt.timezone.utc).timestamp() // 60)


def build(src, out):
    idx = {cid: i for i, (cid, _) in enumerate(FREE)}
    icons, days = {}, {}
    for _, el in ET.iterparse(src, events=('end',)):
        if el.tag == 'channel':
            cid = el.get('id')
            if cid in idx:
                ic = el.find('icon')
                icons[cid] = ic.get('src', '') if ic is not None else ''
            el.clear()
        elif el.tag == 'programme':
            c = idx.get(el.get('channel'))
            if c is not None:
                s = xtime(el.get('start'))
                e = xtime(el.get('stop')) if el.get('stop') else s + 30
                g = lambda n: (el.findtext(n) or '').strip()
                ic = el.find('icon')
                desc = g('desc')
                if len(desc) > 400:
                    desc = desc[:397].rsplit(' ', 1)[0] + '…'
                day = dt.datetime.fromtimestamp(s * 60, TZ).strftime('%Y-%m-%d')
                days.setdefault(day, []).append([c, s, e, g('title'), g('category'), desc, g('sub-title'), ic.get('src', '') if ic is not None else ''])
            el.clear()
    hier = (dt.datetime.now(TZ) - dt.timedelta(days=1)).strftime('%Y-%m-%d')
    days = {d: v for d, v in days.items() if d >= hier}
    present = sorted({p[0] for d in days.values() for p in d})
    if len(present) < 10:
        sys.exit(f'Trop peu de chaînes trouvées ({len(present)}), données non mises à jour.')
    remap = {c: j for j, c in enumerate(present)}
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        if f.endswith('.json'):
            os.remove(os.path.join(out, f))
    for day, progs in sorted(days.items()):
        progs.sort(key=lambda p: (p[1], p[0]))
        for p in progs:
            p[0] = remap[p[0]]
        with open(os.path.join(out, day + '.json'), 'w', encoding='utf-8') as fh:
            json.dump(progs, fh, ensure_ascii=False, separators=(',', ':'))
    index = {
        'generated': dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H:%MZ'),
        'source': 'XML TV Fr (xmltvfr.fr)',
        'channels': [[FREE[c][0], FREE[c][1], icons.get(FREE[c][0], '')] for c in present],
        'days': sorted(days),
    }
    with open(os.path.join(out, 'index.json'), 'w', encoding='utf-8') as fh:
        json.dump(index, fh, ensure_ascii=False, separators=(',', ':'))
    print(f"{len(present)} chaînes, {len(days)} jours, {sum(map(len, days.values()))} programmes")


if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'data'
    if len(sys.argv) > 2:
        src = gzip.open(sys.argv[2])
    else:
        req = urllib.request.Request(SRC, headers={'User-Agent': 'programme-tv-pwa'})
        src = gzip.GzipFile(fileobj=urllib.request.urlopen(req, timeout=120))
    build(src, out)
