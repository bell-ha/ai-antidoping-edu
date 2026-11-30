// 사용 영상 녹화 스크립트 (file/video/*.mp4 를 만든 것)
//
// 준비: 더미 선수 데이터로 서버를 127.0.0.1:8195 에 띄운다(DEMO_MODE=1, 데모 코드 목록 /api/demo/codes).
//       npm i playwright-core@1.52.0 (+ npx playwright-core install ffmpeg), 시스템 Chrome, libass 들어간 ffmpeg.
// 실행: node file/make_video.mjs <작업폴더> admin   file/video/관리자_사용영상.mp4
//       node file/make_video.mjs <작업폴더> athlete file/video/선수_사용영상.mp4
// 화면은 1600×810으로 녹화하고, 아래에 90px 자막 띠를 붙여 1600×900(16:9)으로 만든다(자막이 화면을 가리지 않게).
import { chromium } from "playwright-core";
import { execFileSync } from "child_process";
import fs from "fs";

const [out, which, mp4] = process.argv.slice(2);
const B = "http://127.0.0.1:8195", VW = 1600, VH = 810, BAND = 90;
const codes = await (await fetch(B + "/api/demo/codes")).json();
const admin = codes.find((c) => c.role === "admin").code;
const ath = codes.filter((c) => c.role === "athlete" && c.tier === 5)[2];
fs.mkdirSync(out, { recursive: true });

