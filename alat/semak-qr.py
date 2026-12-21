"""Semak imej QR infaq sebelum deploy (serah tugas, pengajaran #5).

Guna:  python3 semak-qr.py <folder-surau>/qr-infaq.webp
Perlu: pip install opencv-python-headless pillow

1. Decode imej asal.
2. Resize ke saiz paparan sebenar (368px dalam kanvas 1920, dan 0.5x untuk FB Live 960px) dan decode semula.
3. Jika payload DuitNow/EMVCo (berakhir tag 63 '6304xxxx'), sahkan CRC16.
"""
import sys
import cv2
import numpy as np
from PIL import Image


def crc16_ccitt(data: bytes) -> str:
    crc = 0xFFFF
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) if crc & 0x8000 else (crc << 1)
            crc &= 0xFFFF
    return f'{crc:04X}'


def decode(img_rgb):
    det = cv2.QRCodeDetector()
    bgr = cv2.cvtColor(img_rgb, cv2.COLOR_RGB2BGR)
    teks, _, _ = det.detectAndDecode(bgr)
    return teks or None


def main(laluan):
    im = Image.open(laluan).convert('RGBA')
    latar = Image.new('RGBA', im.size, (255, 255, 255, 255))   # kad QR berlatar putih
    rgb = np.array(Image.alpha_composite(latar, im).convert('RGB'))
    hasil, ok = {}, True
    hasil['asal %dx%d' % im.size] = decode(rgb)
    for nama, px in [('paparan 368px', 368), ('FB 0.5x 184px', 184)]:
        kecil = np.array(Image.fromarray(rgb).resize((px, px * im.size[1] // im.size[0]), Image.LANCZOS))
        hasil[nama] = decode(kecil)
    payload = hasil['asal %dx%d' % im.size]
    for k, v in hasil.items():
        print(f'{"OK  " if v else "GAGAL"} {k}: {"boleh dibaca" if v else "TIDAK boleh dibaca"}')
        ok &= bool(v)
    if payload and payload.startswith('00') and payload[-8:-4] == '6304':
        i = payload.rfind('6304')
        if i < 0 or len(payload) != i + 8:
            print('GAGAL CRC: tag 63 tiada di hujung payload'); ok = False
        else:
            kira, tertulis = crc16_ccitt(payload[:i + 4].encode()), payload[i + 4:].upper()
            print(f'{"OK  " if kira == tertulis else "GAGAL"} CRC DuitNow: tertulis {tertulis}, dikira {kira}')
            ok &= kira == tertulis
    elif payload:
        print('INFO payload bukan EMVCo/DuitNow (URL atau lain-lain):', payload[:60])
    print('\nKEPUTUSAN:', 'LULUS' if ok else 'JANGAN DEPLOY — minta imej QR asal dari bank')
    sys.exit(0 if ok else 1)


if __name__ == '__main__':
    main(sys.argv[1])
