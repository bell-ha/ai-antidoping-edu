"""사용 설명서(발표 겸용)를 SVG(1920×1080)로 만든다. HTML(foreignObject) 없이 글자·도형·그림만 써서
PowerPoint·Keynote·Figma에 넣어도 깨지지 않게. 화면 캡처는 SVG 안에 넣는다(파일 하나만 옮겨도 보이게).

    python3 file/make_svg.py     # file/manual 을 다시 만든다(화면 캡처는 file/img, 더미 데이터)
"""

import base64
import struct
import sys
from pathlib import Path

IMG = Path(__file__).parent / "img"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else Path(__file__).parent
W, H, M = 1920, 1080, 128
TOP, BOT = 252, 968  # 본문 영역(제목줄 아래 ~ 쪽 번호 위)
FONT = "'Noto Sans KR','Pretendard','Apple SD Gothic Neo','Malgun Gothic',sans-serif"
# 흰 바탕에 검정·회색만 쓰고, 강조색(남색)은 장 번호에만 쓴다. 상자·그림자·색 띠는 쓰지 않는다.
BG, INK, BODY, MUTED, ACCENT, RULE, FRAME = "#FFFFFF", "#111111", "#333333", "#6B6B6B", "#1F3A68", "#CFCFCF", "#BDBDBD"


def esc(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def char_w(c: str, size: float) -> float:
    if "가" <= c <= "힣" or "ㄱ" <= c <= "ㆎ":
        return size * 0.98
    if c == " ":
        return size * 0.3
    if c.isdigit():
        return size * 0.6
    if c.isascii() and c.isalpha():
        return size * 0.58 if c.islower() else size * 0.68
    return size * 0.45


def width(s: str, size: float) -> float:
    return sum(char_w(c, size) for c in s)


def wrap(text: str, size: float, maxw: float) -> list[str]:
    lines = []
    for para in text.split("\n"):
        cur = ""
        for word in para.split(" "):
            trial = f"{cur} {word}".strip()
            if width(trial, size) <= maxw or not cur:
                cur = trial
            else:
                lines.append(cur)
                cur = word
        lines.append(cur)
    return lines


class Page:
    def __init__(self):
        self.parts: list[str] = []
        self.defs: list[str] = []
        self.n = 0

    def text(self, x, y, s, size=30, weight=400, color=BODY, maxw=1664, lh=1.5, anchor="start") -> float:
        """y는 글줄 위쪽. 반환: 차지한 높이."""
        lines = wrap(s, size, maxw)
        for i, ln in enumerate(lines):
            by = y + size * 0.88 + i * size * lh
            self.parts.append(f'<text x="{x}" y="{by:.1f}" font-size="{size}" font-weight="{weight}" fill="{color}" '
                              f'text-anchor="{anchor}">{esc(ln)}</text>')
        return len(lines) * size * lh

    def rect(self, x, y, w, h, fill=BG, stroke=None, r=0, sw=2):
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        self.parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}"{st}/>')

    def image(self, name, x, y, w, h, crop=None, r=0, valign="middle"):
        """(x,y,w,h) 칸 안에 비율을 지켜 가운데 놓는다. crop=(sx,sy,sw,sh)는 원본 픽셀 기준 잘라 쓰기."""
        data = (IMG / name).read_bytes()
        iw, ih = struct.unpack(">II", data[16:24])
        sx, sy, sw, sh = crop or (0, 0, iw, ih)
        scale = min(w / sw, h / sh)
        dw, dh = sw * scale, sh * scale
        dx, dy = x + (w - dw) / 2, (y if valign == "top" else y + (h - dh) / 2)
        self.n += 1
        cid = f"c{self.n}"
        self.defs.append(f'<clipPath id="{cid}"><rect x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" rx="{r}"/></clipPath>')
        b64 = base64.b64encode(data).decode()
        self.parts.append(f'<g clip-path="url(#{cid})"><rect x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" fill="#FFFFFF"/>'
                          f'<svg x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" viewBox="{sx} {sy} {sw} {sh}">'
                          f'<image width="{iw}" height="{ih}" href="data:image/png;base64,{b64}"/></svg></g>')
        self.parts.append(f'<rect x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" rx="{r}" fill="none" stroke="{FRAME}" stroke-width="1.5"/>')
        return dx, dy, dw, dh

    def svg(self, label: str) -> str:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(label)}">'
                f'<defs>{"".join(self.defs)}</defs><rect width="{W}" height="{H}" fill="{BG}"/>'
                f'<g font-family="{FONT}">{"".join(self.parts)}</g></svg>')


