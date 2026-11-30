# Kamera / NVR envanteri araçları

iVMS-4200 cihaz listesi (CSV) ve Advanced IP Scanner raporunu (HTML) lokasyon bazında envantere çevirir.

> **Bu depo herkese açık.** Cihaz verisi (IP, MAC, seri no) ve üretilen Excel dosyaları **depoya konmaz**.
> `veri/`, `lokasyonlar/` ve `*.xlsx` `.gitignore` ile dışarıda tutulur. CSV'lerdeki kullanıcı adı ve şifre sütunları hiçbir zaman okunmaz.

## Kullanım

```bash
pip install openpyxl
# 1) Her lokasyon için: CSV(ler) + tarama HTML'i aynı klasörde
python3 lokasyon_isle.py "lokasyonlar/DUDULLU CATERİNG" "Dudullu Catering" veri/dudullu-catering.json
# 2) Tüm lokasyonlardan tek Excel
python3 excel_olustur.py Kamera_NVR_Envanteri.xlsx veri/*.json
```

- Aynı IP birden fazla CSV'de varsa seri numaralı kayıt kazanır (ör. sonradan gelen "diğer şifreli" listesi).
- Hikvision seri numarasından model ve üretim tarihi çıkarılır (`DS-2CD2121G0-I` + `20190820` + ...).
- Türler: IP Kamera, NVR, Hikvision/Dahua Cihaz, PDKS (ZKTeco, MAC 00:17:61), Bilgisayar, Ağ Cihazı, Bilinmiyor,
  Erişilemedi (iVMS listesinde var, taramada yanıt yok).
