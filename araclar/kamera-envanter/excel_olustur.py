"""Tüm lokasyon JSON'larından tek bir Excel envanteri üretir. Kullanım: excel_olustur.py <çıktı.xlsx> <a.json> [b.json ...]"""
import json, sys, collections
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
out, files = sys.argv[1], sys.argv[2:]
C = [c for f in files for c in json.load(open(f, encoding='utf-8'))['cihazlar']]
lok = sorted({c['lokasyon'] for c in C})
KOYU, ACIK = PatternFill('solid', fgColor='1F3A5F'), PatternFill('solid', fgColor='EAF0F7')
UYARI = PatternFill('solid', fgColor='FDECEA')
B = Font(bold=True); BW = Font(bold=True, color='FFFFFF')
ince = Side(style='thin', color='C9D3DF')

def tablo(ws, r0, basliklar, satirlar, genislik=None):
    for j, h in enumerate(basliklar, 1):
        c = ws.cell(r0, j, h); c.font = BW; c.fill = KOYU; c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
    for i, s in enumerate(satirlar, r0 + 1):
        for j, v in enumerate(s, 1):
            c = ws.cell(i, j, v); c.border = Border(bottom=ince)
            if (i - r0) % 2 == 0: c.fill = ACIK
    return r0 + len(satirlar) + 1

def sayfa(ad, sutunlar, liste, uyari=None):
    ws = wb.create_sheet(ad)
    tablo(ws, 1, [s[0] for s in sutunlar], [[s[1](c) for s in sutunlar] for c in liste])
    for j, s in enumerate(sutunlar, 1): ws.column_dimensions[get_column_letter(j)].width = s[2]
    ws.freeze_panes = 'A2'; ws.auto_filter.ref = ws.dimensions
    if uyari:
        for i, c in enumerate(liste, 2):
            if uyari(c):
                for j in range(1, len(sutunlar) + 1): ws.cell(i, j).fill = UYARI
    return ws

ipk = lambda c: tuple(int(x) for x in c['ip'].split('.'))
wb = Workbook(); ws = wb.active; ws.title = 'Özet'
ws['A1'] = 'Kamera / NVR Envanteri'; ws['A1'].font = Font(bold=True, size=16, color='1F3A5F')
ws['A2'] = 'Kaynak: iVMS-4200 cihaz listesi + IP tarama raporu. Kullanıcı adı ve şifreler envantere alınmadı.'; ws['A2'].font = Font(italic=True, color='666666')
turler = ['IP Kamera', 'NVR', 'Hikvision Cihaz', 'Dahua Cihaz', 'PDKS (ZKTeco)', 'Bilgisayar', 'Ağ Cihazı', 'Bilinmiyor', 'Erişilemedi']
r = tablo(ws, 4, ['Lokasyon'] + turler + ['Toplam'],
          [[l] + [sum(1 for c in C if c['lokasyon'] == l and c['tur'] == t) for t in turler] + [sum(1 for c in C if c['lokasyon'] == l)] for l in lok]
          + ([['TOPLAM'] + [sum(1 for c in C if c['tur'] == t) for t in turler] + [len(C)]] if len(lok) > 1 else []))
r += 1
ws.cell(r, 1, 'NVR kanal doluluğu').font = Font(bold=True, size=13, color='1F3A5F'); r += 1
satir = []
for l in lok:
    nvr = [c for c in C if c['lokasyon'] == l and c['tur'] == 'NVR']
    kap = sum(c['kanal'] or 0 for c in nvr)
    kam = sum(1 for c in C if c['lokasyon'] == l and c['tur'] in ('IP Kamera', 'Dahua Cihaz', 'Hikvision Cihaz'))
    satir.append([l, len(nvr), kap, kam, f'%{round(100 * kam / kap) if kap else 0}'])
