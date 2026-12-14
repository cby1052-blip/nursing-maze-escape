"""간호학과 건물 탈출 – 픽셀아트 스프라이트 생성기 (sprite-forge 사용)

sprite-forge 의 Sprite(팔레트 기호 paint / dump), Limb·Pose(프레임마다 다리를 새로 그리는 걷기 DSL),
squash(몸이 디딘 발 위로 내려앉는 bob), export(spritesheet / gif) 를 써서
캐릭터(간호학생·경비) 4방향 걷기, 층별 바닥·벽 타일, 계단·출구, 아이템을 만든다.

실행:  python make_sprites.py      → out/ 에 PNG·GIF, 그리고 ../index.html 의 스프라이트 데이터 갱신
"""
from __future__ import annotations
import base64, io, json, os, random, re
import numpy as np
from PIL import Image
from spriteforge import Sprite, Limb, Pose, export

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
HTML = os.path.join(HERE, "..", "index.html")
os.makedirs(OUT, exist_ok=True)

OUTLINE = (34, 26, 44)


def blank(w, h, pal):
    return Sprite(np.zeros((h, w, 4), np.uint8), pal)


def rect(sp: Sprite, x0, y0, x1, y1, sym):
    for y in range(y0, y1 + 1):
        sp.paint(y, x0, sym * (x1 - x0 + 1))


def outline(sp: Sprite, colour=OUTLINE) -> Sprite:
    """투명 픽셀 중 불투명 픽셀과 4방향으로 맞닿은 곳을 외곽선 색으로 칠한다."""
    a = sp.a
    solid = a[..., 3] > 0
    n = np.zeros_like(solid)
    n[1:] |= solid[:-1]; n[:-1] |= solid[1:]; n[:, 1:] |= solid[:, :-1]; n[:, :-1] |= solid[:, 1:]
    edge = n & ~solid
    out = sp.copy()
    out.a[edge] = colour + (255,)
    return out


def mirror(sp: Sprite) -> Sprite:
    return Sprite(sp.a[:, ::-1].copy(), sp.pal)


def to_img(sp):
    return sp.image() if isinstance(sp, Sprite) else sp


def data_uri(im: Image.Image) -> str:
    buf = io.BytesIO(); im.save(buf, "PNG", optimize=True)
    return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()


# =====================================================================================
#  캐릭터 (16 x 20, 정면/뒷면/측면) – 몸통은 고정, 다리는 Limb 로 프레임마다 새로 그림
# =====================================================================================
CW, CH = 16, 20

STYLES = {
    "nurse": dict(
        pal={'s': (250, 214, 186), 'S': (226, 170, 142), 'h': (74, 46, 40), 'H': (120, 78, 60),
             'w': (244, 248, 252), 'W': (188, 206, 226), 'u': (96, 170, 220), 'U': (60, 120, 180),
             'p': (96, 170, 220), 'P': (62, 122, 178), 'b': (250, 250, 252), 'B': (176, 184, 200),
             'e': (44, 32, 56), 'm': (244, 150, 160), 'r': (226, 58, 72), 'c': (252, 252, 255)},
        cap="nurse", long_hair=True),
    "guard": dict(
        pal={'s': (240, 196, 160), 'S': (206, 150, 120), 'h': (40, 36, 40), 'H': (70, 64, 70),
             'w': (52, 72, 122), 'W': (34, 48, 88), 'u': (224, 190, 70), 'U': (170, 140, 40),
             'p': (40, 44, 62), 'P': (26, 28, 42), 'b': (30, 30, 36), 'B': (60, 60, 70),
             'e': (30, 24, 34), 'm': (226, 150, 130), 'r': (224, 190, 70), 'c': (40, 56, 100)},
        cap="police", long_hair=False),
}