def rule(p: Page, x1, y, x2, color=RULE, w=1.5):
    p.parts.append(f'<line x1="{x1}" y1="{y:.1f}" x2="{x2}" y2="{y:.1f}" stroke="{color}" stroke-width="{w}"/>')


def title_bar(p: Page, no: str, title: str):
    if no:
        p.text(M, 92, no, 40, 700, ACCENT)
    p.text(M + (width(no, 40) + 24 if no else 0), 92, title, 40, 700, INK)
    rule(p, M, 168, W - M, INK, 2)


def page_no(p: Page, n: int):
    p.text(W - M, H - 66, str(n), 20, 400, MUTED, anchor="end")


def note(p: Page, x, w, s, bottom) -> float:
    """아래 끝을 bottom에 맞춘 ※ 참고 문구. 반환: 문구 위쪽 y."""
    h = len(wrap(s, 24, w)) * 36
    p.text(x, bottom - h, s, 24, 400, MUTED, w)
    return bottom - h


def steps(p: Page, x, y0, y1, w, items, size=28):
    """번호 붙은 단계를 y0~y1에 같은 높이의 행으로 나누고 행 사이에 가는 선을 긋는다."""
    rh = (y1 - y0) / len(items)
    for i, s in enumerate(items):
        y = y0 + i * rh
        p.text(x, y + 26, str(i + 1), size, 700, INK)
        p.text(x + 52, y + 26, s, size, 400, BODY, w - 52)
        rule(p, x, y + rh, x + w)
    rule(p, x, y0, x + w, INK, 2)


# ---------------- 사용 설명서 ----------------
VIDEOS = [  # (제목, 파일, 길이, 순서, 미리보기 그림)
    ("관리자 사용 영상", "file/video/관리자_사용영상.mp4", "56초",
     "로그인, 선수 관리, 선수 등록, 경기 기록 입력, 단계 설정, 자료 내려받기 순서로 시연", "video-admin.png"),
    ("선수 사용 영상", "file/video/선수_사용영상.mp4", "1분 9초",
     "로그인, 주간 교육 수강과 퀴즈, 금지약물 질의, 학습 기록 확인 순서로 시연", "video-athlete.png"),
]

TOC_L = [("1", "접속 방법", 3, []),
         ("2", "관리자 기능", None, [("2.1", "선수 등록", 4), ("2.2", "경기 기록 입력", 5),
                                   ("2.3", "진행 현황 확인 및 자료 내려받기", 6), ("2.4", "단계 설정", 7)])]
TOC_R = [("3", "선수 기능", None, [("3.1", "주간 교육 수강", 8), ("3.2", "금지약물 질의", 9), ("3.3", "학습 기록 확인", 10)]),
         ("4", "유의 사항", 11, []),
         ("5", "사용 영상", 12, [])]


COVER = ("도핑 예방 교육 플랫폼", "사용 설명서", "관리자 및 선수 화면 사용 방법")

