#!/usr/bin/env python3
"""BuyMemoZ のロゴを1か所から作り直す。

ロゴの形（カート・Z・タイヤ）はこのファイルの定数だけに書いてある。
形や色を変えたいときはここを直して、リポジトリの一番上で

    python3 tools/build_icons.py

を実行すると、次の全部が作り直される。

    icon-180.png      iPhone のホーム画面アイコン（白い地・カートの中はチェック）
    icon-512.png      manifest 用の大きいアイコン
    icon-solo-180.png / icon-solo-512.png   Solo のアイコン（同じ形でブルーグレー）
    favicon.svg       パソコンのブラウザのタブ用（背景なし・カートを枠いっぱいに・チェック）
    favicon-64.png    favicon.svg が使えないブラウザ用
    index.html        最初の画面のロゴ（LOGO_SVG の1行を書き換える）

アイコンはチェック、アプリの中のロゴ（最初の画面）は Z のまま。

必要なもの: pip install cairosvg（無ければ playwright と Chrome で描く）
"""
import math
import re
import sys
from pathlib import Path

try:
    import cairosvg
except (ImportError, OSError):      # cairo の本体が無い Mac など
    cairosvg = None

ROOT = Path(__file__).resolve().parent.parent

# ---- 形と色（ここだけ直せばよい） ---------------------------------------
ORANGE = "#EE6C35"
BG = "#ffffff"          # アイコンの地（.147 から白。前は #171615）
SOLO = "#7f97ad"        # Solo のアイコンのカートの色
# アイコン用のチェック（Z の代わり。かごの中心に置く）
CHECK = "M-19 -7L-6 7L19 -19"
CHECK_W = 9.5
WHITE = "#fff"
# 設計座標：かごの中心が x=0。左右のタイヤは x=±25 で対称。
BASKET = "M-48 -30L48 -30L38 20L-36 20Z"
HANDLE = "M-72 -46L-60 -46L-50 -30"
STROKE = 10
WHEELS = [(-25, 47), (25, 47)]
WHEEL_R = 11
# 白い Z（Inter Display ExtraBold の Z を、かごの中心に合わせて輪郭にしたもの）
Z_PATH = ("M-14.2 14.0L16.0 14.0L16.0 6.4L-3.0 6.4C-1.7 4.9 -0.4 3.4 0.9 1.9L15.8 -16.3L15.8 -23.1"
          "L-13.8 -23.1L-13.8 -15.5L4.9 -15.5C3.5 -14.0 2.2 -12.5 1.0 -11.0L-14.2 7.2Z")
Z_CENTER = (1.0, -4.5)
# Z に重ねる「とがった光」。None なら入れない。(長さの半分, 太さの半分)
GLINT = (17, 2.6)
# アイコン全体での置き方（上下の中心を合わせるための平行移動と拡大率）
SCALE = 1.02
SHIFT_Y = -3.5
# 最初の画面：タイヤを本来の中心からこれだけずらして描き、本来の中心を軸に回す
WHEEL_OFFSET = 1.5
# ホーム画面のアイコンとタブのアイコン（チェック）の形と置き方（.246、DESIGN_NOTES 163章の候補B）。
# 管理画面の「アイコンを試す」（iconsim.html）の数字と同じ意味。最初の画面の Z のロゴはこれを使わない（上の定数のまま）。
#   ホーム画面では、これを HOME_SCALE 倍にして使う。
#   k 全体 / dy・dx 位置（180の中、かごの中心がアイコンの中心からどれだけずれるか）/ w・t かごの横・縦 /
#   ck・ckw・cky チェックの大きさ・太さ・上下 / wr・wg・wy・wx タイヤの大きさ・間・上下・左右 /
#   h・hg・hw 取っ手の長さ・持つ所の長さ・太さ（かごとのつなぎ目は動かない）
#   tl・tr・bl・br かごの上の辺・下の辺を左・右へ伸ばす（180の中、真ん中は動かさない）/ hx・hy 取っ手だけを右・下へ（.248〜）
ICON = dict(k=1, dy=-2.5, dx=0, w=1.08, t=1.16, ck=1, ckw=1.15, cky=0,
            wr=1, wg=0.9, wy=-3.5, wx=0, h=0.85, hg=0.8, hw=1.5)   # .413：取っ手を長く（.401〜.412 は h=0.55, hy=-1.25）
