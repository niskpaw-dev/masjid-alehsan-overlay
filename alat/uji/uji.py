"""Ujian Playwright untuk satu folder/repo surau (enjin 20261210.2+).

Guna (dari root repo):
  python3 alat/uji/uji.py            # index.html di root (repo klien)
  python3 alat/uji/uji.py <slug>     # folder dalam repo templat
Perlu: pip install playwright && playwright install chromium
Helper waktu solat dimock (mock-helper.js); tarikh uji 25–27 Nov 2026 (27 = Jumaat).
Tangkapan skrin -> alat/uji/hasil/<nama>-<kes>.png
"""
import sys, re, threading, functools, http.server
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[2]; DIR = Path(__file__).parent
SLUG = sys.argv[1] if len(sys.argv) > 1 else '.'
OUT = DIR / 'hasil'; OUT.mkdir(exist_ok=True)
MOCK = (DIR / 'mock-helper.js').read_text()
HELPER = re.compile(r'https://apiwaktusolat.*\.js.*')

class Senyap(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Senyap, directory=str(ROOT)))
threading.Thread(target=srv.serve_forever, daemon=True).start()
BASE = f'http://127.0.0.1:{srv.server_port}' + ('' if SLUG == '.' else '/' + SLUG)
NAMA = (ROOT.name if SLUG == '.' else SLUG).replace('surau-', '').replace('-overlay', '')

HTML = (ROOT / SLUG / 'index.html').read_text()
CFG = HTML.split('CONFIG TAMAT')[0]
JUMAAT = not re.search(r"jumaat:\s*false", CFG)
SCENE = not re.search(r"sceneAzan:\s*''", CFG)
m = re.search(r"selangMinit:\s*(\d+)", CFG); LT_SEL = int(m.group(1)) if m else 5
m = re.search(r"auto:\s*\{[^}]*mula:\s*(\d+)", CFG); LT_MULA = int(m.group(1)) if m else 0
KH_AKTIF = bool(re.search(r"khutbah:\s*\{\s*aktif:\s*true", CFG))
DOCK_LT = not re.search(r"dock:\s*false", CFG)
EMAS = (re.search(r"warna:\s*\{[^}]*emas:\s*'(#[0-9A-Fa-f]{6})'", CFG) or [None, None])[1]
ASET_TIADA = [n for n in re.findall(r"(?:logo|fail):\s*'([^']+)'", CFG) if not (ROOT / SLUG / n).exists()]
if ASET_TIADA: print('AMARAN aset belum ada (disorok kemas, bukan gagal):', ASET_TIADA)

gagal = 0
def lapor(ok, nama, info=''):
    global gagal
    gagal += not ok
    print(('OK   ' if ok else 'GAGAL'), nama, '|', info)

