"""iVMS-4200 CSV + Advanced IP Scanner HTML -> lokasyon envanteri (JSON).
Kullanım: lokasyon_isle.py <klasör> <lokasyon adı> <çıktı.json>
Kullanıcı adı / şifre sütunları hiçbir zaman okunmaz ve yazılmaz."""
import csv, re, sys, json, html, glob, os, datetime
d, lok, out = sys.argv[1:4]
csvler = sorted(glob.glob(os.path.join(d, '*.csv')))
htmf = (glob.glob(os.path.join(d, '*.html')) or [None])[0]
tsvf = (glob.glob(os.path.join(d, 'tarama.tsv')) or [None])[0]
rows = {}
for f in csvler:  # aynı IP birden fazla dosyada varsa seri numaralı kayıt kazanır
    for r in csv.DictReader(open(f, encoding='utf-8-sig')):
        if r.get('IP Address') and (r['IP Address'] not in rows or r.get('Serial No.')): rows[r['IP Address']] = r
rows = list(rows.values())

scan = {}
if tsvf and not htmf:  # sıkıştırılmış tarama: ip<TAB>ad<TAB>uretici<TAB>mac<TAB>servis1|servis2
    for ln in open(tsvf, encoding='utf-8').read().splitlines():
        if not ln.strip(): continue
        ip, ad, u, mac, sv = (ln.split('\t') + [''] * 5)[:5]
        scan[ip] = dict(durum='Tamam', ad=ad, ip=ip, uretici=u, mac=mac, servis=[x for x in sv.split('|') if x])
if htmf:
    h = open(htmf, encoding='utf-8').read(); cur = None
    for cls, body in re.findall(r'<tr class="(r1|r2)">(.*?)</tr>', h, re.S):
        if cls == 'r1':
            t = [html.unescape(re.sub(r'<[^>]+>', '', x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', body, re.S)]
            cur = dict(durum=t[0], ad=t[1], ip=t[2], uretici=t[3], mac=t[4], servis=[]); scan[t[2]] = cur
        elif cur:
            v = [html.unescape(re.sub(r'<[^>]+>', '', x)).strip().replace('‎', '') for x in re.findall(r'class="res">(.*?)</div>', body, re.S)]
            if v: cur['servis'] += v

NVR_KANAL = {'DS-7732': 32, 'DS-7716': 16, 'DS-7616': 16, 'DS-7608': 8, 'DS-7604': 4, 'DS-7708': 8, 'DS-7732NI': 32, 'DS-9632': 32, 'DS-9664': 64, 'DS-7764': 64}
def seri_coz(s):
    m = re.match(r'^(.*?)(20\d{2})(\d{2})(\d{2})([A-Z]{4})(.+)$', s or '')
    if not m: return None
    model = m.group(1)
    model = re.sub(r'^(DS-7\d{3}NI-[A-Z])(\d)(16)$', r'\1\2/\3', model)  # DS-7732NI-Q416 -> Q4/16
    return dict(model=model, uretim=f'{m.group(2)}-{m.group(3)}-{m.group(4)}', seri=s)

def tur(r, s, sc):
    if sc and sc['model'].startswith(('DS-77', 'DS-76', 'DS-96', 'DS-86', 'DS-72', 'DS-71')): return 'NVR'
    if sc and sc['model'].startswith('DS-2CD'): return 'IP Kamera'
    if sc: return 'Hikvision Cihaz'
    if not s: return 'Erişilemedi'
    u, ad, mac = s['uretici'], s['ad'], s['mac']
    if 'Dahua' in u: return 'Dahua Cihaz'
    if 'Hikvision' in u: return 'Hikvision Cihaz'
    if mac.startswith('00:17:61') or any('ZKTeco' in x for x in s['servis']): return 'PDKS (ZKTeco)'
    if ad.upper().startswith('DESKTOP-') or any(k in u for k in ('Dell', 'Hewlett Packard', 'CLEVO', 'COMPAL')): return 'Bilgisayar'
    if any(k in u for k in ('AirTies', 'Aruba', 'CNet', 'Cisco', 'TP-LINK', 'Ubiquiti', 'MikroTik')): return 'Ağ Cihazı'
    return 'Bilinmiyor'

def marka(r, s, sc):
    if sc: return 'Hikvision'
    u = s['uretici'] if s else ''
    for k, v in (('Hikvision', 'Hikvision'), ('Dahua', 'Dahua'), ('Dell', 'Dell'), ('Hewlett', 'HP'), ('Aruba', 'Aruba (HPE)'), ('AirTies', 'AirTies'), ('CNet', 'CNet'), ('CLEVO', 'Clevo'), ('COMPAL', 'Compal')):
        if k in u: return v
    if s and s['mac'].startswith('00:17:61'): return 'ZKTeco'
    return ''

bugun = datetime.date.today()
cihazlar = []
for r in rows:
    ip = r['IP Address']; s = scan.get(ip); sc = seri_coz(r.get('Serial No.'))
    t = tur(r, s, sc)
    yas = None
    if sc:
        y, a, g = map(int, sc['uretim'].split('-')); yas = round((bugun - datetime.date(y, a, g)).days / 365.25, 1)
    kanal = None
    if t == 'NVR':
        kanal = next((v for k, v in sorted(NVR_KANAL.items(), key=lambda x: -len(x[0])) if sc['model'].startswith(k)), None)
    cihazlar.append(dict(
        lokasyon=lok, ip=ip, port=int(r['Port No.'] or 0), tur=t, marka=marka(r, s, sc),
        model=sc['model'] if sc else '', seriNo=sc['seri'] if sc else '', uretimTarihi=sc['uretim'] if sc else '', yas=yas,
        kanal=kanal, mac=s['mac'] if s else '', hostname=(s['ad'] if s and s['ad'] != ip else ''),
        agUreticisi=s['uretici'] if s else '', webSunucu=', '.join(x for x in s['servis'] if x != '?') if s else '',
        taramada=bool(s), ivmsTipi=r['Device Type']))
cihazlar.sort(key=lambda c: tuple(int(x) for x in c['ip'].split('.')))
json.dump(dict(lokasyon=lok, kaynak=[os.path.basename(f) for f in csvler] + [os.path.basename(x) for x in (htmf, tsvf) if x],
               olusturma=bugun.isoformat(), cihazlar=cihazlar), open(out, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
import collections
print(collections.Counter(c['tur'] for c in cihazlar))
print(collections.Counter(c['model'] for c in cihazlar if c['tur'] in ('IP Kamera', 'NVR')))