# -------------------------------------------------------------------------
# Android の丸いアイコン（maskable）。形は ICON と同じ（四角と丸で共通）。丸く切られても欠けないよう、真ん中の8割の丸に入る大きさまで縮めるだけ（.413 から 0.75 倍）。
# 大きさと、180 の中の位置の数字を 0.75 倍すると、同じ形のまま小さくなる
def shrink(r):
    """形を変えずに、カート全体を r 倍にする（左右の中心は動かない）。"""
    return dict(ICON, **{k: ICON.get(k, 0) * r for k in ("k", "wr", "dy", "dx", "wy", "wx", "cky", "ckx", "tl", "tr", "bl", "br", "hx", "hy", "c1x", "c1y", "c2x", "c2y")})


# ホーム画面の四角いアイコン（.554 から 0.86 倍。前は ICON そのまま＝1 で、ほかのアプリより大きく、左上の余白が少なかった）。
# favicon とアプリの中のカートは ICON のまま。丸（MASK）は HOME ではなく ICON に掛ける（二重に縮めない）
HOME_SCALE = 0.86
HOME = shrink(HOME_SCALE)
MASK = shrink(0.75)


def glint_points(half_len, half_w):
    ang = math.atan2(12, 21)  # 左上 → 右下
    ux, uy = math.cos(ang), math.sin(ang)
    px, py = -uy, ux
    cx, cy = Z_CENTER
    pts = [(cx - ux * half_len, cy - uy * half_len), (cx + px * half_w, cy + py * half_w),
           (cx + ux * half_len, cy + uy * half_len), (cx - px * half_w, cy - py * half_w)]
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)


def art(wheel_offset=0.0, animated=False, glint=GLINT, mark="z", color=ORANGE):
    """設計座標でのロゴ本体（背景なし）。"""
    p = [
        f'<path d="{BASKET}" fill="{color}" stroke="{color}" stroke-width="{STROKE}" stroke-linejoin="round"/>',
        f'<path d="{HANDLE}" fill="none" stroke="{color}" stroke-width="{STROKE}" stroke-linecap="round" stroke-linejoin="round"/>',
    ]
    if mark == "check":
        p.append(f'<path d="{CHECK}" fill="none" stroke="{WHITE}" stroke-width="{CHECK_W:g}" stroke-linecap="round" stroke-linejoin="round"/>')
    else:
        p.append(f'<path d="{Z_PATH}" fill="{WHITE}"/>')
    if glint and mark != "check":
        p.append(f'<polygon points="{glint_points(*glint)}" fill="{WHITE}"/>')
    for i, (x, y) in enumerate(WHEELS):
        cls = (' class="wh w2"' if i else ' class="wh"') if animated else ""
        cx = x + wheel_offset
        p.append(f'<circle{cls} cx="{cx:g}" cy="{y:g}" r="{WHEEL_R:g}" fill="{color}"/>')
    return "".join(p)


def _f(x):
    return f"{x:.2f}".rstrip("0").rstrip(".")


def _down(d, dy):
    """パスや点の並びの y（2つ目ごとの数）に dy を足す。"""
    n = [0]
    def rep(m):
        n[0] += 1
        v = float(m.group(0))
        return f"{v + dy:.1f}" if n[0] % 2 == 0 else m.group(0)
    return re.sub(r"-?\d+(?:\.\d+)?", rep, d)


# チェックの2本の線を別々に決める数字（iconsim.html と同じ意味）。ICON・MASK に無ければ、この値＝前からのチェック
CHECK_DEF = dict(ckx=0, c1l=1, c1w=1, c1a=0, c1x=0, c1y=0, c1e="maru", c1i="maru", c2l=1, c2w=1, c2a=0, c2x=0, c2y=0, c2e="maru", c2i="maru",
                 c1et=.7, c1eo=0, c1it=.7, c1io=0, c2et=.7, c2eo=0, c2it=.7, c2io=0)


def check_line(cx, cy, dx, dy, w, inn, out, sd, it, io, ot, oo):
    """チェックの線1本。角 (cx,cy) から (dx,dy) の向きへ。端は maru・shikaku・sankaku・taira。三角の頂点は、it・ot＝のび、io・oo＝寄り（＋が下）。"""
    ln = math.hypot(dx, dy); ux, uy, h = dx / ln, dy / ln, w / 2
    at = lambda l, n: (cx + ux * l - uy * n, cy + uy * l + ux * n)
    a, b = (-h if inn == "shikaku" else 0), (ln + h if out == "shikaku" else ln)
    p = [at(a, h)] + ([at(-it * w, io * h * sd)] if inn == "sankaku" else []) + [at(a, -h), at(b, -h)] + ([at(ln + ot * w, oo * h * sd)] if out == "sankaku" else []) + [at(b, h)]
    c = lambda l: '<circle cx="{}" cy="{}" r="{}" fill="{}"/>'.format(_f(at(l, 0)[0]), _f(at(l, 0)[1]), _f(h), WHITE)
    return ('<path d="M' + "L".join(f"{_f(x)} {_f(y)}" for x, y in p) + f'Z" fill="{WHITE}"/>'
            + (c(0) if inn == "maru" else "") + (c(ln) if out == "maru" else ""))


