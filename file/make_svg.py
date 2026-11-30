"""사용 설명(발표 겸용) 슬라이드를 SVG(1920×1080)로 만든다. HTML(foreignObject) 없이 글자·도형·그림만 써서
PowerPoint·Keynote·Figma에 넣어도 깨지지 않게. 화면 캡처는 SVG 안에 넣는다(파일 하나만 옮겨도 보이게).

    python3 file/make_svg.py     # file/manual 을 다시 만든다(화면 캡처는 file/img, 더미 데이터)
"""

import base64
import struct
import sys
from pathlib import Path

IMG = Path(__file__).parent / "img"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
W, H, M = 1920, 1080, 128
TOP, BOT = 252, 968  # 본문 영역(제목줄 아래 ~ 쪽 번호 위)
FONT = "'Noto Sans KR','Pretendard','Apple SD Gothic Neo','Malgun Gothic',sans-serif"
BG, INK, BODY, MUTED, ACCENT, LINE, CARD = "#F7F7F5", "#1B1E23", "#4A5059", "#737983", "#2F5BB7", "#E3E5E8", "#FFFFFF"
NOTE_BG, NOTE_INK = "#EEF3FC", "#2A3F6B"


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

    def rect(self, x, y, w, h, fill=CARD, stroke=None, r=16, sw=2):
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        self.parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" rx="{r}" fill="{fill}"{st}/>')

    def image(self, name, x, y, w, h, crop=None, r=18):
        """(x,y,w,h) 칸 안에 비율을 지켜 가운데 놓는다. crop=(sx,sy,sw,sh)는 원본 픽셀 기준 잘라 쓰기."""
        data = (IMG / name).read_bytes()
        iw, ih = struct.unpack(">II", data[16:24])
        sx, sy, sw, sh = crop or (0, 0, iw, ih)
        scale = min(w / sw, h / sh)
        dw, dh = sw * scale, sh * scale
        dx, dy = x + (w - dw) / 2, y + (h - dh) / 2
        self.n += 1
        cid = f"c{self.n}"
        self.defs.append(f'<clipPath id="{cid}"><rect x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" rx="{r}"/></clipPath>')
        self.parts.append(f'<rect x="{dx + 4:.1f}" y="{dy + 12:.1f}" width="{dw:.1f}" height="{dh:.1f}" rx="{r}" fill="#16191E" opacity="0.07"/>')
        b64 = base64.b64encode(data).decode()
        self.parts.append(f'<g clip-path="url(#{cid})"><rect x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" fill="#FFFFFF"/>'
                          f'<svg x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" viewBox="{sx} {sy} {sw} {sh}">'
                          f'<image width="{iw}" height="{ih}" href="data:image/png;base64,{b64}"/></svg></g>')
        self.parts.append(f'<rect x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" rx="{r}" fill="none" stroke="{LINE}" stroke-width="2"/>')
        return dx, dy, dw, dh

    def svg(self, label: str) -> str:
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(label)}">'
                f'<defs>{"".join(self.defs)}</defs><rect width="{W}" height="{H}" fill="{BG}"/>'
                f'<g font-family="{FONT}">{"".join(self.parts)}</g></svg>')


def title_bar(p: Page, no: str, title: str):
    p.text(M, 96, no, 28, 700, ACCENT)
    p.text(M + (64 if no else 0), 92, title, 44, 700, INK)
    p.parts.append(f'<line x1="{M}" y1="172" x2="{W - M}" y2="172" stroke="{INK}" stroke-width="3"/>')


def page_no(p: Page, n: int):
    p.text(W - M, H - 66, str(n), 22, 500, MUTED, anchor="end")


def note_box(p: Page, x, w, s, bottom) -> float:
    """아래 끝을 bottom에 맞춘 참고 상자. 반환: 상자 위쪽 y."""
    lines = wrap(s, 24, w - 56)
    h = len(lines) * 36 + 40
    p.rect(x, bottom - h, w, h, fill=NOTE_BG, r=12)
    p.text(x + 28, bottom - h + 22, s, 24, 400, NOTE_INK, w - 56)
    return bottom - h


