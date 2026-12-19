"""Where everything sits. Shared by model.py and paint.py. x right and y back as the clerk sees it, z up from the counter."""
import math
TILT = math.asin(.3152)                 # how far the screens lean back
S, C = math.sin(TILT), math.cos(TILT)
STAFF, CUSTOMER = (0, -.767, 1.442), (0, .767, 1.442)
STAFF_GLASS, CUSTOMER_GLASS = (2.036, 1.074), (1.493, .656)

# key panel: origin = middle of the top plate, leaning toward the clerk
KEYS_AT, KEYS_SIZE, KEYS_LEAN = (1.98, -.93, .150), (1.56, .74), math.radians(9)
PITCH = .118
W, B, R, Y, G, D = 'f4f3ee', '9cc3dd', 'd9574c', 'f0c65a', '7fb58d', '5d646b'
ROWS = [
    '문구:B 봉투:B 커피:B 튀김:B | 조회:W 할인:W 쿠폰:W 적립:W | 교통:B 상품권:B 영수증:W 점검:W',
    '즉석:B 우유:B 빵:B 얼음:B | 7:D 8:D 9:D 지움:R | 카드:Y 현금:Y 간편:Y 반품:R',
    '도시락:W 김밥:W 라면:W 과자:W | 4:D 5:D 6:D 수량:W | 만원:G 오천:G 천원:G 취소:R',
    '음료:W 생수:W 차:W 잡화:W | 1:D 2:D 3:D 단가:W | 보류:W 복원:W 예:G 아니오:R',
    '위:W 아래:W 이전:W 다음:W | 0:D 00:D .:D 합계:Y | 열기:W 잠금:W 확인:G+',
]


def keys():
    """(x, y, width, text, colour) on the panel, in studs from its middle."""
    out = []
    for r, row in enumerate(ROWS):
        y, x = (2 - r) * PITCH * 1.04 - .012, -.715
        for block in row.split('|'):
            for key in block.split():
                text, tone = key.rsplit(':', 1)
                wide = 2 if tone.endswith('+') else 1
                out.append((x + PITCH * wide / 2, y, PITCH * wide - .014, text, globals()[tone[0]]))
                x += PITCH * wide
            x += .012
    return out


# card and signature pad, facing the customer (+y)
PAD_X, PAD_W = -1.14, .68
PAD_LOW, PAD_HIGH = (1.80, .13), (1.10, .44)      # (y, z) of the face's lower and upper edge
PAD_LEAN = math.atan2(PAD_HIGH[1] - PAD_LOW[1], PAD_LOW[0] - PAD_HIGH[0])
PAD_LEN = math.hypot(PAD_LOW[0] - PAD_HIGH[0], PAD_HIGH[1] - PAD_LOW[1])


def pad_keys():
    out = []
    for r, row in enumerate(('123', '456', '789', '*0#')):
        for c, text in enumerate(row):
            out.append(((c - 1) * .128 - .065, -.075 - r * .062, .112, text, 'f4f3ee'))
    for r, (text, tone) in enumerate((('취소', R), ('정정', Y), ('확인', G))):
        out.append((.225, -.085 - r * .079, .13, text, tone))
    return out