def check_art(p, sc, down):
    """チェック（線2本）。iconsim.html の checkArt と同じ計算。"""
    q = dict(CHECK_DEF, **p); k = q["ck"]
    kx, ky, w = -6 * k + q["ckx"] / sc, -6 + 13 * k + q["cky"] / sc + down, CHECK_W * q["ckw"]
    def rot(x, y, d):
        a = math.radians(d)
        return x * math.cos(a) - y * math.sin(a), x * math.sin(a) + y * math.cos(a)
    a = rot(-13 * k * q["c1l"], -14 * k * q["c1l"], q["c1a"]); b = rot(25 * k * q["c2l"], -26 * k * q["c2l"], -q["c2a"])
    return (check_line(kx + q["c1x"] / sc, ky + q["c1y"] / sc, *a, w * q["c1w"], q["c1i"], q["c1e"], -1, q["c1it"], q["c1io"], q["c1et"], q["c1eo"])
            + check_line(kx + q["c2x"] / sc, ky + q["c2y"] / sc, *b, w * q["c2w"], q["c2i"], q["c2e"], 1, q["c2it"], q["c2io"], q["c2et"], q["c2eo"]))


def icon_parts(color=ORANGE, p=ICON, mark="check", animated=False, wheel_offset=0.0):
    """アイコンの絵。設計座標で、かごの中心が原点。iconsim.html の art() と同じ計算。
    mark="z" はアプリの中のロゴ用（チェックの代わりに白い Z と光。.247 からアプリの中もこの形）。"""
    sc = 1.02 * p["k"]
    w, t = p["w"], p["t"]
    pts = lambda a: "L".join(f"{_f(x)} {_f(y)}" for x, y in a)
    # 台形：上の辺・下の辺を左右それぞれ外へ伸ばす（180の中の量）
    g = lambda k: p.get(k, 0) / sc
    hs, hv = -g("tl") + g("hx"), g("hy")   # 上の辺を左へ伸ばすと取っ手も一緒に。hx・hy は取っ手だけ
    bk = [(-48 * w - g("tl"), -30 * t + 5 * t), (48 * w + g("tr"), -30 * t + 5 * t), (38 * w + g("br"), 20 * t + 5 * t), (-36 * w - g("bl"), 20 * t + 5 * t)]
    ax, ay = -50 * w, -30 * t
    bx, by = ax + (-60 * w - ax) * p["h"], ay + (-46 * t - ay) * p["h"]
    ex = bx - 12 * w * p["h"] * p["hg"]
    hd = [(ex + hs, by + hv + 5 * t), (bx + hs, by + hv + 5 * t), (ax + hs, ay + hv + 5 * t)]
    ckc = -6
    ck = [(x * p["ck"], ckc + (y - ckc) * p["ck"] + p["cky"] / sc + 5 * t) for x, y in [(-19, -7), (-6, 7), (19, -19)]]
    r = WHEEL_R * p["wr"] / p["k"]
    wy = 47 * t + p["wy"] / sc + 5 * t
    wx, wo = 25 * w * p["wg"], p["wx"] / sc
    body = (f'<path d="M{pts(bk)}Z" fill="{color}" stroke="{color}" stroke-width="{STROKE}" stroke-linejoin="round"/>'
            f'<path d="M{pts(hd)}" fill="none" stroke="{color}" stroke-width="{_f(STROKE * p["hw"])}" stroke-linecap="round" stroke-linejoin="round"/>'
            + ((check_art(p, sc, 5 * t) if any(p.get(k, v) != v for k, v in CHECK_DEF.items()) else f'<path d="M{pts(ck)}" fill="none" stroke="{WHITE}" stroke-width="{_f(CHECK_W * p["ckw"])}" stroke-linecap="round" stroke-linejoin="round"/>') if mark == "check"
               # Z は前の形のまま、かごの中心（前は y=-5、今は 0）に合わせて 5 下げる（座標に直接足す。アプリの中で要素を1つずつ取り出すので g で包まない）
               else f'<path d="{_down(Z_PATH, 5)}" fill="{WHITE}"/>' + (f'<polygon points="{_down(glint_points(*GLINT), 5)}" fill="{WHITE}"/>' if GLINT else ''))
            + "".join(f'<circle{(" class=\"wh w2\"" if i else " class=\"wh\"") if animated else ""} cx="{_f(cx + wheel_offset)}" cy="{_f(wy)}" r="{_f(r)}" fill="{color}"/>'
                      for i, cx in enumerate((-wx + wo, wx + wo))))
    # 絵の外側（タブのアイコンを枠いっぱいにするため）
    box = (ex + hs - STROKE * p["hw"] / 2, min(by + hv + 5 * t - STROKE * p["hw"] / 2, -25 * t - 5),
           max(48 * w + g("tr") + STROKE / 2, wx + wo + r), wy + r)
    return body, sc, box


