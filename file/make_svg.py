"""발표 슬라이드와 사용 설명서를 SVG(1920×1080)로 만든다. HTML(foreignObject) 없이 글자·도형·그림만 써서
PowerPoint·Keynote·Figma에 넣어도 깨지지 않게. 화면 캡처는 SVG 안에 넣는다(파일 하나만 옮겨도 보이게).

    python3 file/make_svg.py     # file/ppt, file/manual 을 다시 만든다(화면 캡처는 file/img, 더미 데이터)
"""

import base64
import struct
import sys
from pathlib import Path

IMG = Path(__file__).parent / "img"
OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).parent
W, H, M = 1920, 1080, 128
FONT = "'Noto Sans KR','Pretendard','Apple SD Gothic Neo','Malgun Gothic',sans-serif"
BG, DARK, INK, BODY, MUTED, ACCENT, LINE, CARD = "#F7F7F5", "#16191E", "#1B1E23", "#4A5059", "#737983", "#2F5BB7", "#E3E5E8", "#FDFDFB"
DBODY, DACCENT, DCARD, DLINE = "#BFC4CC", "#8FB2F2", "#20242B", "#2E333B"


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
    def __init__(self, dark: bool = False):
        self.dark = dark
        self.parts: list[str] = []
        self.defs: list[str] = []
        self.n = 0

    def text(self, x, y, s, size=30, weight=400, color=None, maxw=1664, lh=1.5, anchor="start") -> float:
        color = color or (DBODY if self.dark else BODY)
        lines = wrap(s, size, maxw)
        for i, line in enumerate(lines):
            by = y + size * 0.88 + i * size * lh
            self.parts.append(f'<text x="{x}" y="{by:.1f}" font-size="{size}" font-weight="{weight}" fill="{color}" '
                              f'text-anchor="{anchor}">{esc(line)}</text>')
        return len(lines) * size * lh

    def rect(self, x, y, w, h, fill=None, stroke=None, r=24, sw=2):
        fill = fill or (DCARD if self.dark else CARD)
        st = f' stroke="{stroke}" stroke-width="{sw}"' if stroke else ""
        self.parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"{st}/>')

    def card(self, x, y, w, h, stroke=None):
        self.rect(x, y, w, h, stroke=stroke or (DLINE if self.dark else LINE))

    def image(self, name, x, y, w, h, r=20, shadow=True):
        data = (IMG / name).read_bytes()
        iw, ih = struct.unpack(">II", data[16:24])
        scale = min(w / iw, h / ih)
        dw, dh = iw * scale, ih * scale
        dx, dy = x + (w - dw) / 2, y + (h - dh) / 2
        self.n += 1
        cid = f"c{self.n}"
        self.defs.append(f'<clipPath id="{cid}"><rect x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" rx="{r}"/></clipPath>')
        if shadow:
            self.parts.append(f'<rect x="{dx + 4:.1f}" y="{dy + 12:.1f}" width="{dw:.1f}" height="{dh:.1f}" rx="{r}" fill="#16191E" opacity="0.08"/>')
        b64 = base64.b64encode(data).decode()
        self.parts.append(f'<image x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" clip-path="url(#{cid})" '
                          f'preserveAspectRatio="xMidYMid meet" href="data:image/png;base64,{b64}"/>')
        self.parts.append(f'<rect x="{dx:.1f}" y="{dy:.1f}" width="{dw:.1f}" height="{dh:.1f}" rx="{r}" fill="none" stroke="{LINE}" stroke-width="2"/>')

    def arrow(self, x, y, w=48, h=24, color="#B5BAC2"):
        self.parts.append(f'<polygon points="{x},{y + h * 0.3} {x + w * 0.6},{y + h * 0.3} {x + w * 0.6},{y} {x + w},{y + h / 2} '
                          f'{x + w * 0.6},{y + h} {x + w * 0.6},{y + h * 0.7} {x},{y + h * 0.7}" fill="{color}"/>')

    def head(self, eyebrow, title, size=60, y=M) -> float:
        self.text(M, y, eyebrow, 26, 700, DACCENT if self.dark else ACCENT)
        h = self.text(M, y + 60, title, size, 700, "#F2F2EE" if self.dark else INK, lh=1.22)
        return y + 60 + h + 48

    def svg(self, label: str) -> str:
        bg = DARK if self.dark else BG
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{esc(label)}">'
                f'<defs>{"".join(self.defs)}</defs><rect width="{W}" height="{H}" fill="{bg}"/>'
                f'<g font-family="{FONT}">{"".join(self.parts)}</g></svg>')


