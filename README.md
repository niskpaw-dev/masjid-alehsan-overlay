# Overlay Siaran Kuliah — Masjid Al-Ehsan, Sungai Lang Tengah

Browser Source OBS 1920×1080 untuk siaran kuliah. Dihos di Cloudflare Pages (projek berasingan). Enjin datang dari repo templat induk (`_templat/index.html`); di sini hanya blok `CONFIG` yang khusus untuk masjid ni.

| | URL |
|---|---|
| Overlay (scene kuliah) | `https://masjid-alehsan-overlay.pages.dev/` |
| Dock operator | `https://masjid-alehsan-overlay.pages.dev/?mod=operator` |
| Susun atur lama | `…/?gaya=melebar` |
| Pratonton | `…/?uji=20:14` |

## Lower third

Lower third terbina dalam overlay dan sentiasa aktif (`lowerThird.aktif: true`; `?lt=0` untuk matikan).

Dalam dock, bahagian **Lower third → Penceramah**:
- **Papar**: tunjuk nama + tajuk sehingga tekan **Sorok**.
- **Simpan (untuk auto)**: simpan nama tanpa tunjuk. Kalau **auto** ditanda, ia keluar sendiri 15 saat pada x.02, x.07, x.12… (QR pada x.05, x.15…).
- Butang preset: isi `lowerThird.penceramah` dalam CONFIG bila dapat senarai ustaz tetap.
- Isian luput sendiri bila sesi bertukar (pagi < 12, petang 12–17, malam ≥ 17).

## Ticker

Ticker terbina dalam overlay (`CONFIG.ticker`), jadi tidak perlu source ticker berasingan dalam OBS. Dalam dock, buka bahagian **Ticker**: tulis satu baris satu mesej, kemudian **Papar**. **Sorok** untuk tutup, **Guna teks asal** untuk kembali ke teks CONFIG. Teks kekal selepas OBS ditutup.

**Tema:** ikut logo (palet A) — plat hijau gelap `#06301E`, aksen hijau logo `#04B46D`, teks krim `#F3ECDC`. Ticker ikut warna yang sama.

**CONFIG:** Syuruk ON, Jumaat ON (Zohor jadi "Jumaat" hari Jumaat), tiada scene azan. Set khutbah belum diaktifkan (`khutbah.aktif: false`). Sumber data: API sendiri, Daerah Kuala Langat.

## Aset

- [x] `logo.png`: ikon menara + kubah dari logo masjid, 512×512 telus. Teks logo asal putih (hilang atas lencana krim), jadi nama dipapar sebagai teks pada plat.
- [x] `qr-infaq.webp`: dijana semula dari payload DuitNow yang di-decode daripada gambar QR bercetak. Penerima "Masjid Al Ehsan", CRC 9334 sah, lulus `alat/semak-qr.py` pada saiz asal, 368px dan 184px.
- [ ] Sahkan QR dengan pindahan sebenar (RM1) sebelum siaran pertama.

Fail asal dari pihak masjid tidak di-commit.

## Uji

```
python3 alat/uji/uji.py
python3 alat/semak-qr.py qr-infaq.webp
```