# (번호, 제목, 단계, 화면[(그림, crop|None)], 파일 이름, ※ 참고|None)
TASKS = [
    ("1", "접속 방법",
         ["웹 브라우저에서 [데모 주소]로 접속",
          "로그인 화면 오른쪽 [데모 코드] 목록에서 관리자 또는 선수를 선택",
          "운영 시에는 관리자가 발급한 로그인 코드를 입력하여 로그인",
          "PC와 휴대폰 모두 같은 주소로 접속하며, 별도 앱 설치는 필요 없음",
          "첫 접속 시 사용 안내가 표시되며, [건너뛰기]로 넘어갈 수 있음"],
         [("login.png", (150, 110, 2580, 1560))], "03-접속-방법",
         "※ 로그인 코드는 대소문자를 구분하지 않으며, 받은 안내문을 통째로 붙여 넣어도 인식됨"),
    ("2.1", "선수 등록",
         ["[선수 관리] 화면에서 [선수 등록] 클릭",
          "이름과 출생연도를 입력하고 [등록하고 코드 받기] 클릭",
          "발급된 로그인 코드나 안내문을 복사하여 선수에게 전달(카카오톡, 문자 공유 가능)",
          "전달 후 [닫기] 클릭"],
         [("admin-register.png", None)], "04-선수-등록",
         "※ 로그인 코드는 등록 직후에만 볼 수 있음. 분실 시 선수 상세 화면에서 새로 발급"),
    ("2.2", "경기 기록 입력",
         ["[선수 관리] 표에서 선수 이름 클릭",
          "[경기 기록]에 대회 연월, 대회 구분, 계체, 인상, 용상을 입력",
          "[추가]를 누르면 경기력 예측과 전체 선수의 단계가 다시 계산됨",
          "잘못 입력한 기록은 해당 행의 삭제 버튼으로 삭제"],
         [("admin-records.png", None)], "05-경기-기록-입력",
         "※ 예측에는 대회 기록이 3건 이상 필요함. 기록이 부족한 선수는 가장 낮은 단계에 배정됨"),
    ("2.3", "진행 현황 확인 및 자료 내려받기",
         ["[선수 관리] 표에서 선수별 단계, 실제−예측 차이, 이번 주 진행 상황, 이수 및 퀴즈 현황 확인",
          "선수 이름을 누르면 경기 기록, 예측 결과, 퀴즈와 질의 내역을 볼 수 있음",
          "[엑셀(CSV)로 받기]에서 선수별 요약, 퀴즈 풀이, 교육 이수, 질문과 답, 경기 기록 중 필요한 자료를 내려받기"],
         [("admin-table.png", (150, 110, 2580, 1690))], "06-진행-현황",
         "※ 교육 이수와 퀴즈 기록에는 당시 단계가 함께 저장되어 단계별 비교가 가능함"),
    ("2.4", "단계 설정",
         ["상단 메뉴에서 [단계 설정] 클릭",
          "단계별로 주당 교육 수, 깜짝 퀴즈 확률, 회당 문항 수를 입력",
          "필요하면 [단계 추가] 또는 [가장 높은 단계 빼기]로 단계 수를 조정",
          "[저장하고 단계 다시 나누기] 클릭"],
         [("admin-settings.png", (150, 110, 2580, 1690))], "07-단계-설정",
         "※ 바뀐 교육 수는 다음 주 월요일부터 적용됨"),
    ("3.1", "주간 교육 수강",
         ["선수 코드로 로그인한 뒤 [첫 교육 듣기] 또는 [다음 교육 듣기] 클릭",
          "교육 내용 확인(밑줄 친 용어를 누르면 풀이 표시)",
          "아래 객관식 퀴즈 1문항을 풀면 해당 교육이 완료됨",
          "[다음 교육]을 눌러 이번 주 교육을 이어서 수강"],
         [("pc-lesson.png", (560, 170, 1760, 1940))], "08-주간-교육-수강",
         "※ 하루 첫 접속 시, 이미 들은 교육에서 깜짝 퀴즈가 나올 수 있음"),
    ("3.2", "금지약물 질의",
         ["상단 메뉴에서 [질문하기] 클릭",
          "약 이름(제품명 또는 성분명)이나 규정에 관한 질문을 입력",
          "답변 아래 [2026 금지목록 판정]에서 제품별, 성분별 금지 여부 확인",
          "답변에 사용된 교육과 출처 확인"],
         [("pc-ask.png", (1040, 128, 1480, 1672)), ("pc-ask-card.png", (1040, 128, 1480, 1672))], "09-금지약물-질의",
         "※ 금지 여부는 판정 카드를 기준으로 함. 답변 문장과 다르면 판정 카드를 따름"),
    ("3.3", "학습 기록 확인",
         ["상단 메뉴에서 [내 학습 기록] 클릭",
          "완료한 교육 수와 첫 시도 정답률 확인",
          "[오답 다시 풀기]에서 틀린 문제를 다시 풀이",
          "[지난 질문]에서 이전 질문과 답변 확인"],
         [("history.png", (180, 0, 1240, 810))], "10-학습-기록-확인", None),
]

NOTES = [("데모 환경", "매일 초기화되며, 가상 선수 100명의 경기 기록이 들어 있음"),
         ("AI 답변", "생성형 AI가 교육 자료를 근거로 작성함. 금지 여부는 금지목록 규칙에 따른 판정 카드를 따름"),
         ("선수 화면", "단계와 순위는 보이지 않고, 주간 교육 개수만 표시됨"),
         ("단계", "교육량을 정하는 기준이며, 도핑 여부와는 관계없음"),
         ("로그인 코드", "분실 시 관리자가 선수 상세 화면에서 다시 발급"),
         ("권장 환경", "최신 Chrome, Safari, Edge 브라우저(PC, 휴대폰)")]