r = tablo(ws, r, ['Lokasyon', 'NVR sayısı', 'Toplam kanal kapasitesi', 'Kamera (Hikvision + Dahua)', 'Doluluk (tahmini)'], satir) + 1
ws.cell(r, 1, 'Kamera modelleri').font = Font(bold=True, size=13, color='1F3A5F'); r += 1
mc = collections.Counter((c['lokasyon'], c['model']) for c in C if c['tur'] in ('IP Kamera', 'NVR'))
r = tablo(ws, r, ['Lokasyon', 'Model', 'Adet'], [[l, m, n] for (l, m), n in sorted(mc.items(), key=lambda x: (x[0][0], -x[1]))]) + 1
ws.cell(r, 1, 'Kamera üretim yılı dağılımı (seri numarasından)').font = Font(bold=True, size=13, color='1F3A5F'); r += 1
yc = collections.Counter(c['uretimTarihi'][:4] for c in C if c['tur'] == 'IP Kamera' and c['uretimTarihi'])
yasl = [c['yas'] for c in C if c['tur'] == 'IP Kamera' and c['yas'] is not None]
r = tablo(ws, r, ['Üretim yılı', 'Kamera adedi'], [[y, n] for y, n in sorted(yc.items())])
ws.cell(r, 1, f'Ortalama kamera yaşı: {sum(yasl)/len(yasl):.1f} yıl' if yasl else ''); ws.cell(r, 1).font = B
for j, w in enumerate([22, 16, 22, 26, 18, 18, 14, 12, 12, 12, 12], 1): ws.column_dimensions[get_column_letter(j)].width = w

ortak = [('Lokasyon', lambda c: c['lokasyon'], 18), ('IP', lambda c: c['ip'], 15), ('Port', lambda c: c['port'], 7)]
sayfa('Kameralar', ortak + [('Marka', lambda c: c['marka'], 11), ('Model', lambda c: c['model'], 22), ('Seri No', lambda c: c['seriNo'], 42),
      ('Üretim Tarihi', lambda c: c['uretimTarihi'], 13), ('Yaş (yıl)', lambda c: c['yas'], 9), ('MAC', lambda c: c['mac'], 19), ('Taramada', lambda c: 'Evet' if c['taramada'] else 'Hayır', 10)],
      sorted([c for c in C if c['tur'] == 'IP Kamera'], key=ipk), uyari=lambda c: not c['taramada'])
sayfa("NVR'lar", ortak + [('Model', lambda c: c['model'], 20), ('Kanal', lambda c: c['kanal'], 7), ('Seri No', lambda c: c['seriNo'], 42),
      ('Üretim Tarihi', lambda c: c['uretimTarihi'], 13), ('Yaş (yıl)', lambda c: c['yas'], 9), ('MAC', lambda c: c['mac'], 19)],
      sorted([c for c in C if c['tur'] == 'NVR'], key=ipk))
sayfa('Diğer Cihazlar', ortak + [('Tür', lambda c: c['tur'], 16), ('Marka', lambda c: c['marka'], 12), ('Hostname', lambda c: c['hostname'], 20),
      ('MAC', lambda c: c['mac'], 19), ('Ağ üreticisi (MAC)', lambda c: c['agUreticisi'], 34), ('Web sunucu', lambda c: c['webSunucu'], 28)],
      sorted([c for c in C if c['tur'] not in ('IP Kamera', 'NVR', 'Erişilemedi')], key=lambda c: (c['tur'], ipk(c))))
sayfa('Erişilemeyenler', ortak + [('iVMS kaydı', lambda c: c['ivmsTipi'], 16), ('Not', lambda c: 'iVMS listesinde var, IP taramada yanıt vermedi', 46)],
      sorted([c for c in C if c['tur'] == 'Erişilemedi'], key=ipk), uyari=lambda c: True)
sayfa('Tüm Cihazlar', ortak + [('Tür', lambda c: c['tur'], 16), ('Marka', lambda c: c['marka'], 12), ('Model', lambda c: c['model'], 22),
      ('Seri No', lambda c: c['seriNo'], 42), ('Üretim Tarihi', lambda c: c['uretimTarihi'], 13), ('MAC', lambda c: c['mac'], 19),
      ('Hostname', lambda c: c['hostname'], 20), ('Taramada', lambda c: 'Evet' if c['taramada'] else 'Hayır', 10)], sorted(C, key=lambda c: (c['lokasyon'], ipk(c))))
wb.save(out); print('ok', len(C))