def numbered(p: Page, x, y, items, maxw, size=30, gap=26) -> float:
    for i, s in enumerate(items, 1):
        p.text(x, y, str(i), size, 700, DACCENT if p.dark else ACCENT)
        y += p.text(x + 52, y, s, size, 400, None, maxw - 52) + gap
    return y


def footer(p: Page, s: str):
    p.text(M, H - 72, s, 22, 400, MUTED)


# ---------------- 공통: 제목줄·쪽 번호 ----------------
def title_bar(p: Page, no: str, title: str, sub: str = "") -> float:
    """개조식 발표 제목: 번호 + 제목, 아래 가는 선. 반환: 본문 시작 y."""
    p.text(M, 96, no, 28, 700, ACCENT)
    p.text(M + (60 if no else 0), 92, title, 44, 700, INK)
    if sub:
        p.text(M, 160, sub, 26, 400, MUTED)
    p.parts.append(f'<line x1="{M}" y1="{214 if sub else 170}" x2="{W - M}" y2="{214 if sub else 170}" stroke="{INK}" stroke-width="3"/>')
    return 262 if sub else 218


def page_no(p: Page, n: int, label: str):
    p.text(W - M, H - 64, f"{label}  |  {n}", 20, 400, MUTED, anchor="end")


def bullets(p: Page, x, y, items, maxw, size=30, gap=22, mark="■") -> float:
    for s in items:
        sub = s.startswith("- ")
        s = s[2:] if sub else s
        xx = x + (48 if sub else 0)
        p.text(xx, y + (size * 0.05), "–" if sub else mark, size * (1 if sub else 0.6), 700, MUTED if sub else ACCENT)
        y += p.text(xx + 40, y, s, size - (2 if sub else 0), 400, None, maxw - 40 - (48 if sub else 0)) + gap
    return y


def box(p: Page, x, y, w, h, title, body="", fill=None, tcolor=INK, bcolor=None, size=30):
    p.rect(x, y, w, h, fill=fill or CARD, stroke=None if fill else LINE, r=14)
    p.text(x + w / 2, y + (h / 2 - (size * 0.75 if body else size * 0.6)), title, size, 700, tcolor, w - 32, anchor="middle")
    if body:
        p.text(x + w / 2, y + h / 2 + 8, body, 22, 400, bcolor or "#6B717B", w - 32, anchor="middle")