def steps(p: Page, x, y0, y1, w, items, size=28):
    """번호 붙은 단계 카드를 y0~y1 높이에 고르게 채운다."""
    tw = w - 112
    ths = [len(wrap(s, size, tw)) * size * 1.5 for s in items]
    n, gap = len(items), 18
    pad = (y1 - y0 - gap * (n - 1) - sum(ths)) / n
    pad = max(36, min(pad, 120))
    gap = (y1 - y0 - sum(ths) - pad * n) / max(n - 1, 1) if n > 1 else 0
    y = y0
    for i, (s, th) in enumerate(zip(items, ths), 1):
        h = th + pad
        p.rect(x, y, w, h, fill=CARD, stroke=LINE, r=14)
        cy = y + h / 2
        p.parts.append(f'<circle cx="{x + 50}" cy="{cy:.1f}" r="24" fill="{ACCENT}"/>')
        p.text(x + 50, cy - 24 * 0.56, str(i), 24, 700, "#FFFFFF", anchor="middle")
        p.text(x + 92, y + (h - (th - size * 0.5)) / 2 - size * 0.12, s, size, 400, INK, tw)
        y += h + gap


# ---------------- 사용 설명 ----------------
VIDEOS = [  # (제목, 파일, 길이, 흐름, 미리보기 그림)
    ("관리자 사용 영상", "file/video/관리자_사용영상.mp4", "0분 56초",
     "로그인 → 선수 관리 → 선수 등록 → 경기 기록 입력 → 단계 설정 → 자료 내려받기", "video-admin.png"),
    ("선수 사용 영상", "file/video/선수_사용영상.mp4", "1분 09초",
     "로그인 → 주간 교육 수강·퀴즈 → 금지약물 질의(판정 카드·출처) → 학습 기록", "video-athlete.png"),
]

TOC = [
    ("1", "접속 방법", "데모 주소 접속 및 로그인", []),
    ("2", "관리자 기능", "", [("2.1", "선수 등록", "이름·출생연도 입력, 로그인 코드 발급"),
                            ("2.2", "경기 기록 입력", "대회 기록 입력, 예측 및 단계 자동 재산정"),
                            ("2.3", "진행 현황 확인 및 자료 내려받기", "선수별 이수·퀴즈·질의 현황, 엑셀(CSV)"),
                            ("2.4", "단계 설정", "단계별 주당 교육 수, 깜짝 퀴즈 확률")]),
    ("3", "선수 기능", "", [("3.1", "주간 교육 수강", "교육 설명문 확인 및 퀴즈 풀이"),
                          ("3.2", "금지약물 질의", "약 이름 질의, 금지목록 판정 카드"),
                          ("3.3", "학습 기록 확인", "정답률, 오답 다시 풀기, 지난 질문")]),
    ("4", "유의 사항", "데모 환경, AI 답변, 권장 환경", []),
    ("5", "사용 영상", "관리자·선수 사용 영상 2편", []),
]


