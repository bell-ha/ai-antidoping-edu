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


# ---------------- 발표 슬라이드 ----------------
def ppt() -> list[tuple[str, Page]]:
    out = []
    p = Page()
    p.text(M, 300, "랩 미팅 · [발표자] · [날짜]", 26, 700, ACCENT)
    p.text(M, 360, "도핑 예방 교육", 96, 700, INK)
    p.text(M, 500, "역도 선수를 위한 맞춤형 교육 사이트", 36, 400, "#3A3F47")
    p.text(M, 580, "선수마다 필요한 만큼 교육하고,\n궁금한 약은 바로 물어볼 수 있게", 26, 400, MUTED)
    p.image("login.png", 912, 265, 880, 550)
    out.append(("01-표지", p))

    p = Page()
    y = p.head("왜 만들었나", "선수들은 모르고 먹은 약 때문에 걸린다")
    cw = (1664 - 48) / 2
    for i, (big, t, body, src) in enumerate([
        ("1년", "아버지가 처방받은 진통제", "대회 전 허리가 아파 아버지의 진통제를 먹은 역도 선수. 시료에서 이뇨제(히드로클로로티아지드)가 나와 자격정지 1년.", "KADA 2024 도핑길라잡이(사례집) 1-4"),
        ("2년", "보충제 한 통", "산 보충제에 금지 성분(히게나민)이 들어 있었다. 1mL당 7ng, 아주 적은 양이었지만 자격정지 2년.", "KADA 2022 도핑방지규정위반 사례집 국외사례 14"),
    ]):
        x = M + i * (cw + 48)
        p.card(x, y, cw, 470)
        p.text(x + 48, y + 44, big, 80, 700, ACCENT, lh=1.1)
        p.text(x + 48, y + 150, t, 36, 700, INK)
        p.text(x + 48, y + 214, body, 30, 400, None, cw - 96)
        p.text(x + 48, y + 400, src, 22, 400, MUTED, cw - 96)
    out.append(("02-모르고-먹은-약", p))

    p = Page()
    y = p.head("왜 만들었나", "그런데 교육은 모두에게 똑같이 이뤄진다")
    for i, (t, lines, stroke) in enumerate([("지금", ["정해진 날, 같은 내용을, 같은 양으로 듣는다.", "약을 먹기 전에 바로 물어볼 곳이 마땅치 않다."], None),
                                             ("필요한 것", ["더 챙겨야 할 선수에게 더 자주, 조금씩.", "궁금할 때 그 자리에서 바로 확인."], ACCENT)]):
        x = M + i * (cw + 48)
        p.card(x, y, cw, 360, stroke)
        p.text(x + 48, y + 48, t, 36, 700, ACCENT if stroke else INK)
        yy = y + 120
        for line in lines:
            yy += p.text(x + 48, yy, line, 30, 400, None, cw - 96) + 18
    out.append(("03-똑같은-교육", p))

    p = Page(dark=True)
    y = p.head("무엇을 만들었나", "그래서 두 가지를 만들었다")
    for i, (n, t, body) in enumerate([("①", "주간 교육", "선수마다 한 주에 듣는 교육 수가 다르다. 적게는 3개, 많게는 15개."),
                                      ("②", "질문하기", "약 이름을 넣으면 금지인지 바로 알려 준다. 규정이 궁금할 때도 묻는다.")]):
        x = M + i * (cw + 48)
        p.card(x, y, cw, 380)
        p.text(x + 48, y + 44, n, 72, 700, DACCENT, lh=1.1)
        p.text(x + 48, y + 150, t, 36, 700, "#F2F2EE")
        p.text(x + 48, y + 214, body, 30, 400, None, cw - 96)
    out.append(("04-두-가지", p))

    p = Page()
    y = p.head("주간 교육", "기록이 예상보다 많이 오른 선수일수록\n교육을 더 받는다")
    steps = [("경기 기록", "관리자가 입력"), ("예측", "경기력 예측 모델"), ("실제 − 예측", "얼마나 더 들었나"), ("5단계", "큰 순서로 고르게"), ("이번 주 교육", "주 3~15개")]
    bw = (1664 - 4 * 48 - 8 * 16) / 5
    x = M
    for i, (t, s) in enumerate(steps):
        last = i == len(steps) - 1
        p.rect(x, y, bw, 140, fill=ACCENT if last else CARD, stroke=None if last else LINE, r=20)
        p.text(x + bw / 2, y + 30, t, 32, 700, "#F7F7F5" if last else INK, anchor="middle")
        p.text(x + bw / 2, y + 84, s, 24, 400, "#DCE6FA" if last else "#6B717B", anchor="middle")
        x += bw
        if not last:
            p.arrow(x + 16, y + 58)
            x += 48 + 32
    y += 200
    cols = [M, M + 470, M + 700, M + 930, M + 1160, M + 1390]
    rows = [["단계", "1", "2", "3", "4", "5"], ["한 주에 듣는 교육", "3개", "6개", "9개", "12개", "15개"], ["깜짝 퀴즈 확률", "20%", "35%", "50%", "65%", "80%"]]
    for r, row in enumerate(rows):
        if r == 0:
            p.rect(M, y - 6, 1664, 64, fill="#EEEFEC", r=8)
        for c, cell in enumerate(row):
            p.text(cols[c] + 16, y + 6, cell, 28, 700 if r == 0 else 400, INK if r == 0 else "#3A3F47")
        y += 70
        p.parts.append(f'<line x1="{M}" y1="{y - 8}" x2="{M + 1664}" y2="{y - 8}" stroke="{LINE}" stroke-width="2"/>')
    p.text(M, y + 20, "모든 단계가 같은 주제를 같은 순서로 배우고 양만 다르다. 선수에게는 단계 대신 이번 주 교육 개수만 보인다.", 24, 400, MUTED)
    out.append(("05-단계와-교육량", p))

    def two_shots(eyebrow, title, items, a, b, name):
        p = Page()
        p.text(M, 170, eyebrow, 26, 700, ACCENT)
        y = 230 + p.text(M, 230, title, 52, 700, INK, 780, lh=1.22) + 40
        numbered(p, M, y, items, 780)
        p.image(a, 1012, 140, 370, 800)
        p.image(b, 1422, 140, 370, 800)
        out.append((name, p))

    two_shots("주간 교육", "교육 하나는\n짧은 글 하나와 퀴즈 하나다",
              ["13개 주제, 모두 300개. WADA 교육 국제표준의 필수 주제와 대회 전 교육", "소제목마다 근거 문서(WADA·KADA)와 원문 링크",
               "어려운 말은 누르면 쉬운 풀이", "그날 처음 들어오면 배운 교육에서 깜짝 퀴즈, 틀린 문제부터"],
              "phone-home.png", "phone-lesson.png", "06-교육과-퀴즈")
    two_shots("질문하기", "약 이름만 넣어도\n금지인지 바로 나온다",
              ["제품명·성분명·한약재 어느 쪽으로 물어도 같은 판정", "판정은 2026 금지목록과 국내 의약품 33,073개를 규칙으로 대조",
               "설명은 AI가 교육 자료를 근거로, 평소와 경기기간 중을 나눠서", "자료에 없는 내용은 따로 표시하고, 출처를 함께 보여 준다"],
              "phone-ask.png", "phone-ask-card.png", "07-질문하기")

    p = Page()
    y = p.head("관리자", "관리자는 등록하고, 기록을 넣고, 진행을 본다")
    p.image("admin-table.png", M, y, 1040, 650)
    yy = y + 10
    for t, s in [("선수 등록", "가입 없이 등록하면 로그인 코드와 보낼 안내문이 나온다"), ("경기 기록", "기록을 넣으면 예측과 단계가 자동으로 다시 정해진다"),
                 ("진행 보기", "이번 주 진행, 퀴즈, 질문을 선수별로 본다. 휴대폰에서도 된다")]:
        p.text(M + 1096, yy, t, 36, 700, INK)
        yy += 56 + p.text(M + 1096, yy + 56, s, 28, 400, None, 568) + 40
    out.append(("08-관리자", p))

    p = Page(dark=True)
    p.text(M, 300, "시연", 96, 700, "#F2F2EE")
    numbered(p, M, 470, ["관리자: 선수 표와 단계 설정", "선수: 교육 듣고 퀴즈 풀기", "질문하기: 감기약 이름 묻기", "관리자: 방금 기록 확인"], 1200, gap=20)
    out.append(("09-시연", p))

    p = Page()
    y = p.head("데이터", "쌓인 기록은 그대로 연구 자료가 된다")
    cw5 = (1664 - 4 * 28) / 5
    for i, (t, s) in enumerate([("선수별 요약", "단계, 실제−예측, 이수, 정답률"), ("교육 이수", "무엇을 언제 들었나"), ("퀴즈 풀이", "첫 시도, 다시 풀기, 깜짝 퀴즈"),
                                ("질문과 답", "무엇을 궁금해했나"), ("경기 기록", "대회별 인상·용상·합계")]):
        x = M + i * (cw5 + 28)
        p.card(x, y, cw5, 230)
        p.text(x + 32, y + 36, t, 32, 700, INK, cw5 - 64)
        p.text(x + 32, y + 96, s, 26, 400, None, cw5 - 64)
    p.text(M, y + 300, "교육과 퀴즈마다 그때의 단계가 함께 남아,\n단계별로 이수와 정답률을 바로 비교할 수 있다.", 36, 400, "#3A3F47")
    out.append(("10-데이터", p))
    return out


