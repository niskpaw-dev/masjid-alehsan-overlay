"""Ujian Playwright untuk satu folder/repo surau (enjin 20261210.2+).

Guna (dari root repo):
  python3 alat/uji/uji.py            # index.html di root (repo klien)
  python3 alat/uji/uji.py <slug>     # folder dalam repo templat
Perlu: pip install playwright && playwright install chromium
Helper waktu solat dimock (mock-helper.js); tarikh uji 25–27 Nov 2026 (27 = Jumaat),
serta lintas tahun 31 Dis 2026 -> 1 Jan 2027 (1 Jan 2027 = Jumaat).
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
    def buka(url, op=False, offline=False, tunggu=1500, html_tanpa_slash=None, c=None, html=None):
        pg = (c or ctx).new_page(); pg.set_viewport_size({'width': 380, 'height': 640} if op else {'width': 1920, 'height': 1080})
        pg.route(HELPER, (lambda r: r.abort()) if offline else (lambda r: r.fulfill(status=200, content_type='application/javascript', body=MOCK)))
        if html_tanpa_slash: pg.route(re.compile(re.escape(BASE) + r'\?.*'), lambda r: r.fulfill(status=200, content_type='text/html', body=html_tanpa_slash))
        if html: pg.route(re.compile(re.escape(BASE + '/') + r'(index\.html)?\?.*'), lambda r: r.fulfill(status=200, content_type='text/html', body=html))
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

    # ---- ticker ----
    # CONFIG.ticker disuntik supaya ujian sama untuk semua klien, termasuk CONFIG lama yang tiada blok ticker
    def html_tk(js): return re.sub(r"(\n/\* =+ CONFIG TAMAT)", lambda m: '\nCONFIG.ticker = ' + js + ';' + m.group(1), HTML, count=1)
    TK = html_tk("{ aktif:true, teks:['Mesej satu', 'Mesej <b>dua</b> & tiga'], laju:90 }")
    U = 'uji=2026-11-25T21:30'
    TK_INFO = """(()=>{const e=document.getElementById('el-ticker');if(!e)return null;const r=e.getBoundingClientRect(),l=document.getElementById('tk-landasan').getBoundingClientRect();
      return {atas:Math.round(r.top),bawah:Math.round(r.bottom),kiri:l.left,kanan:l.right,sorok:e.classList.contains('sorok'),
        set:document.querySelector('.tk-set')?document.querySelector('.tk-set').getBoundingClientRect().width:0,
        teks:[...document.querySelectorAll('.tk-set:first-child .tk-mesej')].map(x=>x.textContent)}})()"""
    def tk(pg): return pg.evaluate(TK_INFO)
    # CONFIG lama (tiada blok ticker): tiada apa berubah, supaya tak keluar dua ticker dengan yang dalam OBS
    pg = buka(f'{BASE}/?{U}', html=html_tk('undefined')); d = buka(f'{BASE}/?mod=operator&{U}', op=True, html=html_tk('undefined'))
    lapor(tk(pg) is None and d.evaluate("!document.getElementById('op-tk')") and not pg._err + d._err, 'ticker-tiada-jika-config-lama'); pg.close(); d.close()
    pg = buka(f'{BASE}/?ticker=0&{U}', html=TK); lapor(tk(pg) is None and not pg._err, 'ticker-0-mematikan'); pg.close()
    # kedudukan, dan tidak bertindih dengan elemen lain dalam setiap gaya
    for gaya in ['menegak', 'melebar', 'khutbah']:
        c5 = b.new_context()
        c5.add_init_script("localStorage.setItem('overlay-lt', JSON.stringify({slot:{penceramah:{nama:'Ustaz Ujian',tajuk:'Tajuk',sesi:'2026-11-25M'}},papar:'penceramah',paparSesi:'2026-11-25M'}))")
        pg = buka(f'{BASE}/?gaya={gaya}&lt=1&qr=sentiasa&khatib=Imam&tajuk=Tajuk&{U}', html=TK, c=c5, tunggu=2500)
        i = tk(pg)
        bawah = pg.evaluate("Math.max(...[...document.querySelectorAll('#kanvas *')].filter(e=>!e.closest('.ticker')&&!e.matches('.kh-latar')&&e.getClientRects().length).map(e=>e.getBoundingClientRect().bottom))")
        pg.screenshot(path=OUT / f'{NAMA}-ticker-{gaya}.png', omit_background=True)
        lapor(i and i['atas'] == 1013 and i['bawah'] == 1080 and not i['sorok'] and bawah <= 1013 and not pg._err, f'ticker/{gaya}-tidak-bertindih', f'elemen lain tamat y={bawah:.0f} {pg._err or ""}')
        c5.close()
    pg = buka(f'{BASE}/?gaya=khutbah&{U}', html=html_tk("{ aktif:true, khutbah:false }")); lapor(tk(pg) is None, 'ticker-khutbah-false'); pg.close()
    # gerakan: laju betul, jalur sentiasa penuh sepanjang gelung, teks pendek dan panjang
    for nama, js in [('pendek', "['ABC']"), ('panjang', "['" + 'Makluman panjang ' * 30 + "']")]:
        pg = buka(f'{BASE}/?{U}', html=html_tk('{ aktif:true, laju:90, teks:' + js + ' }'))
        r = pg.evaluate("""(()=>{const l=document.getElementById('tk-landasan'),a=l.getAnimations().find(x=>x.effect.getTiming().iterations===Infinity),D=a.effect.getTiming().duration;a.pause();
          const at=t=>{a.currentTime=t;return l.getBoundingClientRect()};const s=[0,.25,.5,.75,.9999].map(k=>at(D*k));
          return {penuh:s.every(x=>x.left<=0.01&&x.right>=1920),laju:at(0).left-at(1000).left,lompat:at(D-1).left+document.querySelector('.tk-set').getBoundingClientRect().width}})()""")
        lapor(r['penuh'] and abs(r['laju'] - 90) < 1 and abs(r['lompat']) < 1.5, f'ticker-gelung-{nama}', str(r)); pg.close()
    # dock -> overlay, kekal selepas refresh, HTML tidak ditafsir
    c5 = b.new_context()
    ov = buka(f'{BASE}/?{U}', html=TK, c=c5); dock = buka(f'{BASE}/?mod=operator&{U}', op=True, html=TK, c=c5)
    a = tk(ov)['teks']
    dock.click('#op-tk summary'); dock.fill('#tk-teks', '  Gotong-royong Ahad  \n\n<img src=x onerror=alert(1)>'); dock.click('#tk-papar'); ov.wait_for_timeout(900)
    t = tk(ov)['teks']; dock.locator('#op-tk').screenshot(path=OUT / f'{NAMA}-ticker-dock.png')
    ov.close(); ov = buka(f'{BASE}/?{U}', html=TK, c=c5); t2 = tk(ov)['teks']
    baru = ['Gotong-royong Ahad', '<img src=x onerror=alert(1)>']
    lapor(a == ['Mesej satu', 'Mesej <b>dua</b> & tiga'] and t == baru and t2 == baru, 'ticker-dock-ke-overlay', f'{t} / refresh {t2}')
    dock.click('#tk-sorok'); ov.wait_for_timeout(900); s1 = tk(ov); dock.click('#tk-papar'); ov.wait_for_timeout(900); s2 = tk(ov)
    lapor(s1['sorok'] and s1['atas'] >= 1080 and not s2['sorok'] and s2['teks'] == baru, 'ticker-sorok-papar', f"{s1['atas']} -> {s2['atas']}")
    dock.click('#tk-asal'); ov.wait_for_timeout(900); s3 = tk(ov)['teks']
    lapor(s3 == a and not ov._err + dock._err, 'ticker-teks-asal', str(s3)); c5.close()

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
    # khutbah pada Jumaat sebenar merentas tahun: 1 Jan 2027
    pg = buka(f'{BASE}/?gaya=khutbah&uji=2027-01-01T13:20')
    info = pg.evaluate("""(()=>{const g=i=>document.getElementById(i);return {hari:g('lj-masihi').textContent, hijri:g('jam-hijri').textContent,
      jam:g('jam-masa').textContent, label:document.querySelector('.langsung').innerText.trim(), qr:!!g('el-qr'), lt:!!g('el-lt')}})()""")
    pg.screenshot(path=OUT / f'{NAMA}-khutbah-1jan2027.png', omit_background=True)
    lapor(not pg._err and info['hari'] == 'Jumaat, 1 Jan 2027' and info['hijri'].startswith('21 Rejab') and info['jam'] == '1.20'
          and 'KHUTBAH' in info['label'].upper() and not info['qr'] and not info['lt'], 'khutbah-jumaat-1jan2027', str(info)); pg.close()
    # dock khutbah lintas tahun. Jika CONFIG khutbah.aktif false (cth _templat), uji dengan salinan aktif: true.
    # CONFIG tanpa kunci khutbah langsung (cth Al-Falah): suntik khutbah: { aktif: true }.
    if KH_AKTIF: HTML_KH = HTML
    elif re.search(r"khutbah:\s*\{\s*aktif:", CFG): HTML_KH = re.sub(r"(khutbah:\s*\{\s*aktif:\s*)false", r"\1true", HTML, count=1)
    else: HTML_KH = HTML.replace('var CONFIG = {', 'var CONFIG = {\n  khutbah: { aktif: true },', 1)
    c4 = b.new_context()   # konteks baru: tiada pilihan buka/tutup dock tersimpan
    dock = buka(f'{BASE}/?mod=operator&uji=2026-12-31T13:00', op=True, c=c4, html=HTML_KH)
    kh_khamis = dock.evaluate("document.getElementById('op-kh').open"); dock.close()
    dock = buka(f'{BASE}/?mod=operator&uji=2026-12-25T13:00', op=True, c=c4, html=HTML_KH)
    dock.fill('#kh-i-khatib', 'Khatib Tahun Lepas'); dock.fill('#kh-i-tajuk', 'Tajuk 2026'); dock.click('#kh-papar'); dock.close()
    ov = buka(f'{BASE}/?gaya=khutbah&uji=2027-01-01T13:01', c=c4, html=HTML_KH)
    k_lama = ov.evaluate("getComputedStyle(document.getElementById('kh-khatib')).visibility"); ov.close()
    dock = buka(f'{BASE}/?mod=operator&uji=2027-01-01T13:00', op=True, c=c4, html=HTML_KH)
    kh_jumaat = dock.evaluate("document.getElementById('op-kh').open")
    ov = buka(f'{BASE}/?gaya=khutbah&uji=2027-01-01T13:01', c=c4, html=HTML_KH)
    dock.fill('#kh-i-khatib', 'Khatib 2027'); dock.fill('#kh-i-tajuk', 'Tajuk Awal Tahun'); dock.click('#kh-papar'); ov.wait_for_timeout(800)
    k_baru = ov.evaluate("[document.getElementById('kh-nama').textContent, document.getElementById('kh-tajuk-teks').textContent, getComputedStyle(document.getElementById('kh-khatib')).visibility]")
    ov.screenshot(path=OUT / f'{NAMA}-khutbah-1jan2027-isi.png', omit_background=True)
    lapor(not kh_khamis and kh_jumaat and not dock._err, 'dock-khutbah-tutup-khamis-31dis-buka-jumaat-1jan', f'khamis={kh_khamis} jumaat={kh_jumaat}')
    lapor(k_lama == 'hidden', 'khutbah-25dis2026-luput-pada-1jan2027', k_lama)
    lapor(k_baru == ['Khatib 2027', 'Tajuk Awal Tahun', 'visible'] and not ov._err, 'khutbah-dock-ke-overlay-1jan2027', str(k_baru))
    ov.close(); dock.close(); c4.close()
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

    # ---- lintas tahun 31 Dis 2026 -> 1 Jan 2027 (1 Jan 2027 = Jumaat) ----
    def lj(pg): return pg.evaluate("(document.getElementById('lj-masihi')||{}).textContent||''")
    # malam 31 Dis: "selepas ini" mesti Subuh esok (data hari 2027-01-01 dari addDays)
    pg = buka(f'{BASE}/?uji=2026-12-31T21:30')
    teks = ' '.join(pg.inner_text('#kanvas').split()); panggil = pg.evaluate('window.__ujiPanggil')
    lapor(lj(pg) == 'Khamis, 31 Dis 2026' and 'subuh' in teks.lower() and '2027-01-01' in panggil and not pg._err,
          'tahun-31dis-subuh-esok-2027', teks[:90] + f' {panggil}'); pg.close()
    # detik tengah malam: tarikh, hijri dan data waktu dimuat semula tanpa reload
    pg = buka(f'{BASE}/?uji=2026-12-31T23:59:56', tunggu=800)
    a = [lj(pg), pg.inner_text('#jam-hijri')]
    pg.wait_for_timeout(6000)
    z = [lj(pg), pg.inner_text('#jam-hijri'), pg.inner_text('#jam-masa'), pg.inner_text('#jam-tempoh')]
    teks = ' '.join(pg.inner_text('#kanvas').split()); panggil = pg.evaluate('window.__ujiPanggil')
    pg.screenshot(path=OUT / f'{NAMA}-tahun-tengah-malam.png', omit_background=True)
    lapor(a[0] == 'Khamis, 31 Dis 2026' and z[0] == 'Jumaat, 1 Jan 2027' and z[1].startswith('21 Rejab') and z[2] == '12.00'
          and z[3] == 'PAGI' and 'subuh' in teks.lower() and '2027-01-02' in panggil and not pg._err,
          'tahun-detik-tengah-malam', f'{a} -> {z} {panggil} {pg._err or ""}'); pg.close()
    # Jumaat pertama 2027: Zohor jadi "Jumaat" (kedua-dua gaya)
    for gaya in ['menegak', 'melebar']:
        pg = buka(f'{BASE}/?gaya={gaya}&uji=2027-01-01T12:20')
        teks = ' '.join(pg.inner_text('#kanvas').split())
        ok = ('Jumaat' if JUMAAT else 'Zohor').lower() in teks.lower() and not pg._err
        if gaya == 'menegak': ok &= lj(pg) == 'Jumaat, 1 Jan 2027'
        lapor(ok, f'{gaya}/jumaat-1jan2027', teks[:90]); pg.close()

    # ---- luar talian ----
    pg = buka(f'{BASE}/?uji=2026-11-25T21:30', offline=True)
    ok = not pg._err and pg.inner_text('#jam-masa') != '--.--' and pg.evaluate(
        "(()=>{const s=document.getElementById('seterusnya');return s.classList.contains('kosong')||s.style.visibility==='hidden'})()")
    lapor(ok, 'luar-talian (jam jalan, baris disorok, tiada ralat JS)', str(pg._err)); pg.close()
    # fon terbenam: semua permintaan luar disekat, fon mesti tetap dimuat (OBS mula tanpa internet)
    c4 = b.new_context(); luar = []
    c4.route(re.compile(r'^https?://(?!127\.0\.0\.1).*'), lambda r: (luar.append(r.request.url), r.abort()))
    for q, op in [('uji=2026-11-25T21:30', False), ('mod=operator&uji=2026-11-25T20:20', True)]:
        pg = buka(f'{BASE}/?{q}', op=op, offline=True, c=c4)
        fon = pg.evaluate("""(async()=>{await document.fonts.ready;
          const r=await Promise.all([...document.fonts].map(f=>f.load().then(()=>f.family+' '+f.weight+' ok',()=>f.family+' '+f.weight+' GAGAL')));
          return r})()""")
        perlu = ['Space Grotesk', 'JetBrains Mono'] if op else ['Cormorant Garamond', 'Plus Jakarta Sans', 'Amiri']
        ok = all(any(k in f and f.endswith(' ok') for f in fon) for k in perlu) and not any('GAGAL' in f for f in fon)
        lapor(ok, f"fon-terbenam-{'dock' if op else 'siaran'} (tanpa internet)", ', '.join(fon)); pg.close()
    lapor(not any('fonts.g' in u for u in luar), 'tiada-panggilan-google-fonts', str([u for u in luar if 'fonts.g' in u])); c4.close()

    # ---- URL tanpa '/' (folder dalam repo templat sahaja) ----
    if SLUG != '.':
        pg = buka(f'{BASE}?qr=sentiasa&uji=2026-11-25T21:30', html_tanpa_slash=HTML)
        imej = pg.evaluate('[...document.images].map(i=>[i.src.split("/").pop(), i.naturalWidth>0])')
        lapor(all(w for n, w in imej if n not in ASET_TIADA), 'url-tanpa-slash', str(imej)); pg.close()
    b.close()
print('\nKEPUTUSAN:', 'LULUS' if not gagal else f'{gagal} GAGAL'); sys.exit(1 if gagal else 0)
