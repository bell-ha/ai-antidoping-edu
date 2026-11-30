"""학회 발표 슬라이드를 SVG(1920×1080)로 만든다. 내용은 content.json, 그림 도구는 file/make_svg.py 와 같다.

    python3 file/ppt/make_svg.py     # file/ppt/content.json → file/ppt/slides/*.svg

글자 크기(PowerPoint 13.33인치 슬라이드 기준, 1px = 0.5pt)는 세 가지만: 제목 28pt, 본문 22pt, 출처·참고문헌 16pt.
제목은 짧은 주제어, 본문은 실제 화면과 실제 수치·사례. 같은 틀을 모든 장에 반복하지 않는다.
"""

import json
import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parent))
from make_svg import ACCENT, BODY, INK, RULE, M, W, H, Page, rule, width, wrap  # noqa: E402

T, B, S = 56, 44, 32  # 글자 크기는 세 가지만: 제목 28pt · 본문 22pt · 출처·참고문헌 16pt (px)
CW = W - 2 * M
BOT = H - 112
WARN: list[str] = []


def one_line(name, s, size, w):
    if len(wrap(s, size, w)) > 1:
        WARN.append(f"{name}: '{s}' 가 {size}px·{w:.0f}px 폭에서 두 줄")


def title_bar(p: Page, no: str, title: str) -> float:
    x = M
    if no:
        p.text(x, 64, no, T, 700, ACCENT)
        x += width(no, T) + 36
    h = p.text(x, 64, title, T, 700, INK, W - M - x, lh=1.25)
    y = 64 + h + 20
    rule(p, M, y, W - M, INK, 2)
    return y + 56


def arrow_r(p: Page, x, y, w=48):
    p.parts.append(f'<line x1="{x}" y1="{y}" x2="{x + w - 14}" y2="{y}" stroke="{INK}" stroke-width="3"/>'
                   f'<polygon points="{x + w},{y} {x + w - 16},{y - 9} {x + w - 16},{y + 9}" fill="{INK}"/>')


def arrow_d(p: Page, x, y, h=36):
    p.parts.append(f'<line x1="{x}" y1="{y}" x2="{x}" y2="{y + h - 14}" stroke="{INK}" stroke-width="3"/>'
                   f'<polygon points="{x},{y + h} {x - 9},{y + h - 16} {x + 9},{y + h - 16}" fill="{INK}"/>')


def table(p: Page, name, x, y, cols, header, rows, y1, size=B):
    """가는 선 표. 행 높이는 y1까지 고르게."""
    n = len(rows) + 1
    rh = min((y1 - y) / n, 120)
    rule(p, x, y, x + sum(cols), INK, 2)
    for r, row in enumerate([header] + rows):
        cx = x
        for c, cell in enumerate(row):
            one_line(name, cell, size, cols[c] - 24)
            bold = r == 0 or c == 0
            p.text(cx + 12, y + (rh - size) / 2 - 6, cell, size, 700 if bold else 400, INK if bold else BODY, cols[c] - 24)
            cx += cols[c]
        y += rh
        last = r == n - 1
        rule(p, x, y, x + sum(cols), INK if last or r == 0 else RULE, 2 if last or r == 0 else 1.5)
    return y