def head_front(sp, st, dy=0, back=False):
    y = lambda v: v + dy
    # 모자
    if st["cap"] == "nurse":
        rect(sp, 6, y(1), 9, y(1), 'c'); rect(sp, 5, y(2), 10, y(2), 'c')
        sp.paint(y(1), 7, 'rr'); sp.paint(y(2), 7, 'rr')
    else:
        rect(sp, 5, y(1), 10, y(1), 'c'); rect(sp, 4, y(2), 11, y(2), 'c')
        sp.paint(y(1), 7, 'uu')
        rect(sp, 4, y(3), 11, y(3), 'W')               # 챙
    # 머리카락
    rect(sp, 4, y(3) if st["cap"] == "nurse" else y(4), 11, y(4), 'h')
    sp.paint(y(3) if st["cap"] == "nurse" else y(4), 5, 'H')
    if back:
        rect(sp, 3, y(4), 12, y(9), 'h')
        sp.paint(y(5), 5, 'HH'); sp.paint(y(6), 4, 'H')
        if st["long_hair"]:
            rect(sp, 4, y(10), 11, y(10), 'h')
        return
    # 얼굴
    rect(sp, 4, y(5), 11, y(9), 's')
    rect(sp, 4, y(5), 11, y(5), 'h'); sp.paint(y(5), 6, 's'); sp.paint(y(5), 9, 's')   # 앞머리
    sp.paint(y(9), 4, 'S'); sp.paint(y(9), 11, 'S')
    side = 'h'
    rect(sp, 3, y(4), 3, y(9 if st["long_hair"] else 7), side)
    rect(sp, 12, y(4), 12, y(9 if st["long_hair"] else 7), side)
    sp.paint(y(6), 6, 'e'); sp.paint(y(7), 6, 'e'); sp.paint(y(6), 9, 'e'); sp.paint(y(7), 9, 'e')
    sp.paint(y(8), 5, 'm'); sp.paint(y(8), 10, 'm')


def torso_front(sp, st, dy=0, arm=0, back=False):
    y = lambda v: v + dy
    sp.paint(y(10), 7, 'ss' if not back else 'SS')
    rect(sp, 4, y(11), 11, y(14), 'w')
    rect(sp, 11, y(11), 11, y(14), 'W')
    if not back:
        sp.paint(y(11), 7, 'uu')                         # 옷깃(V)
        sp.paint(y(12), 5, 'r' if st["cap"] == "nurse" else 'u')   # 명찰 / 배지
    else:
        rect(sp, 7, y(12), 8, y(14), 'W')
    # 팔 (좌우 반대 위상으로 흔들림)
    for x, a in ((3, arm), (12, -arm)):
        rect(sp, x, y(11), x, y(13) + a, 'w' if x == 3 else 'W')
        sp.paint(y(14) + a, x, 's')
    rect(sp, 5, y(15), 10, y(15), 'p')                   # 골반


def head_side(sp, st, dy=0):
    y = lambda v: v + dy
    if st["cap"] == "nurse":
        rect(sp, 6, y(1), 9, y(1), 'c'); rect(sp, 5, y(2), 10, y(2), 'c'); sp.paint(y(1), 8, 'r')
    else:
        rect(sp, 5, y(1), 10, y(1), 'c'); rect(sp, 4, y(2), 11, y(2), 'c'); rect(sp, 8, y(3), 12, y(3), 'W')
        sp.paint(y(1), 9, 'u')
    rect(sp, 5, y(3), 10, y(4), 'h')
    rect(sp, 5, y(5), 11, y(9), 's')
    rect(sp, 4, y(4), 7, y(9 if st["long_hair"] else 7), 'h')
    sp.paint(y(4), 5, 'H'); sp.paint(y(5), 5, 'H')
    sp.paint(y(5), 9, 'hh')                              # 앞머리
    sp.paint(y(6), 10, 'e'); sp.paint(y(7), 10, 'e')
    sp.paint(y(7), 12, 's')                              # 코
    sp.paint(y(8), 10, 'm')
    sp.paint(y(9), 8, 'S')


def torso_side(sp, st, dy=0, swing=0):
    y = lambda v: v + dy
    sp.paint(y(10), 7, 'ss')
    rect(sp, 5, y(11), 10, y(14), 'w')
    rect(sp, 5, y(11), 5, y(14), 'W')
    sp.paint(y(11), 9, 'u')
    rect(sp, 6, y(15), 9, y(15), 'p')
    # 팔: 어깨에서 손까지 행마다 x 오프셋
    xs = {0: [7, 7, 7, 7], 1: [7, 8, 8, 9], -1: [7, 6, 6, 5]}[swing]
    for i, x in enumerate(xs[:3]):
        sp.paint(y(11 + i), x, 'WW' if i == 0 else 'W')
    sp.paint(y(14), xs[3], 's')