with sync_playwright() as p:
    b = p.chromium.launch()
    ctx = b.new_context()
    def buka(url, op=False, offline=False, tunggu=1500, html_tanpa_slash=None, c=None):
        pg = (c or ctx).new_page(); pg.set_viewport_size({'width': 380, 'height': 640} if op else {'width': 1920, 'height': 1080})
        pg.route(HELPER, (lambda r: r.abort()) if offline else (lambda r: r.fulfill(status=200, content_type='application/javascript', body=MOCK)))
        if html_tanpa_slash: pg.route(re.compile(re.escape(BASE) + r'\?.*'), lambda r: r.fulfill(status=200, content_type='text/html', body=html_tanpa_slash))
        pg._err = []; pg.on('pageerror', lambda e: pg._err.append(str(e)))
        pg.goto(url); pg.wait_for_timeout(tunggu); return pg

    def imej_ok(pg):
        return pg.evaluate('[...document.images].filter(i=>i.getAttribute("src")&&!i.closest(".sembunyi")).every(i=>i.naturalWidth>0)')

    # ---- paparan siaran, kedua-dua gaya ----
    for gaya in ['menegak', 'melebar']:
        KES = [('biasa', 'uji=2026-11-25T21:30', 'Subuh'), ('amaran', 'uji=2026-11-25T20:14:10', 'minit lagi'),
               ('masuk', 'uji=2026-11-25T20:26', 'Telah masuk'), ('jumaat', 'uji=2026-11-27T12:20', 'Jumaat' if JUMAAT else 'Zohor'),
               ('subuh-syuruk', 'uji=2026-11-25T06:10', 'Syuruk'), ('qr', 'qr=sentiasa&uji=2026-11-25T21:30', 'Subuh')]
        for nama, q, jangka in KES:
            pg = buka(f'{BASE}/?gaya={gaya}&{q}')
            teks = pg.inner_text('#kanvas')
            ok = jangka.lower() in teks.lower() and not pg._err and imej_ok(pg)
            if nama == 'qr':
                qr_ada = not any('qr' in n for n in ASET_TIADA)
                dipapar = pg.evaluate("document.getElementById('el-jam').classList.contains('papar-qr') || document.getElementById('el-qr').classList.contains('papar')")
                ok &= dipapar == qr_ada   # QR belum ada: mesti disorok kemas, lajur kekal pada waktu solat
            pg.screenshot(path=OUT / f'{NAMA}-{gaya}-{nama}.png', omit_background=True)
            lapor(ok, f'{gaya}/{nama}', ' '.join(teks.split())[:100] + (' ' + str(pg._err) if pg._err else ''))
            pg.close()
    # menegak: QR beralah kepada amaran waktu
    pg = buka(f'{BASE}/?qr=sentiasa&uji=2026-11-25T20:14:10')
    lapor(not pg.evaluate("document.getElementById('el-jam').classList.contains('papar-qr')"), 'menegak/qr-beralah-pada-amaran'); pg.close()
    # teks tidak terlalu kecil (semakan live MKSLB 1 Dis): tiada teks siaran < 20px
    pg = buka(f'{BASE}/?uji=2026-11-25T21:30')
    kecil = pg.evaluate("""[...document.querySelectorAll('#kanvas *')].filter(e=>e.childNodes.length&&[...e.childNodes].some(n=>n.nodeType===3&&n.textContent.trim())&&e.offsetParent!==null)
      .map(e=>[e.id||e.className,parseFloat(getComputedStyle(e).fontSize)]).filter(x=>x[1]<20)""")
    lapor(not kecil, 'saiz-teks-min-20px', str(kecil)); pg.close()
    # tema warna ikut CONFIG
    if EMAS:
        pg = buka(f'{BASE}/?uji=2026-11-25T21:30')
        v = pg.evaluate("getComputedStyle(document.documentElement).getPropertyValue('--emas-60')")
        r, g, bb = int(EMAS[1:3], 16), int(EMAS[3:5], 16), int(EMAS[5:7], 16)
        lapor(f'{r},{g},{bb}' in v.replace(' ', ''), 'tema-garis-ikut-config', v); pg.close()

    # ---- dock operator ----
    for nama, q, jangka in [('op-bersedia', 'mod=operator&uji=2026-11-25T20:20', 'Bersedia' if SCENE else 'Isyak'),
                            ('op-masuk', 'mod=operator&uji=2026-11-25T20:24', 'Tukar ke scene' if SCENE else 'Telah masuk')]:
        pg = buka(f'{BASE}/?{q}', op=True)
        teks = pg.inner_text('#operator')
        pg.screenshot(path=OUT / f'{NAMA}-{nama}.png', full_page=True)
        lapor(jangka.lower() in teks.lower() and not pg._err, nama, ' '.join(teks.split())[:90]); pg.close()
    pg = buka(f'{BASE}/?mod=operator&uji=2026-11-25T20:30', op=True)
    pg.set_viewport_size({'width': 380, 'height': 360}); pg.wait_for_timeout(200)
    boleh = pg.evaluate("(()=>[document.scrollingElement,document.body].some(s=>{s.scrollTop=9999;return s.scrollTop>0}))()")
    if DOCK_LT: lapor(boleh and pg.evaluate("document.getElementById('op-lt').open"), 'dock-boleh-skrol-dan-lt-terbuka')
    else: lapor(pg.evaluate("!document.getElementById('op-lt')") and not pg._err, 'dock-tanpa-kawalan-lt (CONFIG dock:false)')
    pg.close()

    # ---- lower third: dock -> overlay ----
    if DOCK_LT:
        def lt(pg):
            return pg.evaluate("(()=>{const e=document.getElementById('el-lt');return e?{papar:e.classList.contains('papar'),atas:document.getElementById('lt-atas').textContent,bawah:document.getElementById('lt-bawah').textContent}:null})()")
        c2 = b.new_context()
        pg = buka(f'{BASE}/?uji=2026-11-25T20:30', c=c2)
        lapor(lt(pg) is None or 'lt=1' in HTML, 'lt-tiada-tanpa-lt1', str(lt(pg))); pg.close()
        dock = buka(f'{BASE}/?mod=operator&uji=2026-11-25T20:30', op=True, c=c2)
        ov = buka(f'{BASE}/?lt=1&qr=0&uji=2026-11-25T20:31', c=c2)
        dock.fill('#lt-p-nama', 'Ustaz Ujian Satu'); dock.fill('#lt-p-tajuk', 'Tajuk Ujian'); dock.click('#lt-papar')
        ov.wait_for_timeout(1400); s1 = lt(ov)
        lapor(s1['papar'] and s1['atas'] == 'Ustaz Ujian Satu' and s1['bawah'] == 'Tajuk Ujian', 'lt-papar', str(s1))
        ov.screenshot(path=OUT / f'{NAMA}-lt-papar.png', omit_background=True)
        dock.fill('#lt-p-nama', 'Ustaz Ujian Dua'); dock.click('#lt-papar')
        ov.wait_for_timeout(300); s2a = lt(ov); ov.wait_for_timeout(1400); s2 = lt(ov)
        lapor((not s2a['papar']) and s2['papar'] and s2['atas'] == 'Ustaz Ujian Dua', 'lt-tukar-orang-keluar-dulu', f'{s2a} -> {s2}')
        dock.click('#lt-sorok'); ov.wait_for_timeout(1000); s3 = lt(ov)
        lapor(not s3['papar'], 'lt-sorok', str(s3))
        sumber = dock.inner_text('#lt-sah'); ov.close()
        # auto: tiada Papar aktif, tanda auto -> muncul pada minit jadual sahaja
        dock.check('#lt-auto'); dock.wait_for_timeout(300)
        mm = 30 + ((LT_MULA - 30) % LT_SEL)
        ov = buka(f'{BASE}/?lt=1&qr=0&uji=2026-11-25T20:{mm:02d}:03', c=c2, tunggu=1600)
        ov2 = buka(f'{BASE}/?lt=1&qr=0&uji=2026-11-25T20:{mm+1:02d}:03', c=c2, tunggu=1600)
        lapor(lt(ov)['papar'] and not lt(ov2)['papar'], f'lt-auto-minit-{mm}-sahaja', f'{lt(ov)} / {lt(ov2)}'); ov.close(); ov2.close()
        # luput sesi: Papar malam tadi tidak tersangkut pagi esok
        dock.fill('#lt-p-nama', 'Ustaz Semalam'); dock.click('#lt-papar'); dock.uncheck('#lt-auto'); dock.wait_for_timeout(300)
        ov = buka(f'{BASE}/?lt=1&qr=0&uji=2026-11-26T08:00', c=c2, tunggu=1600)
        lapor(not lt(ov)['papar'], 'lt-luput-bila-sesi-bertukar', str(lt(ov))); ov.close()
        lapor(not dock._err, 'dock-tiada-ralat-js', str(dock._err)); dock.close(); c2.close()

    # ---- gaya khutbah (lapisan latar) ----
    pg = buka(f'{BASE}/?gaya=khutbah&uji=2026-11-27T13:20')
    info = pg.evaluate("""(()=>{const g=i=>document.getElementById(i), r=document.querySelector('.kh-slaid').getBoundingClientRect();
      return {label:document.querySelector('.langsung').innerText.trim(), qr:!!g('el-qr'), lt:!!g('el-lt'), jam:g('jam-masa').textContent,
        hijri:g('jam-hijri').textContent, khatib:getComputedStyle(g('kh-khatib')).visibility, slaid:[Math.round(r.width-4),Math.round(r.height-4)]}})()""")
    pg.screenshot(path=OUT / f'{NAMA}-khutbah.png', omit_background=True)
    lapor(not pg._err and not info['qr'] and not info['lt'] and info['jam'] != '--.--' and 'KHUTBAH' in info['label'].upper() and info['khatib'] == 'hidden',
          'khutbah-render (tiada QR/LT, plat khatib tersorok bila kosong)', str(info)); pg.close()
    pg = buka(f'{BASE}/?gaya=khutbah&nisbah=4:3&uji=2026-11-27T13:20')
    w, h = pg.evaluate("(()=>{const r=document.querySelector('.kh-slaid').getBoundingClientRect();return [Math.round(r.width-4),Math.round(r.height-4)]})()")
    lapor(abs(w / h - 4 / 3) < 0.01 and h == 875, 'khutbah-nisbah-4:3', f'{w}x{h}'); pg.close()
    if KH_AKTIF:
        c3 = b.new_context()
        dock = buka(f'{BASE}/?mod=operator&uji=2026-11-27T13:00', op=True, c=c3)
        ov = buka(f'{BASE}/?gaya=khutbah&uji=2026-11-27T13:01', c=c3)
        dock.fill('#kh-i-khatib', 'Imam Ujian'); dock.fill('#kh-i-tajuk', 'Tajuk Khutbah Ujian'); dock.click('#kh-papar')
        ov.wait_for_timeout(800)
        k1 = ov.evaluate("[document.getElementById('kh-nama').textContent, document.getElementById('kh-tajuk-teks').textContent, getComputedStyle(document.getElementById('kh-khatib')).visibility]")
        ov.screenshot(path=OUT / f'{NAMA}-khutbah-isi.png', omit_background=True)
        lapor(k1 == ['Imam Ujian', 'Tajuk Khutbah Ujian', 'visible'], 'khutbah-dock-ke-overlay', str(k1)); ov.close()
        ov = buka(f'{BASE}/?gaya=khutbah&uji=2026-12-04T13:01', c=c3)
        k2 = ov.evaluate("getComputedStyle(document.getElementById('kh-khatib')).visibility")
        lapor(k2 == 'hidden', 'khutbah-luput-minggu-depan', k2); ov.close()
        n = dock.evaluate("document.querySelectorAll('#kh-preset button').length")
        lapor(not dock._err and dock.evaluate("document.getElementById('op-kh').open"), f'dock-khutbah-terbuka-hari-jumaat ({n} preset)'); dock.close(); c3.close()
    else:
        pg = buka(f'{BASE}/?mod=operator&uji=2026-11-27T13:00', op=True)
        lapor(pg.evaluate("!document.getElementById('op-kh')"), 'dock-tanpa-khutbah (khutbah.aktif false)'); pg.close()

    # ---- luar talian ----
    pg = buka(f'{BASE}/?uji=2026-11-25T21:30', offline=True)
    ok = not pg._err and pg.inner_text('#jam-masa') != '--.--' and pg.evaluate(
        "(()=>{const s=document.getElementById('seterusnya');return s.classList.contains('kosong')||s.style.visibility==='hidden'})()")
    lapor(ok, 'luar-talian (jam jalan, baris disorok, tiada ralat JS)', str(pg._err)); pg.close()

    # ---- URL tanpa '/' (folder dalam repo templat sahaja) ----
    if SLUG != '.':
        pg = buka(f'{BASE}?qr=sentiasa&uji=2026-11-25T21:30', html_tanpa_slash=HTML)
        imej = pg.evaluate('[...document.images].map(i=>[i.src.split("/").pop(), i.naturalWidth>0])')
        lapor(all(w for n, w in imej if n not in ASET_TIADA), 'url-tanpa-slash', str(imej)); pg.close()
    b.close()
print('\nKEPUTUSAN:', 'LULUS' if not gagal else f'{gagal} GAGAL'); sys.exit(1 if gagal else 0)