def placed(inner):
    return f'<g transform="translate(90 90) scale({SCALE:g}) translate(0 {SHIFT_Y:g})">{inner}</g>'


def icon_svg(color=ORANGE, p=HOME):
    """ホーム画面用：白い地に置いたアイコン（角丸は iPhone が付ける）。"""
    body, sc, _ = icon_parts(color, p)
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 180 180">'
            f'<rect width="180" height="180" fill="{BG}"/>'
            f'<g transform="translate({_f(90 + p["dx"])} {_f(90 + p["dy"])}) scale({sc:.4f})">{body}</g></svg>')


def favicon_svg(glint=GLINT):
    """タブ用：背景なしで、カートを枠いっぱいに（形はホーム画面のアイコンと同じ）。"""
    body, _, (left, top, right, bottom) = icon_parts()
    side = max(right - left, bottom - top) + 2
    x0 = (left + right) / 2 - side / 2
    y0 = (top + bottom) / 2 - side / 2
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.2f} {y0:.2f} {side:.2f} {side:.2f}">'
            f'{body}</svg>')


def logo_svg():
    """アプリの中のカート（最初の画面・購入ボタン・走るカート・購入の演出）：タイヤが回るインライン SVG。
    形と置き方はホーム画面のアイコン（ICON）と同じ。印は Z。購入の演出で Z がチェックに変わるので、そのチェックを data-ck に入れておく。"""
    body, sc, _ = icon_parts(mark="z", animated=True, wheel_offset=WHEEL_OFFSET)
    p, t = ICON, ICON["t"]
    ck = "L".join(f"{_f(x * p['ck'])} {_f(-6 + (y + 6) * p['ck'] + p['cky'] / sc + 5 * t)}" for x, y in [(-19, -7), (-6, 7), (19, -19)])
    return (f'<svg class="cart" viewBox="0 0 180 180" width="96" height="96" role="img" aria-label="BuyMemoZ" data-ck="M{ck}" data-ckw="{_f(CHECK_W * p["ckw"])}">'
            f'<g transform="translate(90 90) translate({_f(ICON["dx"])} {_f(ICON["dy"])}) scale({sc:.4f})">{body}</g></svg>')


def png(svg, path, size):
    if cairosvg:
        cairosvg.svg2png(bytestring=svg.encode(), write_to=str(path), output_width=size, output_height=size)
        return
    from playwright.sync_api import sync_playwright
    svg = svg.replace("<svg ", f'<svg width="{size}" height="{size}" ', 1)
    with sync_playwright() as pw:
        b = pw.chromium.launch(channel="chrome")
        pg = b.new_page(viewport={"width": size, "height": size})
        pg.set_content(f'<body style="margin:0;background:transparent">{svg}</body>')
        pg.screenshot(path=str(path), omit_background=True)
        b.close()


def main():
    png(icon_svg(), ROOT / "icon-180.png", 180)
    png(icon_svg(), ROOT / "icon-512.png", 512)
    png(icon_svg(SOLO), ROOT / "icon-solo-180.png", 180)
    png(icon_svg(SOLO), ROOT / "icon-solo-512.png", 512)
    # Android 用（maskable）：端末が丸などに切り抜いても絵が欠けないよう、真ん中の8割の丸に収める
    png(icon_svg(p=MASK), ROOT / "icon-mask-512.png", 512)
    png(icon_svg(SOLO, MASK), ROOT / "icon-solo-mask-512.png", 512)
    (ROOT / "favicon.svg").write_text(favicon_svg(), encoding="utf-8")
    png(favicon_svg(), ROOT / "favicon-64.png", 64)

    index = ROOT / "index.html"
    html = index.read_text(encoding="utf-8")
    html, n = re.subn(r"const (LOGO_SVG0?) = '[^\n]*';", lambda m: "const " + m.group(1) + " = '" + logo_svg() + "';", html)
    if n != 1:
        sys.exit("index.html の LOGO_SVG の行が見つかりません（1行だけあるはず）")
    index.write_text(html, encoding="utf-8")
    print("作り直しました: icon-180.png icon-512.png icon-solo-180.png icon-solo-512.png favicon.svg favicon-64.png index.html(LOGO_SVG)")
    print("アイコンを変えたら index.html の ?v= の数字と BUILD を1つ上げること。")


if __name__ == "__main__":
    main()