def build(sl: dict) -> Page:
    p = Page()
    t, name = sl["type"], sl["name"]
    if t == "cover":
        h = p.text(M, 340, sl["title"], 76, 700, INK, CW, lh=1.25)
        y = 330 + h + 30
        p.text(M, y, sl["subtitle"], B, 400, BODY, CW)
        rule(p, M, y + 110, W - M, INK, 2)
        return p
    y0 = title_bar(p, sl.get("no", ""), sl["title"])

    if t == "toc":  # 번호 + 장 이름(+ 짧은 설명), 가는 선
        its = sl["items"]
        rh = (BOT - y0) / len(its)
        rule(p, M, y0, M + 1100, INK, 2)
        for k, it in enumerate(its):
            y = y0 + k * rh
            p.text(M + 8, y + (rh - B) / 2 - 6, it[0], B, 700, ACCENT)
            p.text(M + 90, y + (rh - B) / 2 - 6, it[1], B, 700, INK)
            if len(it) > 2:
                p.text(M + 520, y + (rh - B) / 2 - 6, it[2], B, 400, BODY)
            rule(p, M, y + rh, M + 1100)

    elif t == "summary":
        rows = sl["rows"]
        rh = (BOT - y0) / len(rows)
        rule(p, M, y0, W - M, INK, 2)
        for k, (a, b) in enumerate(rows):
            y = y0 + k * rh
            one_line(name, b, B, CW - 330)
            p.text(M + 8, y + (rh - B) / 2 - 6, a, B, 700, INK)
            p.text(M + 330, y + (rh - B) / 2 - 6, b, B, 400, INK, CW - 330)
            last = k == len(rows) - 1
            rule(p, M, y + rh, W - M, INK if last else RULE, 2 if last else 1.5)

    elif t == "grid":  # 2×2 묶음: 소제목 + 한 줄 + 출처
        gs = sl["groups"]
        g = 96
        cw = (CW - g) / 2
        rh = (BOT - y0) / 2
        for k, gr in enumerate(gs):
            x = M + (k % 2) * (cw + g)
            y = y0 + (k // 2) * rh
            one_line(name, gr["head"], B, cw)
            p.text(x, y, gr["head"], B, 700, INK, cw)
            rule(p, x, y + 80, x + cw, INK, 2)
            yy = y + 112
            for it in gr["items"]:
                yy += p.text(x, yy, it, B, 400, INK, cw, lh=1.45) + 14
            if gr.get("cite"):
                p.text(x, yy + 4, gr["cite"], S, 400, BODY, cw)

    elif t == "two":  # 두 열 목록(결론 등)
        gs = sl["groups"]
        g = 96
        cw = (CW - g) / 2
        for k, gr in enumerate(gs):
            x = M + k * (cw + g)
            p.text(x, y0, gr["head"], B, 700, INK, cw)
            rule(p, x, y0 + 80, x + cw, INK, 2)
            rh = (BOT - y0 - 80) / len(gr["items"])
            for j, it in enumerate(gr["items"]):
                one_line(name, it, B, cw)
                y = y0 + 80 + j * rh
                p.text(x, y + (rh - B) / 2 - 6, it, B, 400, INK, cw)
                rule(p, x, y + rh, x + cw)

    elif t == "table":
        cols = sl.get("cols") or [CW / len(sl["header"])] * len(sl["header"])
        table(p, name, M, y0, cols, sl["header"], sl["rows"], BOT)

    elif t == "arch":  # 화면 | 서버 처리 | 모델과 자료
        cols = [M, M + 470, M + 1140]
        ws = [400, 600, W - M - cols[2]]
        for k, h in enumerate(sl["header"]):
            p.text(cols[k], y0 - 8, h, B, 700, ACCENT)
        y = y0 + 72
        rule(p, M, y, W - M, INK, 2)
        rh = (BOT - y) / len(sl["rows"])
        for r, (a, b, c) in enumerate(sl["rows"]):
            yy = y + r * rh
            for k, cell in enumerate((a, b, c)):
                one_line(name, cell, B, ws[k])
                p.text(cols[k], yy + (rh - B) / 2 - 6, cell, B, 700 if k == 0 else 400, INK, ws[k])
            arrow_r(p, cols[1] - 70, yy + rh / 2)
            arrow_r(p, cols[2] - 70, yy + rh / 2)
            last = r == len(sl["rows"]) - 1
            rule(p, M, yy + rh, W - M, INK if last else RULE, 2 if last else 1.5)

    elif t == "flowv":  # 왼쪽 세로 흐름, 오른쪽 표
        steps = sl["steps"]
        lw = 640
        sh = (BOT - y0) / len(steps)
        for k, s_ in enumerate(steps):
            y = y0 + k * sh
            one_line(name, s_, B, lw)
            p.text(M, y + 4, s_, B, 700 if k in sl.get("bold", []) else 400, INK, lw)
            if k < len(steps) - 1:
                arrow_d(p, M + 24, y + B + 30, sh - B - 40)
        x = M + lw + 96
        tw = W - M - x
        cols = [tw * 0.36, tw * 0.32, tw * 0.32]
        table(p, name, x, y0, cols, sl["header"], sl["rows"], BOT)

    elif t == "shot":  # 왼쪽 요점(한 줄씩), 오른쪽 큰 화면
        lw = sl.get("lw", 640)
        y = y0
        for s_ in sl["points"]:
            one_line(name, s_, B, lw - 40)
            p.text(M, y, "•", B, 400, INK)
            y += p.text(M + 40, y, s_, B, 400, INK, lw - 40, lh=1.45) + 30
        if sl.get("example"):
            y += 20
            rule(p, M, y, M + lw, RULE)
            p.text(M, y + 28, sl["example"], B, 700, INK, lw, lh=1.45)
        im, cr = sl["image"][0], sl["image"][1] if len(sl["image"]) > 1 else None
        rx = M + lw + 72
        p.image(im, rx, y0, W - M - rx, BOT - y0, tuple(cr) if cr else None, valign="top")
    elif t == "full":  # 설명 한 문장 + 큰 화면
        h = p.text(M, y0 - 8, sl["caption"], B, 400, INK, CW, lh=1.45)
        y = y0 - 8 + h + 28
        im, cr = sl["image"][0], sl["image"][1] if len(sl["image"]) > 1 else None
        p.image(im, M, y, CW, BOT - y, tuple(cr) if cr else None, valign="top")
    elif t == "pair":  # 화면 두 개를 나란히, 위에 이름
        if sl.get("caption"):
            y0 = y0 - 8 + p.text(M, y0 - 8, sl["caption"], B, 400, INK, CW, lh=1.45) + 28
        g = 64
        iw = (CW - g) / 2
        for k, (lab, im, cr) in enumerate(sl["images"]):
            x = M + k * (iw + g)
            p.text(x, y0 - 8, lab, B, 700, INK, iw)
            p.image(im, x, y0 + 64, iw, BOT - y0 - 64, tuple(cr) if cr else None, valign="top")

    elif t == "video":
        vw = CW - 560
        vh = min(BOT - y0, vw * 9 / 16)
        vw = vh * 16 / 9
        p.image(sl["poster"], M, y0, vw, vh, valign="top")
        cx = M + vw + 64
        cw = W - M - cx
        ch = sl["chapters"]
        rh = vh / len(ch)
        rule(p, cx, y0, cx + cw, INK, 2)
        for k, (tm, lb) in enumerate(ch):
            y = y0 + k * rh
            one_line(name, lb, B, cw - 130)
            p.text(cx, y + (rh - B) / 2 - 6, tm, B, 400, BODY)
            p.text(cx + 130, y + (rh - B) / 2 - 6, lb, B, 400, INK, cw - 130)
            rule(p, cx, y + rh, cx + cw)

    elif t == "refs":  # 참고문헌만 20pt
        y = y0 - 16
        for s_ in sl["items"]:
            lines = []
            for ln in wrap(s_, S, CW - 60):  # 띄어쓰기 없는 긴 주소는 글자 단위로 자름
                while width(ln, S) > CW - 60:
                    k = len(ln)
                    while width(ln[:k], S) > CW - 60:
                        k -= 1
                    lines.append(ln[:k])
                    ln = ln[k:]
                lines.append(ln)
            p.text(M, y, lines[0], S, 400, INK, CW)
            for k, ln in enumerate(lines[1:], 1):
                p.text(M + 60, y + k * 46, ln, S, 400, INK, CW - 60)
            y += len(lines) * 46 + 24
    return p


if __name__ == "__main__":
    data = json.loads((HERE / "content.json").read_text(encoding="utf-8"))
    out = HERE / "slides"
    out.mkdir(exist_ok=True)
    for old in out.glob("*.svg"):
        old.unlink()
    for n, sl in enumerate(data["slides"], 1):
        p = build(sl)
        if n > 1:
            p.text(W - M, H - 70, str(n), S, 400, BODY, anchor="end")
        (out / f"{sl['name']}.svg").write_text(p.svg(sl["name"]), encoding="utf-8")
    print("slides", len(data["slides"]))
    for w in WARN:
        print("경고:", w)