# --- 다리 (sprite-forge Limb DSL) -------------------------------------------------------
def legs(st):
    pal = {k: st["pal"][k] for k in "pPbB"}
    front = Limb(start_row=16, rows={16: 'pP', 17: 'pP'},
                 feet={'flat': {0: 'bbB'}, 'lift': {0: 'bB'}}, palette=pal)
    side_near = Limb(start_row=16, rows={16: 'pp', 17: 'pp'},
                     feet={'flat': {0: 'bbb'}, 'heelup': {0: 'bB'}, 'lift': {0: 'bb'}}, palette=pal)
    side_far = Limb(start_row=16, rows={16: 'PP', 17: 'PP'},
                    feet={'flat': {0: 'BBB'}, 'heelup': {0: 'BB'}, 'lift': {0: 'BB'}}, palette=pal)
    return front, side_near, side_far


FRONT_POSES = {'STAND': Pose([0, 0, 0]), 'LIFT': Pose([0, 0, 0], foot='lift', skip=(17,))}
SIDE_POSES = {
    'FWD':   Pose([0, 1, 2], foot='flat'),
    'BACK':  Pose([0, -1, -2], foot='heelup'),
    'PASS':  Pose([0, 1, 1], foot='lift', skip=(17,)),
    'PLANT': Pose([0, 0, 0], foot='flat'),
}
# (왼다리 포즈, 오른다리 포즈, 몸 내려앉음?, 팔 흔들기)
FRONT_SEQ = [('LIFT', 'STAND', False, 1), ('STAND', 'STAND', True, 0),
             ('STAND', 'LIFT', False, -1), ('STAND', 'STAND', True, 0)]
# (가까운 다리, 먼 다리, 내려앉음?, 팔)  contact → pass → contact(반대) → pass
SIDE_SEQ = [('FWD', 'BACK', True, -1), ('PASS', 'PLANT', False, 0),
            ('BACK', 'FWD', True, 1), ('PLANT', 'PASS', False, 0)]


def character(style_name):
    st = STYLES[style_name]
    pal = dict(st["pal"])
    front, near, far = legs(st)
    dirs = {}

    for facing in ("down", "up"):
        frames = []
        for lp, rp, sink, arm in FRONT_SEQ:
            sp = blank(CW, CH, pal)
            if facing == "up":
                lp, rp = rp, lp
            front.draw(sp, 5, FRONT_POSES[lp])
            front.draw(sp, 9, FRONT_POSES[rp])
            up = blank(CW, CH, pal)
            head_front(up, st, back=(facing == "up"))
            torso_front(up, st, arm=arm, back=(facing == "up"))
            if sink:
                up = up.squash(16, 1)               # 디딘 발 위로 몸 전체가 1px 내려앉음
            sp = composite(sp, up)
            frames.append(outline(sp))
        dirs[facing] = frames

    right = []
    for np_, fp, sink, swing in SIDE_SEQ:
        sp = blank(CW, CH, pal)
        far.draw(sp, 8, SIDE_POSES[fp])             # 먼 다리 먼저
        near.draw(sp, 7, SIDE_POSES[np_])           # 가까운 다리를 위에
        up = blank(CW, CH, pal)
        head_side(up, st); torso_side(up, st, swing=swing)
        if sink:
            up = up.squash(16, 1)
        sp = composite(sp, up)
        right.append(outline(sp))
    dirs["right"] = right
    dirs["left"] = [mirror(f) for f in right]
    return dirs


def composite(below: Sprite, above: Sprite) -> Sprite:
    out = below.copy()
    m = above.a[..., 3] > 0
    out.a[m] = above.a[m]
    return out


def char_sheet(dirs):
    order = ["down", "left", "right", "up"]
    n = len(dirs["down"])
    sheet = Image.new("RGBA", (CW * n, CH * len(order)), (0, 0, 0, 0))
    for r, d in enumerate(order):
        for c, f in enumerate(dirs[d]):
            sheet.alpha_composite(f.image(), (c * CW, r * CH))
    return sheet


