"""The two screens as pictures, for the preview. In a game make them live text instead."""
import os, sys
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools'))
from paintkit import font, fonts, use_font
OUT, K = sys.argv[1], 2
BOLD = use_font('Malgun Gothic Bold', 'Apple SD Gothic Neo Bold', 'Noto Sans CJK KR Bold', 'NanumGothic Bold', text='편의점 커피')      # a till's software: one plain sans, two weights
PLAIN = BOLD.replace('Bold', 'Regular') if BOLD.replace('Bold', 'Regular') in fonts() else BOLD
F = lambda s, b=True: font(s * K, BOLD if b else PLAIN)
INK, PAPER, TEAL, SOFT, LINE = '#1d2b2a', '#f5f3ec', '#1f7a72', '#e4efec', '#cfd8d4'


def put(d, xy, text, size, fill, anchor='lm', bold=True):
    d.text((xy[0] * K, xy[1] * K), text, font=F(size, bold), fill=fill, anchor=anchor)


def box(d, x, y, w, h, fill, r=0, line=None):
    d.rounded_rectangle([x * K, y * K, (x + w) * K, (y + h) * K], r * K, fill=fill, outline=line, width=K)


def staff(lane, status, english, item, total, rows):
    W, H = 1000, 528
    im = Image.new('RGB', (W * K, H * K), PAPER); d = ImageDraw.Draw(im)
    box(d, 0, 0, W, 62, TEAL)
    put(d, (28, 31), '편의점', 30, 'white'); put(d, (134, 33), '야간 영업', 20, '#cfe9e4', bold=False)
    put(d, (W - 28, 32), 'POS  ' + lane, 22, 'white', 'rm')
    box(d, 24, 82, 590, 340, 'white', 10, LINE)
    box(d, 24, 82, 590, 46, SOFT, 10); box(d, 24, 110, 590, 18, SOFT)
    for x, t, a in ((48, '상품명', 'lm'), (420, '수량', 'mm'), (590, '금액', 'rm')):
        put(d, (x, 105), t, 18, '#54706b', a)
    for i in range(1, 5):
        d.line([40 * K, (128 + i * 58) * K, 598 * K, (128 + i * 58) * K], fill=LINE, width=K)
    for i, (n, q, p) in enumerate(rows):
        y = 157 + i * 58
        put(d, (48, y), n, 22, INK); put(d, (420, y), q, 21, INK, 'mm', False); put(d, (590, y), p, 22, INK, 'rm')
    if not rows:
        put(d, (319, 260), item, 26, '#8aa09b', 'mm')
    box(d, 634, 82, 342, 106, 'white', 10, LINE)
    box(d, 650, 98, 8, 74, '#e0a83c' if english != 'STANDBY' else '#7fb58d', 4)
    put(d, (676, 119), status, 27, INK); put(d, (676, 154), english, 17, '#6d827d', bold=False)
    box(d, 634, 204, 342, 218, INK, 10)
    put(d, (658, 238), '합계', 22, '#a9c4be')
    put(d, (952, 350), total + ' 원', 54, '#ffe29a', 'rm')
    for i, (t, c) in enumerate((('현금', TEAL), ('카드', TEAL), ('교통카드', TEAL), ('할인', '#6b7f7a'), ('취소', '#b8483f'))):
        box(d, 24 + i * 192.4, 442, 182, 64, c, 10)
        put(d, (24 + i * 192.4 + 91, 473), t, 24, 'white', 'mm')
    im.save(f'{OUT}/staff.png')


def customer(hello, english, total):
    W, H = 1000, 440
    im = Image.new('RGB', (W * K, H * K), PAPER); d = ImageDraw.Draw(im)
    box(d, 0, 0, W, 66, TEAL)
    put(d, (30, 33), '편의점', 33, 'white'); put(d, (W - 30, 34), '야간 영업', 22, '#cfe9e4', 'rm', False)
    put(d, (44, 150), hello, 60, INK); put(d, (46, 212), english, 26, '#6d827d', bold=False)
    box(d, 30, 268, W - 60, 142, INK, 14)
    put(d, (64, 339), '합계', 34, '#a9c4be'); put(d, (W - 64, 336), total + ' 원', 76, '#ffe29a', 'rm')
    im.save(f'{OUT}/customer.png')


staff('01', '스캔 중', 'SCAN', '', '4,900', [('참치 김밥', '1', '2,200'), ('까르보나라 라면', '1', '1,600'), ('감자칩', '1', '1,100')])
customer('어서 오세요', 'WELCOME', '4,900')