def manual() -> list[tuple[str, Page]]:
    out: list[tuple[str, Page]] = []

    def add(name, p):
        if out:
            page_no(p, len(out) + 1)
        out.append((name, p))

    # 표지
    p = Page()
    p.text(M, 380, COVER[0], 76, 700, INK)
    p.text(M, 492, COVER[1], 44, 400, BODY)
    rule(p, M, 600, W - M, INK, 2)
    p.text(M, 632, COVER[2], 28, 400, MUTED)
    add("01-표지", p)

    # 목차: 두 단
    p = Page()
    title_bar(p, "", "목차")
    cw = (W - 2 * M - 160) / 2

    def toc_col(x, groups):
        y = TOP + 8
        for no, t, pg, subs in groups:
            p.text(x, y, no, 32, 700, ACCENT)
            p.text(x + 56, y, t, 32, 700, INK)
            if pg:
                p.text(x + cw, y + 4, str(pg), 28, 400, MUTED, anchor="end")
            y += 76
            for sn, st, spg in subs:
                p.text(x + 56, y, sn, 28, 400, MUTED)
                p.text(x + 130, y, st, 28, 400, BODY)
                p.text(x + cw, y, str(spg), 28, 400, MUTED, anchor="end")
                y += 64
            rule(p, x, y + 8, x + cw)
            y += 52

    toc_col(M, TOC_L)
    toc_col(M + cw + 160, TOC_R)
    add("02-목차", p)

    def task(no, title, items, imgs, name, nt=None):
        """왼쪽: 단계(아래 ※ 참고), 오른쪽: 화면. imgs = [(그림, crop|None), ...]"""
        p = Page()
        title_bar(p, no, title)
        lw = 680
        y1 = note(p, M, lw, nt, BOT) - 28 if nt else BOT
        steps(p, M, TOP, y1, lw, items)
        rx = M + lw + 80
        rw = W - M - rx
        if len(imgs) == 1:
            p.image(imgs[0][0], rx, TOP, rw, BOT - TOP, imgs[0][1], valign="top")
        else:
            iw = (rw - 40) / 2
            for i, (im, cr) in enumerate(imgs):
                p.image(im, rx + i * (iw + 40), TOP, iw, BOT - TOP, cr, valign="top")
        add(name, p)

    for no, title, items, imgs, name, nt in TASKS:
        task(no, title, items, imgs, name, nt)

    # 유의 사항: 표
    p = Page()
    title_bar(p, "4", "유의 사항")
    rows = NOTES
    rh = (BOT - TOP) / len(rows)
    rule(p, M, TOP, W - M, INK, 2)
    for i, (k, v) in enumerate(rows):
        y = TOP + i * rh
        p.text(M + 8, y + (rh - 30) / 2 - 4, k, 30, 700, INK)
        p.text(M + 360, y + (rh - 30) / 2 - 4, v, 30, 400, BODY, W - 2 * M - 360)
        rule(p, M, y + rh, W - M, INK if i == len(rows) - 1 else RULE, 2 if i == len(rows) - 1 else 1.5)
    add("11-유의-사항", p)

    # 사용 영상
    p = Page()
    title_bar(p, "5", "사용 영상")
    g = 80
    vw = (W - 2 * M - g) / 2
    vh = vw * 810 / 1600
    for i, (t, f, d, flow, thumb) in enumerate(VIDEOS):
        x = M + i * (vw + g)
        p.image(thumb, x, TOP, vw, vh, valign="top")
        y = TOP + vh + 48
        p.text(x, y, t, 32, 700, INK)
        p.text(x + width(t, 32) + 24, y + 4, d, 28, 400, MUTED)
        rule(p, x, y + 68, x + vw)
        p.text(x, y + 96, flow, 26, 400, BODY, vw, lh=1.6)
        p.text(x, y + 200, f, 22, 400, MUTED)
    add("12-사용-영상", p)
    return out


if __name__ == "__main__":
    if "--json" in sys.argv:  # make_pptx.mjs 가 같은 내용을 쓰도록
        import json
        print(json.dumps({"cover": COVER, "toc": [TOC_L, TOC_R], "tasks": TASKS, "notes": NOTES, "videos": VIDEOS}, ensure_ascii=False))
        sys.exit()
    d = OUT / "manual"
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob("*.svg"):
        old.unlink()
    pages = manual()
    for name, page in pages:
        (d / f"{name}.svg").write_text(page.svg(name), encoding="utf-8")
    print("manual", len(pages))