# =====================================================================================
#  타일 (16 x 16) – 층마다 다른 바닥/벽 색
# =====================================================================================
T = 16
THEMES = [  # 5층 → 1층
    dict(name="sim_lab",  floor=(206, 236, 226), grout=(170, 210, 196), wall=(232, 240, 236), stripe=(80, 180, 150)),
    dict(name="nurs_lab", floor=(208, 226, 244), grout=(170, 194, 222), wall=(236, 240, 246), stripe=(90, 150, 220)),
    dict(name="corridor", floor=(232, 222, 200), grout=(204, 190, 160), wall=(244, 238, 226), stripe=(200, 140, 80)),
    dict(name="office",   floor=(196, 150, 104), grout=(160, 116, 76),  wall=(238, 232, 222), stripe=(130, 90, 140)),
    dict(name="lobby",    floor=(226, 226, 230), grout=(190, 190, 200), wall=(240, 240, 244), stripe=(70, 110, 170)),
]


def shade(c, k):
    return tuple(max(0, min(255, int(v * k))) for v in c)


def floor_tile(th, variant, seed):
    rnd = random.Random(seed)
    pal = {'f': th["floor"], 'g': th["grout"], 'l': shade(th["floor"], 1.06), 'd': shade(th["floor"], 0.93)}
    sp = blank(T, T, pal)
    rect(sp, 0, 0, T - 1, T - 1, 'f')
    if th["name"] == "office":                      # 나무 마루
        for yy in range(0, T, 4):
            rect(sp, 0, yy, T - 1, yy, 'g')
            j = (yy // 4 * 7 + variant * 5) % T
            sp.paint(yy + 1, j, 'g'); sp.paint(yy + 2, j, 'g'); sp.paint(yy + 3, j, 'g')
            sp.paint(yy + 2, (j + 9) % T, 'd'); sp.paint(yy + 1, (j + 4) % T, 'l')
    else:                                           # 병원 비닐 타일
        rect(sp, 0, 0, T - 1, 0, 'g'); rect(sp, 0, 0, 0, T - 1, 'g')
        rect(sp, 1, 1, T - 1, 1, 'l'); rect(sp, 1, 1, 1, T - 1, 'l')
        if th["name"] == "lobby":                   # 대리석 무늬
            x, y = rnd.randrange(2, 14), rnd.randrange(2, 14)
            for _ in range(10):
                sp.paint(y, x, 'd'); x = max(2, min(15, x + rnd.choice((-1, 1)))); y = max(2, min(15, y + rnd.choice((0, 1))))
        for _ in range(4 + variant * 2):           # 칩 무늬
            sp.paint(rnd.randrange(2, T), rnd.randrange(2, T), rnd.choice('dl'))
    return sp


def wall_top(th):
    pal = {'a': (58, 70, 92), 'b': (78, 92, 118), 'c': (44, 52, 70)}
    sp = blank(T, T, pal)
    rect(sp, 0, 0, T - 1, T - 1, 'a')
    rect(sp, 0, 0, T - 1, 1, 'b'); rect(sp, 0, 0, 0, T - 1, 'b')
    rect(sp, 0, T - 1, T - 1, T - 1, 'c'); rect(sp, T - 1, 0, T - 1, T - 1, 'c')
    for yy in (5, 10):
        rect(sp, 2, yy, 13, yy, 'c')
    return sp


def wall_front(th, kind):
    """윗면 4px + 벽면 12px (핸드레일 줄무늬, 걸레받이). kind 로 게시판/창문/포스터/소화기."""
    pal = {'a': (58, 70, 92), 'b': (78, 92, 118), 'w': th["wall"], 'W': shade(th["wall"], 0.88),
           's': th["stripe"], 'S': shade(th["stripe"], 0.75), 'k': (70, 64, 70), 'K': (40, 36, 44),
           'o': (196, 150, 96), 'O': (160, 116, 70), 'p': (250, 250, 246), 'y': (250, 214, 90),
           'g': (150, 200, 236), 'G': (110, 160, 210), 'h': (230, 246, 255), 'r': (214, 52, 58), 'R': (150, 30, 40),
           'n': (80, 170, 110)}
    sp = blank(T, T, pal)
    rect(sp, 0, 0, T - 1, 3, 'a'); rect(sp, 0, 0, T - 1, 0, 'b')
    rect(sp, 0, 4, T - 1, T - 1, 'w')
    rect(sp, 0, 4, T - 1, 4, 'W')
    rect(sp, 0, 11, T - 1, 11, 's'); rect(sp, 0, 12, T - 1, 12, 'S')
    rect(sp, 0, 14, T - 1, 15, 'k'); rect(sp, 0, 15, T - 1, 15, 'K')
    if kind == "board":
        rect(sp, 3, 5, 12, 10, 'O'); rect(sp, 4, 6, 11, 9, 'o')
        rect(sp, 5, 6, 7, 8, 'p'); rect(sp, 9, 7, 10, 9, 'y'); sp.paint(6, 9, 'r')
    elif kind == "window":
        rect(sp, 3, 5, 12, 10, 'K'); rect(sp, 4, 6, 11, 9, 'G'); rect(sp, 4, 6, 7, 7, 'g')
        rect(sp, 7, 6, 7, 9, 'K'); sp.paint(6, 4, 'h'); sp.paint(6, 9, 'h')
    elif kind == "poster":                          # 손위생 포스터
        rect(sp, 5, 5, 10, 10, 'p'); rect(sp, 5, 5, 10, 5, 'n')
        rect(sp, 7, 7, 8, 9, 'g'); sp.paint(7, 6, 'g'); sp.paint(7, 9, 'g')
    elif kind == "extinguisher":
        rect(sp, 7, 5, 8, 5, 'K'); rect(sp, 6, 6, 9, 13, 'r'); rect(sp, 9, 6, 9, 13, 'R'); sp.paint(8, 7, 'p')
    return sp


def stairs_tile(locked):
    pal = {'a': (58, 70, 92), 'f': (120, 128, 140), 'F': (86, 92, 104), 'l': (168, 176, 186),
           'r': (226, 60, 70) if locked else (70, 210, 120), 'y': (250, 210, 70), 'k': (40, 44, 56)}
    sp = blank(T, T, pal)
    rect(sp, 0, 0, T - 1, T - 1, 'f')
    for i, yy in enumerate(range(2, T, 3)):         # 내려가는 계단: 아래로 갈수록 어두워짐
        rect(sp, 1, yy, T - 2, yy, 'l' if i < 2 else 'F')
        rect(sp, 1, yy + 1, T - 2, yy + 1, 'F' if i < 2 else 'k')
        sp.paint(yy, 1, 'y'); sp.paint(yy, T - 2, 'y')
    rect(sp, 0, 0, 0, T - 1, 'a'); rect(sp, T - 1, 0, T - 1, T - 1, 'a')
    rect(sp, 5, 0, 10, 1, 'r')                      # 잠금 표시등
    return sp


def exit_tile(locked):
    pal = {'a': (58, 70, 92), 'g': (150, 210, 236), 'G': (100, 160, 200), 'h': (230, 248, 255),
           'm': (150, 156, 170), 'e': (40, 180, 90) if not locked else (200, 60, 70), 'w': (250, 250, 250)}
    sp = blank(T, T, pal)
    rect(sp, 0, 0, T - 1, T - 1, 'm')
    rect(sp, 2, 4, 7, T - 1, 'G'); rect(sp, 8, 4, 13, T - 1, 'G')
    rect(sp, 2, 4, 4, 9, 'g'); rect(sp, 8, 4, 10, 9, 'g'); sp.paint(5, 3, 'h'); sp.paint(5, 9, 'h')
    sp.paint(10, 6, 'm'); sp.paint(10, 9, 'm')
    rect(sp, 3, 0, 12, 2, 'e')                      # 비상구 표지
    sp.paint(1, 5, 'w'); sp.paint(0, 6, 'w'); sp.paint(1, 7, 'ww'); sp.paint(2, 6, 'w'); sp.paint(2, 8, 'w')
    sp.paint(1, 10, 'ww')
    return sp


# --- 아이템 ---------------------------------------------------------------------------------
def item(kind):
    pal = {'w': (248, 250, 252), 'W': (196, 206, 220), 'b': (70, 130, 210), 'B': (40, 90, 160),
           'r': (226, 56, 66), 'R': (160, 30, 40), 's': (250, 214, 186), 'h': (74, 46, 40),
           'g': (90, 200, 110), 'G': (50, 140, 70), 'y': (250, 214, 80), 'Y': (200, 160, 40), 'k': (50, 50, 60)}
    sp = blank(T, T, pal)
    if kind == "card":
        rect(sp, 6, 1, 9, 1, 'r'); sp.paint(2, 5, 'r'); sp.paint(2, 10, 'r'); sp.paint(3, 7, 'kk')   # 목걸이줄
        rect(sp, 3, 4, 12, 12, 'w'); rect(sp, 3, 4, 12, 5, 'b'); rect(sp, 3, 12, 12, 12, 'W')
        rect(sp, 4, 7, 6, 10, 's'); rect(sp, 4, 7, 6, 7, 'h')                                       # 사진
        rect(sp, 8, 7, 11, 7, 'B'); rect(sp, 8, 9, 10, 9, 'W'); rect(sp, 8, 11, 11, 11, 'y')
    elif kind == "battery":
        rect(sp, 6, 2, 9, 3, 'Y'); rect(sp, 4, 4, 11, 13, 'g'); rect(sp, 10, 4, 11, 13, 'G')
        rect(sp, 5, 5, 5, 12, 'w')
        sp.paint(7, 8, 'y'); sp.paint(8, 7, 'yy'); sp.paint(9, 6, 'yyy'); sp.paint(10, 7, 'y')        # 번개
    elif kind == "kit":
        rect(sp, 6, 3, 9, 4, 'R'); rect(sp, 7, 4, 8, 4, 'k')
        rect(sp, 2, 5, 13, 13, 'w'); rect(sp, 2, 12, 13, 13, 'W'); rect(sp, 13, 5, 13, 13, 'W')
        rect(sp, 7, 6, 8, 11, 'r'); rect(sp, 5, 8, 10, 9, 'r')
    return outline(sp)


# =====================================================================================
def main():
    S = {}
    # 캐릭터
    for name in ("nurse", "guard"):
        dirs = character(name)
        sheet = char_sheet(dirs)
        sheet.save(f"{OUT}/{name}_sheet_1x.png")
        export.up(sheet, 8).save(f"{OUT}/{name}_sheet_8x.png")
        for d in ("down", "right"):
            export.gif(dirs[d], f"{OUT}/{name}_walk_{d}.gif", ms=140, scale=10)
        S[name] = data_uri(sheet)
        print(name, "frames:", {d: len(f) for d, f in dirs.items()})
        if name == "nurse":
            with open(f"{OUT}/nurse_down0_dump.txt", "w", encoding="utf-8") as fh:
                fh.write(dirs["down"][0].copy().dump())

    # 타일
    for i, th in enumerate(THEMES):
        for v in range(2):
            S[f"floor{i}_{v}"] = data_uri(floor_tile(th, v, i * 10 + v).image())
        for kind in ("plain", "board", "window", "poster", "extinguisher"):
            S[f"wallF{i}_{kind}"] = data_uri(wall_front(th, kind).image())
    S["wallTop"] = data_uri(wall_top(THEMES[0]).image())
    for locked in (True, False):
        tag = "locked" if locked else "open"
        S[f"stairs_{tag}"] = data_uri(stairs_tile(locked).image())
        S[f"exit_{tag}"] = data_uri(exit_tile(locked).image())
    for k in ("card", "battery", "kit"):
        S[k] = data_uri(item(k).image())

    # 미리보기 아틀라스
    keys = [k for k in S if k not in ("nurse", "guard")]
    cols = 8
    atlas = Image.new("RGBA", (cols * (T + 2), ((len(keys) + cols - 1) // cols) * (T + 2)), (20, 24, 34, 255))
    for n, k in enumerate(keys):
        im = Image.open(io.BytesIO(base64.b64decode(S[k].split(",")[1]))).convert("RGBA")
        atlas.alpha_composite(im, ((n % cols) * (T + 2) + 1, (n // cols) * (T + 2) + 1))
    export.up(atlas, 6).save(f"{OUT}/tiles_atlas_6x.png")

    # HTML 에 주입
    js = "const SPRITES = " + json.dumps(S, separators=(",", ":")) + ";"
    with open(HTML, encoding="utf-8") as fh:
        html = fh.read()
    new, n = re.subn(r"/\*SPRITES_START\*/.*?/\*SPRITES_END\*/",
                     lambda m: "/*SPRITES_START*/" + js + "/*SPRITES_END*/", html, flags=re.S)
    if n != 1:
        raise SystemExit("index.html 에 /*SPRITES_START*/ ... /*SPRITES_END*/ 표시가 없어요")
    with open(HTML, "w", encoding="utf-8") as fh:
        fh.write(new)
    print("sprites:", len(S), "→", os.path.normpath(HTML), f"({len(js)//1024} KB)")


if __name__ == "__main__":
    main()