def line(p: Page, x1, y1, x2, y2, color="#9AA0A8", head=True):
    p.parts.append(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="3"/>')
    if head:
        p.parts.append(f'<polygon points="{x2},{y2} {x2 - 14},{y2 - 8} {x2 - 14},{y2 + 8}" fill="{color}"/>')


# ---------------- 발표 슬라이드 ----------------
DECK = "역도 선수 맞춤형 도핑 예방 교육 플랫폼"


def ppt() -> list[tuple[str, Page]]:
    out: list[tuple[str, Page]] = []

    def add(name, p):
        if out:
            page_no(p, len(out) + 1, DECK)
        out.append((name, p))

    # 1 표지
    p = Page()
    p.rect(0, 0, 24, H, fill=ACCENT, r=0)
    p.text(M, 300, "랩 미팅 발표", 28, 700, ACCENT)
    p.text(M, 360, "역도 선수 맞춤형\n도핑 예방 교육 플랫폼 개발", 76, 700, INK, 1100, lh=1.25)
    p.text(M, 580, "경기력 예측 결과에 근거한 교육량 차등 배정 및 금지약물 질의응답 기능 구현", 30, 400, "#3A3F47", 1100)
    p.parts.append(f'<line x1="{M}" y1="690" x2="{M + 1100}" y2="690" stroke="{LINE}" stroke-width="2"/>')
    p.text(M, 720, "[발표자]   |   [소속]   |   [날짜]", 26, 400, MUTED)
    add("01-표지", p)

    # 2 목차
    p = Page()
    y = title_bar(p, "", "목차")
    items = ["개발 배경 및 필요성", "개발 목적", "시스템 구성", "주요 기능", "시연", "데이터 수집 및 활용", "기대 효과"]
    for i, s in enumerate(items, 1):
        yy = y + 30 + (i - 1) * 92
        p.text(M + 40, yy, f"{i:02d}", 40, 700, ACCENT)
        p.text(M + 160, yy + 2, s, 36, 500 if i else 400, INK)
        p.parts.append(f'<line x1="{M + 40}" y1="{yy + 74}" x2="{M + 1100}" y2="{yy + 74}" stroke="{LINE}" stroke-width="1.5"/>')
    add("02-목차", p)

    # 3 배경(1) 사례
    p = Page()
    y = title_bar(p, "1.", "개발 배경 및 필요성 (1) 비의도적 도핑 사례", "의약품·보충제의 금지 성분 섭취로 인한 도핑방지규정 위반이 반복적으로 보고됨")
    cw = (1664 - 48) / 2
    for i, (head, rows, src) in enumerate([
        ("사례 1. 가족 처방약 복용", [("종목", "역도"), ("경위", "대회 전 허리 통증으로 부친의 처방 진통제 복용"), ("검출", "이뇨제(히드로클로로티아지드)"), ("제재", "자격정지 1년")],
         "출처: KADA 2024 도핑길라잡이(사례집) 1-4"),
        ("사례 2. 보충제 오염", [("종목", "국외 선수"), ("경위", "구매한 보충제에 금지 성분 함유"), ("검출", "히게나민(1mL당 7ng, 극미량)"), ("제재", "자격정지 2년")],
         "출처: KADA 2022 도핑방지규정위반 사례집 국외사례 14"),
    ]):
        x = M + i * (cw + 48)
        p.card(x, y, cw, 520)
        p.text(x + 40, y + 36, head, 32, 700, INK)
        yy = y + 110
        for k, v in rows:
            p.text(x + 40, yy, k, 26, 700, ACCENT)
            yy += max(p.text(x + 150, yy, v, 26, 400, None, cw - 190), 40) + 18
        p.text(x + 40, y + 460, src, 20, 400, MUTED, cw - 80)
    p.text(M, y + 560, "→ 선수 본인이 금지 성분 포함 여부를 인지하지 못한 상태에서 발생 (엄격책임 원칙에 따라 고의 여부와 무관하게 위반 성립)", 26, 500, "#3A3F47")
    add("03-배경-사례", p)

    # 4 배경(2) 한계
    p = Page()
    y = title_bar(p, "1.", "개발 배경 및 필요성 (2) 기존 교육 방식의 한계")
    cw = (1664 - 120) / 2
    p.card(M, y + 20, cw, 420)
    p.text(M + 40, y + 56, "현행 교육", 32, 700, INK)
    bullets(p, M + 40, y + 130, ["선수 특성과 무관하게 동일 내용·동일 분량 제공", "일회성·집합식 교육 중심", "의약품·보충제 복용 전 즉시 확인 수단 부족"], cw - 80, 28)
    p.arrow(M + cw + 30, y + 210, 60, 32, ACCENT)
    p.rect(M + cw + 120, y + 20, cw, 420, fill="#EEF3FC", stroke=ACCENT, r=24)
    p.text(M + cw + 160, y + 56, "개선 방향", 32, 700, ACCENT)
    bullets(p, M + cw + 160, y + 130, ["선수별 필요 수준에 따른 교육량 차등화", "주 단위 분산 학습 및 반복 확인", "상시 이용 가능한 금지약물 질의응답 체계"], cw - 80, 28)
    add("04-배경-한계", p)

    # 5 목적
    p = Page()
    y = title_bar(p, "2.", "개발 목적")
    p.text(M, y + 10, "역도 선수를 대상으로 경기력 예측 결과에 근거하여 교육량을 차등 배정하고, 금지약물 여부를 즉시 확인할 수 있는 웹 기반 교육 플랫폼 구축", 32, 500, INK, 1664)
    cw3 = (1664 - 2 * 40) / 3
    for i, (n, t, s) in enumerate([("목적 1", "교육량 차등 배정", "경기력 예측 결과(실제−예측)에 따라 5단계로 구분, 주당 교육 3~15개 배정"),
                                   ("목적 2", "금지약물 질의응답", "제품명·성분명 입력 시 2026 금지목록 기준 판정 및 교육 자료 근거 설명 제공"),
                                   ("목적 3", "교육 이력 데이터 수집", "교육 이수·퀴즈·질의 기록을 단계 정보와 함께 저장, 분석 자료로 활용")]):
        x = M + i * (cw3 + 40)
        p.card(x, y + 150, cw3, 400)
        p.text(x + 36, y + 186, n, 24, 700, ACCENT)
        p.text(x + 36, y + 236, t, 34, 700, INK, cw3 - 72)
        p.text(x + 36, y + 310, s, 26, 400, None, cw3 - 72)
    add("05-개발-목적", p)

    # 6 시스템 구성
    p = Page()
    y = title_bar(p, "3.", "시스템 구성")
    top = y + 40
    box(p, M, top + 60, 300, 150, "선수", "휴대폰·PC")
    box(p, M, top + 300, 300, 150, "관리자", "PC·휴대폰")
    box(p, M + 420, top + 180, 320, 150, "웹 화면", "React · TypeScript")
    box(p, M + 860, top + 180, 320, 150, "서버", "Python · FastAPI")
    rights = [("운영 DB", "선수·기록·이수·퀴즈·질의"), ("경기력 예측 모델", "실제−예측 산출"), ("금지약물 조회표", "WADA 2026 · 국내 의약품"),
              ("교육 자료 300개", "WADA·KADA 근거"), ("생성형 AI", "Claude · 근거 기반 답변")]
    for i, (t, s) in enumerate(rights):
        box(p, M + 1300, top + i * 112, 364, 92, t, s, size=26)
        line(p, M + 1180, top + 255, M + 1300, top + i * 112 + 46)
    line(p, M + 300, top + 135, M + 420, top + 240)
    line(p, M + 300, top + 375, M + 420, top + 270)
    line(p, M + 740, top + 255, M + 860, top + 255)
    p.text(M, top + 600, "■ 배포: Docker 단일 서버(화면과 API를 한 서버에서 제공)    ■ 선수 이름·기록·단계 정보는 생성형 AI에 전송하지 않음", 24, 400, MUTED)
    add("06-시스템-구성", p)

    # 7 기능(1) 교육량 차등 배정
    p = Page()
    y = title_bar(p, "4.", "주요 기능 (1) 교육량 차등 배정")
    steps = [("경기 기록 입력", "관리자"), ("경기력 예측", "예측 모델"), ("실제 − 예측", "산출"), ("5단계 구분", "인원 균등 분할"), ("주간 교육 배정", "주 3~15개")]
    bw = (1664 - 4 * 64) / 5
    x = M
    for i, (t, s) in enumerate(steps):
        last = i == len(steps) - 1
        box(p, x, y + 20, bw, 130, t, s, fill=ACCENT if last else None, tcolor="#F7F7F5" if last else INK, bcolor="#DCE6FA" if last else None, size=28)
        x += bw
        if not last:
            p.arrow(x + 10, y + 73, 44, 24)
            x += 64
    y += 200
    cols = [M, M + 430, M + 680, M + 930, M + 1180, M + 1430]
    rows = [["구분", "1단계", "2단계", "3단계", "4단계", "5단계"], ["주당 교육 수", "3개", "6개", "9개", "12개", "15개"],
            ["깜짝 퀴즈 확률(1일 첫 접속)", "20%", "35%", "50%", "65%", "80%"], ["회당 퀴즈 문항 수", "1", "2", "2", "3", "3"]]
    for r, row in enumerate(rows):
        if r == 0:
            p.rect(M, y - 8, 1664, 62, fill="#EEEFEC", r=6)
        for c, cell in enumerate(row):
            p.text(cols[c] + 20, y + 4, cell, 26, 700 if r == 0 or c == 0 else 400, INK if r == 0 or c == 0 else "#3A3F47")
        y += 66
        p.parts.append(f'<line x1="{M}" y1="{y - 10}" x2="{M + 1664}" y2="{y - 10}" stroke="{LINE}" stroke-width="1.5"/>')
    bullets(p, M, y + 16, ["모든 단계가 동일한 주제 순서(13개 대분류 순환)로 학습하며 교육 분량만 차등함",
                           "선수 화면에는 단계·순위를 표시하지 않고 해당 주의 교육 개수만 표시함",
                           "단계는 교육량 결정 기준이며 도핑 여부 판정과 무관함"], 1664, 24, 12)
    add("07-교육량-차등-배정", p)

    def two_shots(no_title, items, a, b, name, note=None):
        p = Page()
        y = title_bar(p, "4.", no_title)
        yy = bullets(p, M, y + 20, items, 820, 28, 24)
        if note:
            p.text(M, yy + 20, note, 22, 400, MUTED, 820)
        p.image(a, 1012, y, 360, 1080 - y - 120)
        p.image(b, 1432, y, 360, 1080 - y - 120)
        add(name, p)

    two_shots("주요 기능 (2) 교육 콘텐츠",
              ["교육 콘텐츠 300개, 13개 대분류로 구성", "- WADA 교육 국제표준(ISE) 필수 주제 12개 및 대회 전 교육",
               "교육 1건 = 짧은 설명문 + 객관식 1문항", "소제목별 근거 문서(WADA·KADA) 및 원문 링크 명시",
               "한국도핑방지규정·2026 금지목록·원문과 2차례 대조 검토", "어려운 용어 21개 풀이 기능 제공",
               "깜짝 퀴즈: 1일 첫 접속 시 기 이수 교육에서 출제, 오답 우선"],
              "phone-home.png", "phone-lesson.png", "08-교육-콘텐츠")
    two_shots("주요 기능 (3) 금지약물 질의응답",
              ["제품명·성분명·한약재명 입력 시 금지 여부 즉시 판정", "- 2026 금지목록 443개 성분, 국내 의약품 33,073개, KADA 한약재 11종",
               "판정은 금지목록 규칙으로 수행(생성형 AI 미관여)", "설명은 교육 자료 검색 결과를 근거로 생성형 AI가 작성",
               "- 평소/경기기간 중 구분, 출처 표시", "- 교육 자료에 없는 내용은 별도 표시",
               "검사 회피·강요 등 질문은 정해진 답변으로 응답"],
              "phone-ask.png", "phone-ask-card.png", "09-금지약물-질의응답")

    p = Page()
    y = title_bar(p, "4.", "주요 기능 (4) 관리자 기능")
    p.image("admin-table.png", M, y + 10, 1000, 625)
    rows = [("선수 등록", "가입 절차 없이 등록, 로그인 코드 및 안내문 발급"), ("경기 기록 입력", "입력 즉시 예측 및 전체 단계 재산정"),
            ("진행 현황 조회", "선수별 주간 진행·이수·퀴즈·질의 내역 확인"), ("단계 설정", "단계 수 및 단계별 교육 수·퀴즈 확률 조정"),
            ("자료 내려받기", "엑셀(CSV) 5종 제공")]
    yy = y + 10
    for t, s in rows:
        p.text(M + 1048, yy, t, 28, 700, INK)
        yy += 44 + p.text(M + 1048, yy + 44, s, 24, 400, None, 616) + 30
    add("10-관리자-기능", p)

    p = Page(dark=True)
    p.text(M, 300, "5.", 36, 700, DACCENT)
    p.text(M, 350, "시연", 96, 700, "#F2F2EE")
    numbered(p, M, 520, ["관리자: 선수 등록 → 경기 기록 입력 → 진행 현황 확인 → 단계 설정",
                         "선수: 주간 교육 수강 → 퀴즈 풀이 → 금지약물 질의 → 학습 기록 확인"], 1500, gap=24)
    p.text(M, 720, "시연 영상: file/video/관리자_사용영상.mp4, file/video/선수_사용영상.mp4", 24, 400, DBODY)
    page_no(p, len(out) + 1, DECK)
    out.append(("11-시연", p))

    p = Page()
    y = title_bar(p, "6.", "데이터 수집 및 활용")
    cw5 = (1664 - 4 * 24) / 5
    for i, (t, s) in enumerate([("선수별 요약", "단계, 실제−예측, 이수 수, 정답률, 질의 수"), ("교육 이수", "교육별 배정 주·이수 시각·배정 당시 단계"),
                                ("퀴즈 풀이", "첫 시도·재풀이·깜짝 퀴즈 구분, 풀이 당시 단계"), ("질의응답", "질문 원문 및 답변"), ("경기 기록", "대회별 인상·용상·합계·체급")]):
        x = M + i * (cw5 + 24)
        p.card(x, y + 20, cw5, 280)
        p.text(x + 28, y + 50, t, 30, 700, INK, cw5 - 56)
        p.text(x + 28, y + 110, s, 24, 400, None, cw5 - 56)
    bullets(p, M, y + 350, ["관리자 화면에서 엑셀(CSV) 파일로 즉시 내려받기 가능",
                            "교육·퀴즈 기록마다 당시 단계를 함께 저장하여 단계 변동과 무관하게 단계별 비교 가능",
                            "활용 예: 단계별 교육 이수율, 첫 시도 정답률, 주제별 오답률, 질의 주제 분석"], 1664, 28, 18)
    add("12-데이터", p)

    p = Page()
    y = title_bar(p, "7.", "기대 효과")
    for i, (t, s) in enumerate([("선수", "개인별 필요 수준에 맞춘 교육량 제공\n의약품·보충제 복용 전 금지 여부 즉시 확인"),
                                ("지도자·관리자", "선수별 교육 진행 현황의 체계적 관리\n교육 대상 등록 및 운영 절차 간소화"),
                                ("연구", "교육량 차등 효과 분석을 위한 기초 자료 확보\n비의도적 도핑 예방 교육 모형 제시")]):
        yy = y + 20 + i * 200
        p.rect(M, yy, 300, 170, fill=ACCENT if i == 0 else "#EEF3FC", r=14)
        p.text(M + 150, yy + 62, t, 32, 700, "#F7F7F5" if i == 0 else ACCENT, anchor="middle")
        p.card(M + 320, yy, 1344, 170)
        p.text(M + 360, yy + 34, s, 28, 400, "#3A3F47", 1264, lh=1.6)
    add("13-기대-효과", p)
    return out


# ---------------- 사용 설명서 ----------------
DOC = "도핑 예방 교육 플랫폼 사용 설명서"


def manual() -> list[tuple[str, Page]]:
    out: list[tuple[str, Page]] = []

    def add(name, p):
        if out:
            page_no(p, len(out) + 1, DOC)
        out.append((name, p))

    p = Page()
    p.rect(0, 0, 24, H, fill=ACCENT, r=0)
    p.text(M, 330, "사용 설명서", 28, 700, ACCENT)
    p.text(M, 390, "도핑 예방 교육 플랫폼", 76, 700, INK)
    p.text(M, 510, "관리자 및 선수용 화면 사용 방법", 32, 400, "#3A3F47")
    p.parts.append(f'<line x1="{M}" y1="600" x2="{M + 1100}" y2="600" stroke="{LINE}" stroke-width="2"/>')
    p.text(M, 630, "버전 1.0   |   [날짜]", 26, 400, MUTED)
    add("01-표지", p)

    p = Page()
    y = title_bar(p, "", "목차")
    toc = [("1.", "접속 방법", False), ("2.", "관리자 기능", False), ("2.1", "선수 등록", True), ("2.2", "경기 기록 입력", True),
           ("2.3", "진행 현황 확인 및 자료 내려받기", True), ("2.4", "단계 설정", True), ("3.", "선수 기능", False),
           ("3.1", "주간 교육 수강", True), ("3.2", "금지약물 질의", True), ("3.3", "학습 기록 확인", True), ("4.", "유의 사항", False)]
    for i, (n, s, sub) in enumerate(toc):
        yy = y + 20 + i * 60
        p.text(M + (80 if sub else 0), yy, n, 28, 700 if not sub else 500, ACCENT if not sub else MUTED)
        p.text(M + (170 if sub else 90), yy, s, 28, 700 if not sub else 400, INK)
    add("02-목차", p)

    def task(no, title, steps, img, name, note=None, two=False, narrow=False):
        p = Page()
        y = title_bar(p, no, title)
        yy = y + 20
        for i, s in enumerate(steps, 1):
            p.text(M, yy, f"{i})", 28, 700, ACCENT)
            yy += p.text(M + 56, yy, s, 28, 400, None, 780) + 22
        if note:
            lines = wrap(note, 24, 760)
            hgt = len(lines) * 24 * 1.5 + 44
            p.rect(M, yy + 14, 840, hgt, fill="#EEF3FC", r=12)
            p.text(M + 28, yy + 36, note, 24, 400, "#2A3F6B", 790)
        area_h = 1080 - y - 120
        if two:
            p.image(img[0], 1032, y, 350, area_h)
            p.image(img[1], 1442, y, 350, area_h)
        elif narrow:
            p.image(img, 1237, y, 350, area_h)
        else:
            p.image(img, 1032, y, 760, area_h)
        add(name, p)

    task("1.", "접속 방법",
         ["웹 브라우저에서 [데모 주소] 접속", "로그인 화면 우측 [데모 코드] 목록에서 관리자 또는 선수 선택",
          "실제 운영 시에는 관리자가 발급한 로그인 코드 입력 후 [로그인] 클릭", "최초 접속 시 표시되는 안내 화면 확인 또는 [건너뛰기] 클릭"],
         "login.png", "03-접속-방법", note="※ 로그인 코드는 대·소문자를 구분하지 않으며, 안내문 전체를 붙여 넣어도 코드가 인식됨")
    task("2.1", "선수 등록",
         ["[선수 관리] 화면에서 [선수 등록] 클릭", "이름 및 출생연도 입력 후 [등록하고 코드 받기] 클릭",
          "발급된 로그인 코드를 [복사]하거나 [안내문 복사]·[카톡·문자로 보내기]로 선수에게 전달", "전달 완료 후 [닫기] 클릭"],
         "admin-register.png", "04-선수-등록", note="※ 로그인 코드는 등록 직후에만 확인 가능함. 분실 시 선수 상세 화면의 [로그인 코드 새로 발급]으로 재발급")
    task("2.2", "경기 기록 입력",
         ["[선수 관리] 표에서 해당 선수 이름 클릭", "[경기 기록] 항목에 대회 연월, 대회 구분, 계체, 인상, 용상 입력",
          "[추가] 클릭 시 경기력 예측 및 전체 선수 단계가 자동으로 재산정됨", "잘못 입력한 기록은 행 우측 삭제 버튼으로 삭제"],
         "admin-records.png", "05-경기-기록-입력", note="※ 예측에는 대회 기록 3건(마지막 1건 + 이전 2건) 이상이 필요하며, 기록이 부족한 선수는 가장 낮은 단계로 배정됨")
    task("2.3", "진행 현황 확인 및 자료 내려받기",
         ["[선수 관리] 표에서 단계, 실제−예측, 이번 주 진행, 이수, 퀴즈, 질의 수 확인", "선수 이름 클릭 시 경기 기록, 예측 결과, 퀴즈·질의 내역 확인",
          "[엑셀(CSV)로 받기]에서 선수별 요약, 퀴즈 풀이, 교육 이수, 질문과 답, 경기 기록 중 선택하여 내려받기"],
         "admin-table.png", "06-진행-현황")
    task("2.4", "단계 설정",
         ["상단 메뉴에서 [단계 설정] 클릭", "단계별 주당 교육 수, 깜짝 퀴즈 확률, 회당 문항 수 입력",
          "필요 시 [단계 추가] 또는 [가장 높은 단계 빼기]로 단계 수 조정", "[저장하고 단계 다시 나누기] 클릭"],
         "admin-settings.png", "07-단계-설정", note="※ 변경된 교육 수는 다음 주(월요일)부터 적용됨")
    task("3.1", "주간 교육 수강",
         ["선수 코드로 로그인 후 [첫 교육 듣기] 또는 [다음 교육 듣기] 클릭", "교육 설명문 확인(밑줄 표시 용어는 클릭 시 풀이 표시)",
          "하단 객관식 퀴즈 1문항 풀이 시 해당 교육 완료 처리", "[다음 교육]으로 이번 주 교육 계속 수강"],
         ("phone-home.png", "phone-lesson.png"), "08-주간-교육-수강", two=True,
         note="※ 1일 첫 접속 시 이미 이수한 교육에서 깜짝 퀴즈가 출제될 수 있음")
    task("3.2", "금지약물 질의",
         ["상단 메뉴에서 [질문하기] 클릭", "약 이름(제품명·성분명) 또는 규정 관련 질문 입력 후 전송",
          "답변 하단 [2026 금지목록 판정] 카드에서 제품·성분별 금지 여부 확인", "답변 하단 출처 및 관련 교육 확인"],
         ("phone-ask.png", "phone-ask-card.png"), "09-금지약물-질의", two=True,
         note="※ 금지 여부는 판정 카드 기준으로 확인. 답변 문장과 다를 경우 판정 카드를 따름")
    task("3.3", "학습 기록 확인",
         ["상단 메뉴에서 [내 학습 기록] 클릭", "완료한 교육 수 및 첫 시도 정답률 확인",
          "[오답 다시 풀기]에서 틀린 문제 재풀이", "[지난 질문]에서 이전 질의 및 답변 확인"],
         "phone-history.png", "10-학습-기록-확인", narrow=True)

    p = Page()
    y = title_bar(p, "4.", "유의 사항")
    bullets(p, M, y + 20, ["데모 환경은 매일 초기화되며 가상 선수 100명의 경기 기록이 입력되어 있음",
                           "질의응답의 답변은 생성형 AI가 교육 자료를 근거로 작성하며, 금지 여부 판정은 금지목록 규칙에 따름",
                           "선수 화면에는 단계 및 순위가 표시되지 않으며, 주간 교육 개수만 표시됨",
                           "단계는 교육량 결정 기준으로, 도핑 여부 판정과 무관함",
                           "로그인 코드 분실 시 관리자가 선수 상세 화면에서 재발급",
                           "권장 환경: 최신 Chrome·Safari·Edge 브라우저(휴대폰·PC 모두 지원)"], 1664, 30, 26)
    add("11-유의-사항", p)
    return out


for folder, pages in (("ppt", ppt()), ("manual", manual())):
    d = OUT / folder
    d.mkdir(parents=True, exist_ok=True)
    for name, page in pages:
        (d / f"{name}.svg").write_text(page.svg(name), encoding="utf-8")
    print(folder, len(pages))