def manual() -> list[tuple[str, Page]]:
    out: list[tuple[str, Page]] = []

    def add(name, p):
        if out:
            page_no(p, len(out) + 1)
        out.append((name, p))

    # 표지
    p = Page()
    p.rect(0, 0, 24, H, fill=ACCENT, r=0)
    p.text(M, 372, "사용 설명서", 30, 700, ACCENT)
    p.text(M, 432, "도핑 예방 교육 플랫폼", 80, 700, INK)
    p.text(M, 560, "관리자 및 선수용 화면 사용 방법", 34, 400, "#3A3F47")
    p.image("pc-home.png", 1000, 200, W - M - 1000, 680, (180, 0, 2520, 1800))
    add("01-표지", p)

    # 목차: 세 칸(1·4·5 | 2 | 3)
    p = Page()
    title_bar(p, "", "목차")
    cw, g = (W - 2 * M - 2 * 40) / 3, 40
    xs = [M + i * (cw + g) for i in range(3)]

    def toc_card(x, y, h, no, title, desc, subs):
        p.rect(x, y, cw, h, fill=CARD, stroke=LINE, r=16)
        p.text(x + 36, y + 34, no + ".", 32, 700, ACCENT)
        p.text(x + 84, y + 34, title, 32, 700, INK)
        if desc:
            p.text(x + 84, y + 92, desc, 24, 400, MUTED, cw - 120)
        if subs:
            step = (h - 140) / len(subs)
            for i, (sn, st, sd) in enumerate(subs):
                yy = y + 120 + i * step
                p.parts.append(f'<line x1="{x + 36}" y1="{yy:.1f}" x2="{x + cw - 36}" y2="{yy:.1f}" stroke="{LINE}" stroke-width="2"/>')
                p.text(x + 36, yy + 26, sn, 26, 700, MUTED)
                p.text(x + 100, yy + 26, st, 27, 700, INK, cw - 136)
                p.text(x + 100, yy + 72, sd, 22, 400, MUTED, cw - 136)

    small = [t for t in TOC if not t[3]]
    sh = (BOT - TOP - 2 * 28) / 3
    for i, t in enumerate(small):
        toc_card(xs[0], TOP + i * (sh + 28), sh, *t)
    toc_card(xs[1], TOP, BOT - TOP, *TOC[1])
    toc_card(xs[2], TOP, BOT - TOP, *TOC[2])
    add("02-목차", p)

    def task(no, title, items, imgs, name, note=None):
        """왼쪽: 단계 카드(아래 참고 상자), 오른쪽: 화면. imgs = [(그림, crop|None), ...]"""
        p = Page()
        title_bar(p, no, title)
        lw = 660
        y1 = note_box(p, M, lw, note, BOT) - 24 if note else BOT
        steps(p, M, TOP, y1, lw, items)
        rx = M + lw + 64
        rw = W - M - rx
        if len(imgs) == 1:
            p.image(imgs[0][0], rx, TOP, rw, BOT - TOP, imgs[0][1])
        else:
            iw = (rw - 48) / 2
            for i, (im, cr) in enumerate(imgs):
                p.image(im, rx + i * (iw + 48), TOP, iw, BOT - TOP, cr)
        add(name, p)

    task("1.", "접속 방법",
         ["웹 브라우저에서 [데모 주소] 접속",
          "로그인 화면 우측 [데모 코드] 목록에서 관리자 또는 선수 선택",
          "실제 운영 시 관리자가 발급한 로그인 코드 입력 후 [로그인] 클릭",
          "PC·휴대폰 모두 같은 웹 주소로 접속(별도 앱 설치 없음)",
          "최초 접속 시 표시되는 안내 화면 확인 또는 [건너뛰기] 클릭"],
         [("login.png", (150, 110, 2580, 1560))], "03-접속-방법",
         note="※ 로그인 코드는 대·소문자를 구분하지 않으며, 안내문 전체를 붙여 넣어도 코드가 인식됨")
    task("2.1", "선수 등록",
         ["[선수 관리] 화면에서 [선수 등록] 클릭",
          "이름 및 출생연도 입력 후 [등록하고 코드 받기] 클릭",
          "발급된 로그인 코드를 [복사], [안내문 복사], [카톡·문자로 보내기] 중 하나로 선수에게 전달",
          "전달 완료 후 [닫기] 클릭"],
         [("admin-register.png", None)], "04-선수-등록",
         note="※ 로그인 코드는 등록 직후에만 확인 가능함. 분실 시 선수 상세 화면의 [로그인 코드 새로 발급]으로 재발급")
    task("2.2", "경기 기록 입력",
         ["[선수 관리] 표에서 해당 선수 이름 클릭",
          "[경기 기록] 항목에 대회 연월, 대회 구분, 계체, 인상, 용상 입력",
          "[추가] 클릭 시 경기력 예측 및 전체 선수 단계 자동 재산정",
          "잘못 입력한 기록은 행 우측 삭제 버튼으로 삭제"],
         [("admin-records.png", None)], "05-경기-기록-입력",
         note="※ 예측에는 대회 기록 3건(마지막 1건 + 이전 2건) 이상이 필요하며, 기록이 부족한 선수는 가장 낮은 단계로 배정됨")
    task("2.3", "진행 현황 확인 및 자료 내려받기",
         ["[선수 관리] 표에서 단계, 실제−예측, 이번 주 진행, 이수, 퀴즈, 질의 수 확인",
          "선수 이름 클릭 시 경기 기록, 예측 결과, 퀴즈·질의 내역 확인",
          "[엑셀(CSV)로 받기]에서 선수별 요약, 퀴즈 풀이, 교육 이수, 질문과 답, 경기 기록 중 선택하여 내려받기"],
         [("admin-table.png", (150, 110, 2580, 1690))], "06-진행-현황",
         note="※ 교육 이수 및 퀴즈 기록에는 당시 단계가 함께 저장되어 단계별 비교가 가능함")
    task("2.4", "단계 설정",
         ["상단 메뉴에서 [단계 설정] 클릭",
          "단계별 주당 교육 수, 깜짝 퀴즈 확률, 회당 문항 수 입력",
          "필요 시 [단계 추가] 또는 [가장 높은 단계 빼기]로 단계 수 조정",
          "[저장하고 단계 다시 나누기] 클릭"],
         [("admin-settings.png", (150, 110, 2580, 1690))], "07-단계-설정",
         note="※ 변경된 교육 수는 다음 주(월요일)부터 적용됨")
    task("3.1", "주간 교육 수강",
         ["선수 코드로 로그인 후 [첫 교육 듣기] 또는 [다음 교육 듣기] 클릭",
          "교육 설명문 확인(밑줄 표시 용어는 클릭 시 풀이 표시)",
          "하단 객관식 퀴즈 1문항 풀이 시 해당 교육 완료 처리",
          "[다음 교육]으로 이번 주 교육 계속 수강"],
         [("pc-lesson.png", (560, 170, 1760, 1940))], "08-주간-교육-수강",
         note="※ 하루 첫 접속 시 이미 이수한 교육에서 깜짝 퀴즈가 출제될 수 있음")
    task("3.2", "금지약물 질의",
         ["상단 메뉴에서 [질문하기] 클릭",
          "약 이름(제품명·성분명) 또는 규정 관련 질문 입력 후 전송",
          "답변 하단 [2026 금지목록 판정] 카드에서 제품·성분별 금지 여부 확인",
          "답변에 사용한 교육 및 출처 확인"],
         [("pc-ask.png", (1040, 128, 1480, 1672)), ("pc-ask-card.png", (1040, 128, 1480, 1672))], "09-금지약물-질의",
         note="※ 금지 여부는 판정 카드 기준으로 확인. 답변 문장과 다를 경우 판정 카드를 따름")
    task("3.3", "학습 기록 확인",
         ["상단 메뉴에서 [내 학습 기록] 클릭",
          "완료한 교육 수 및 첫 시도 정답률 확인",
          "[오답 다시 풀기]에서 틀린 문제 재풀이",
          "[지난 질문]에서 이전 질의 및 답변 확인"],
         [("history.png", (180, 0, 1240, 810))], "10-학습-기록-확인")

    # 유의 사항: 2×3 칸
    p = Page()
    title_bar(p, "4.", "유의 사항")
    notes = [("데모 환경", "매일 초기화되며, 가상 선수 100명의 경기 기록이 입력되어 있음"),
             ("AI 답변", "생성형 AI가 교육 자료를 근거로 작성. 금지 여부는 금지목록 규칙에 따른 판정 카드를 따름"),
             ("선수 화면", "단계 및 순위는 표시되지 않으며, 주간 교육 개수만 표시됨"),
             ("단계의 의미", "교육량을 정하는 기준이며, 도핑 여부 판정과 무관함"),
             ("로그인 코드", "분실 시 관리자가 선수 상세 화면에서 재발급"),
             ("권장 환경", "최신 Chrome·Safari·Edge 브라우저, 휴대폰·PC 모두 지원")]
    g = 32
    cw, ch = (W - 2 * M - 2 * g) / 3, (BOT - TOP - g) / 2
    for i, (t, s) in enumerate(notes):
        x, y = M + (i % 3) * (cw + g), TOP + (i // 3) * (ch + g)
        p.rect(x, y, cw, ch, fill=CARD, stroke=LINE, r=16)
        p.rect(x, y + 40, 8, 48, fill=ACCENT, r=0)
        p.text(x + 40, y + 44, t, 32, 700, INK)
        p.text(x + 40, y + 120, s, 27, 400, BODY, cw - 80, lh=1.6)
    add("11-유의-사항", p)

    # 사용 영상
    p = Page()
    title_bar(p, "5.", "사용 영상")
    g = 64
    vw = (W - 2 * M - g) / 2
    vh = vw * 9 / 16
    for i, (t, f, d, flow, thumb) in enumerate(VIDEOS):
        x = M + i * (vw + g)
        dx, dy, dw, dh = p.image(thumb, x, TOP, vw, vh, r=14)
        cx, cy = dx + dw / 2, dy + dh / 2
        p.parts.append(f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="52" fill="#16191E" opacity="0.72"/>'
                       f'<polygon points="{cx - 16:.1f},{cy - 26:.1f} {cx - 16:.1f},{cy + 26:.1f} {cx + 28:.1f},{cy:.1f}" fill="#FFFFFF"/>')
        y = TOP + vh + 40
        p.text(x, y, t, 34, 700, INK)
        p.text(x + width(t, 34) + 20, y + 8, d, 26, 400, MUTED)
        p.text(x, y + 66, flow, 26, 400, BODY, vw, lh=1.6)
        p.text(x, y + 186, f, 22, 400, MUTED)
    add("12-사용-영상", p)
    return out


d = OUT / "manual"
d.mkdir(parents=True, exist_ok=True)
for old in d.glob("*.svg"):
    old.unlink()
pages = manual()
for name, page in pages:
    (d / f"{name}.svg").write_text(page.svg(name), encoding="utf-8")
print("manual", len(pages))