const browser = await chromium.launch({ executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" });
{ // 첫 녹화는 화면 아래가 잘려 찍혀서, 버리는 녹화를 한 번 먼저 한다
  const w = await browser.newContext({ viewport: { width: VW, height: VH }, recordVideo: { dir: out + "/warmup", size: { width: VW, height: VH } } });
  const wp = await w.newPage(); await wp.goto(B + "/"); await new Promise((r) => setTimeout(r, 1200)); await w.close();
}

// 마우스 표시(녹화에는 실제 커서가 찍히지 않음)
const CURSOR = () => {
  const mk = () => {
    if (document.getElementById("__cur")) return;
    const d = document.createElement("div");
    d.id = "__cur";
    d.style.cssText = "position:fixed;width:24px;height:24px;margin:-12px 0 0 -12px;border-radius:50%;background:rgba(47,91,183,.35);border:2px solid #2F5BB7;z-index:99999;pointer-events:none;left:-50px;top:-50px;transition:left .12s,top .12s";
    document.body.appendChild(d);
    window.addEventListener("mousemove", (e) => { d.style.left = e.clientX + "px"; d.style.top = e.clientY + "px"; }, true);
    window.addEventListener("mousedown", () => { d.style.background = "rgba(47,91,183,.7)"; }, true);
    window.addEventListener("mouseup", () => { d.style.background = "rgba(47,91,183,.35)"; }, true);
  };
  document.addEventListener("DOMContentLoaded", mk);
};

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const ctx = await browser.newContext({ viewport: { width: VW, height: VH }, recordVideo: { dir: out, size: { width: VW, height: VH } } });
await ctx.grantPermissions(["clipboard-read", "clipboard-write"], { origin: B });
await ctx.addInitScript(CURSOR);
const t0 = Date.now(); // 녹화는 페이지를 만들 때 시작한다
const p = await ctx.newPage();
p.on("dialog", (d) => d.accept());

const caps = []; // [시작ms, 글]
const cap = async (t, ms = 0) => { caps.push([Date.now() - t0, t]); await sleep(ms); };
const click = async (loc, ms = 700) => { await loc.scrollIntoViewIfNeeded(); await loc.hover(); await sleep(400); await loc.click(); await sleep(ms); };
const type = async (loc, text) => { await loc.click(); await loc.pressSequentially(text, { delay: 90 }); await sleep(300); };
const wheel = async (dy, steps = 10) => { for (let i = 0; i < steps; i++) { await p.mouse.wheel(0, dy / steps); await sleep(60); } await sleep(400); };
// 요소를 화면 위(start)·가운데(center)로 부드럽게 옮기고 잠시 멈춘다(안쪽 스크롤 영역도 함께 움직임)
const show = async (sel, block = "start", ms = 1200) => {
  await p.evaluate(([s, b]) => { const el = document.querySelector(s); if (!el) return; el.style.scrollMarginTop = "96px"; el.scrollIntoView({ behavior: "smooth", block: b }); }, [sel, block]);
  await sleep(ms);
};

if (which === "admin") {
  await cap("관리자 사용 영상");
  await p.goto(B + "/"); await sleep(2600);
  await cap("1. 관리자 로그인 코드 입력 후 로그인", 300);
  await type(p.locator("#code"), admin);
  await click(p.getByRole("button", { name: /로그인/ }).first(), 1500);
  await cap("최초 접속 시 관리자 안내 화면 표시", 1500);
  for (let i = 0; i < 2; i++) await click(p.getByRole("button", { name: "다음", exact: true }), 1000);
  await click(p.locator(".dialog .onboarding-skip"), 900);
  await cap("2. 선수 관리: 단계, 실제−예측, 이번 주 진행, 이수·퀴즈·질의 현황", 300);
  await click(p.getByRole("button", { name: "숨기기" }), 800);
  await wheel(420); await sleep(2200); await wheel(-420); await sleep(400);
  await cap("3. 선수 등록: 이름 및 출생연도 입력", 300);
  await click(p.getByRole("button", { name: "선수 등록" }).first(), 700);
  await type(p.locator("#name"), "홍길동");
  await type(p.locator("#birth"), "2004");
  await click(p.getByRole("button", { name: "등록하고 코드 받기" }), 900);
  await cap("로그인 코드와 선수 전달용 안내문 발급", 2600);
  await click(p.getByRole("button", { name: "안내문 복사" }), 1000);
  await click(p.locator(".dialog .btn").last(), 900);
  await cap("4. 선수 상세: 경기 기록 및 예측 결과 확인", 300);
  await click(p.locator(".athlete-table tbody a").nth(1), 2600);
  await cap("5. 경기 기록 입력: 대회 연월, 계체, 인상, 용상", 300);
  await show("form.record-add", "center", 1200);
  const form = p.locator("form.record-add");
  await type(form.locator("input").nth(0), "2026-10");
  await type(form.locator("input").nth(1), "88.4");
  await type(form.locator("input").nth(2), "150");
  await type(form.locator("input").nth(3), "186");
  await click(form.getByRole("button", { name: /추가/ }), 1500);
  await cap("기록 추가 시 예측 및 전체 선수 단계 자동 재산정", 300);
  await p.evaluate(() => window.scrollTo({ top: 0, behavior: "smooth" })); await sleep(3000);
  await cap("6. 단계 설정: 단계별 주당 교육 수, 깜짝 퀴즈 확률, 문항 수", 300);
  await click(p.getByRole("link", { name: "단계 설정" }), 3600);
  await cap("7. 자료 내려받기: 엑셀(CSV) 5종", 300);
  await click(p.getByRole("link", { name: "선수 관리" }), 1200);
  await show(".export-menu", "center", 600);
  for (let i = 0; i < 5; i++) { await p.locator(".export-menu a").nth(i).hover(); await sleep(600); }
  await cap("", 300);
  await sleep(1200);
}

if (which === "athlete") {
  await cap("선수 사용 영상");
  await p.goto(B + "/"); await sleep(2600);
  await cap("1. 관리자에게 받은 로그인 코드 입력 후 로그인", 300);
  await type(p.locator("#code"), ath.code);
  await click(p.getByRole("button", { name: /로그인/ }).first(), 1500);
  await cap("최초 접속 시 사용 안내 4장 표시", 1500);
  for (let i = 0; i < 3; i++) await click(p.getByRole("button", { name: "다음", exact: true }), 1200);
  await cap("2. 이번 주 교육 수강", 300);
  await click(p.getByRole("button", { name: /첫 교육 시작하기/ }), 2000);
  await cap("교육 설명문 확인(밑줄 표시 용어는 클릭 시 풀이 표시)", 600);
  const term = p.locator(".term-btn").first();
  if (await term.count()) { await click(term, 2400); await p.mouse.click(40, 400); await sleep(500); }
  for (let i = 0; i < 3; i++) { await wheel(420); await sleep(1300); }
  await cap("3. 객관식 퀴즈 1문항 풀이", 300);
  const quiz = p.locator("section.card").last();
  await show("section.card:last-of-type", "center", 300);
  await quiz.scrollIntoViewIfNeeded(); await sleep(1600);
  await click(quiz.locator("button").nth(1), 600);
  await cap("정답 여부와 해설 표시, 교육 완료 처리", 300);
  await quiz.scrollIntoViewIfNeeded(); await wheel(200, 4); await sleep(2800);
  await cap("4. 질문하기: 약 이름 또는 규정 관련 질문 입력", 300);
  await click(p.getByRole("link", { name: "질문하기" }), 1400);
  await type(p.locator("input[aria-label=질문]"), "판콜 먹어도 돼?");
  await p.keyboard.press("Enter");
  await cap("교육 자료를 근거로 AI 답변 작성", 300);
  await p.waitForSelector(".answer-block", { timeout: 90000 }); await sleep(500);
  await cap("답변: 제품별 판정, 평소·경기기간 중 구분", 300);
  await show(".answer-block", "start", 5200);
  await cap("판정 카드: 2026 금지목록 규칙에 따른 제품·성분별 금지 여부", 300);
  await show(".drug-cards", "start", 5200);
  await cap("답변에 사용한 교육 및 근거 문서(출처)", 300);
  await show(".chip-source", "center", 3400);
  await cap("5. 내 학습 기록: 완료 교육, 첫 시도 정답률, 오답 다시 풀기, 지난 질문", 300);
  await click(p.getByRole("link", { name: "내 학습 기록" }), 3200);
  await wheel(500); await sleep(2600);
  await cap("", 300);
  await sleep(1200);
}

const src = await p.video().path();
const total = Date.now() - t0;
await ctx.close(); await browser.close();

// 자막(ASS): 아래 띠 가운데
const ts = (ms) => { const s = ms / 1000; return `${Math.floor(s / 3600)}:${String(Math.floor(s / 60) % 60).padStart(2, "0")}:${(s % 60).toFixed(2).padStart(5, "0")}`; };
const events = caps.map(([t, s], i) => [t, i + 1 < caps.length ? caps[i + 1][0] : total, s]).filter(([, , s]) => s);
const ass = `[Script Info]
ScriptType: v4.00+
PlayResX: ${VW}
PlayResY: ${VH + BAND}

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Apple SD Gothic Neo,32,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,1,0,0,0,100,100,0,0,1,0,0,2,40,40,${Math.round(BAND / 2 - 18)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
${events.map(([a, b, s]) => `Dialogue: 0,${ts(a)},${ts(b)},Cap,,0,0,0,,${s}`).join("\n")}
`;
fs.writeFileSync(`${out}/${which}.ass`, ass);
execFileSync("ffmpeg", ["-v", "error", "-y", "-i", src, "-vf", `pad=${VW}:${VH + BAND}:0:0:0x16191E,subtitles=${out}/${which}.ass`,
  "-c:v", "libx264", "-crf", "24", "-preset", "slow", "-pix_fmt", "yuv420p", "-movflags", "+faststart", "-an", mp4]);
console.log(which, (total / 1000).toFixed(1) + "s", mp4);