# ---------------- 사용 설명서 ----------------
def manual() -> list[tuple[str, Page]]:
    out = []
    p = Page(dark=True)
    p.text(M, 330, "사용 설명서", 26, 700, DACCENT)
    p.text(M, 390, "도핑 예방 교육", 96, 700, "#F2F2EE")
    p.text(M, 530, "처음 써 보는 분을 위한 둘러보기: 관리자로 4가지, 선수로 3가지", 32, 400, DBODY)
    out.append(("01-표지", p))

    def task(eyebrow, title, steps, img, name, img_box=(1012, 150, 780, 800), tip=None):
        p = Page()
        p.text(M, 150, eyebrow, 26, 700, ACCENT)
        y = 210 + p.text(M, 210, title, 56, 700, INK, 820, lh=1.22) + 44
        y = numbered(p, M, y, steps, 820, size=30, gap=24)
        if tip:
            p.rect(M, y + 16, 820, len(wrap(tip, 26, 760)) * 26 * 1.5 + 48, fill="#EEF3FC", r=16)
            p.text(M + 30, y + 40, tip, 26, 400, "#2A3F6B", 760)
        if isinstance(img, tuple):
            p.image(img[0], 1012, 150, 370, 800)
            p.image(img[1], 1422, 150, 370, 800)
        else:
            p.image(img, *img_box)
        out.append((name, p))

    task("시작하기 전에", "데모 코드로 들어가기",
         ["주소 [데모 주소]로 들어가요.", "로그인 화면 오른쪽 '데모 코드'에서 관리자 또는 선수를 누르면 바로 들어가요.",
          "처음 들어가면 안내 카드가 나와요. 넘기거나 건너뛰면 돼요."],
         "login.png", "02-들어가기", tip="데모는 매일 새로 시작해요(가상 선수 100명). 질문하기는 실제 AI가 답해요.")
    task("관리자 · 1", "선수 등록하기",
         ["선수 관리에서 '선수 등록'을 눌러요.", "이름과 출생연도를 넣고 '등록하고 코드 받기'를 눌러요.",
          "나온 로그인 코드를 복사하거나 '선수에게 보낼 안내문'을 그대로 보내요."],
         "admin-register.png", "03-선수-등록", tip="코드는 이 창에서만 볼 수 있어요. 잃어버리면 선수 상세에서 다시 발급해요.")
    task("관리자 · 2", "경기 기록 넣기",
         ["선수 표에서 선수 이름을 눌러요.", "아래 '경기 기록' 칸에 대회 연월, 대회, 계체, 인상, 용상을 넣어요.",
          "'추가'를 누르면 예측과 단계가 자동으로 다시 정해져요."],
         "admin-records.png", "04-경기-기록", tip="예측에는 대회 기록이 3개(마지막 1개 + 이전 2개) 이상 필요해요.")
    task("관리자 · 3", "진행 보고 엑셀로 받기",
         ["선수 관리 표에서 단계, 실제−예측, 이번 주 진행을 봐요.", "선수 이름을 누르면 퀴즈 기록과 질문 내용이 나와요.",
          "표 위 '엑셀(CSV)로 받기'에서 필요한 파일을 받아요."],
         "admin-table.png", "05-진행-보기")
    task("관리자 · 4", "단계 설정 바꾸기",
         ["위쪽 메뉴에서 '단계 설정'을 눌러요.", "단계별 주당 교육 수, 깜짝 퀴즈 확률, 문항 수를 바꿔요.",
          "'저장하고 단계 다시 나누기'를 눌러요. 바꾼 개수는 다음 주(월)부터 적용돼요."],
         "admin-settings.png", "06-단계-설정")
    task("선수 · 1", "이번 주 교육 듣기",
         ["선수 코드로 들어가 '첫 교육 듣기'를 눌러요.", "짧은 글을 읽어요. 밑줄 친 말은 누르면 풀이가 나와요.",
          "아래 퀴즈 1문제를 풀면 그 교육은 완료예요. '다음 교육'으로 이어 들어요."],
         ("phone-home.png", "phone-lesson.png"), "07-교육-듣기")
    task("선수 · 2", "약 물어보기",
         ["위쪽 메뉴에서 '질문하기'를 눌러요.", "약 이름이나 규정을 적어요(예: 판콜 먹어도 돼?).",
          "답 아래 판정 카드에서 제품별 금지 여부를 봐요. 글과 다르면 판정 카드를 따라요."],
         ("phone-ask.png", "phone-ask-card.png"), "08-약-물어보기")
    task("선수 · 3", "내 학습 기록 보기",
         ["위쪽 메뉴에서 '내 학습 기록'을 눌러요.", "완료한 교육과 첫 시도 정답률을 봐요.",
          "틀린 문제는 '오답 다시 풀기'에서 다시 풀어요. 지난 질문도 여기 있어요."],
         "phone-history.png", "09-학습-기록", img_box=(1217, 150, 370, 800))

    p = Page()
    p.text(M, 150, "다음으로 볼 것", 26, 700, ACCENT)
    p.text(M, 210, "더 알아보기", 56, 700, INK)
    numbered(p, M, 330, ["관리자 메뉴 '시스템 구성': 화면, 서버, AI, 자료가 어떻게 이어지는지 한 장으로 볼 수 있어요.",
                         "관리자 메뉴 '교육 자료': 교육 300개 전부를 열어 보고 검색할 수 있어요.",
                         "선수 메뉴 '사용 설명서': 선수가 보는 안내와 처음 안내 카드를 다시 볼 수 있어요."], 1400, gap=30)
    out.append(("10-더-알아보기", p))
    return out


for folder, pages in (("ppt", ppt()), ("manual", manual())):
    d = OUT / folder
    d.mkdir(parents=True, exist_ok=True)
    for name, page in pages:
        (d / f"{name}.svg").write_text(page.svg(name), encoding="utf-8")
    print(folder, len(pages))
