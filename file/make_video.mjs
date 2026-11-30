// 사용 영상 녹화 스크립트 (file/video/*.mp4 를 만든 것)
//
// 준비: 더미 선수 데이터로 서버를 127.0.0.1:8195 에 띄운다(데모 코드 목록 /api/demo/codes 가 열려 있어야 함).
//       npm i playwright-core@1.52.0 (+ npx playwright-core install ffmpeg), 시스템 Chrome 사용.
// 실행: node file/make_video.mjs <출력폴더> admin   ·   node file/make_video.mjs <출력폴더> athlete
// 변환: ffmpeg -i <녹화.webm> -c:v libx264 -crf 26 -pix_fmt yuv420p -movflags +faststart file/video/관리자_사용영상.mp4
//
import { chromium } from "playwright-core";
const B = "http://127.0.0.1:8195", out = process.argv[2];
const codes = await (await fetch(B + "/api/demo/codes")).json();
const admin = codes.find((c) => c.role === "admin").code;
const ath = codes.filter((c) => c.role === "athlete" && c.tier === 5)[2];
const which = process.argv[3];  // admin | athlete — 영상마다 브라우저를 따로 띄움(첫 녹화에서 화면 아래가 잘리던 문제)
const browser = await chromium.launch({ executablePath: "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" });
{ // 첫 녹화는 화면 아래가 잘려 찍혀서, 버리는 녹화를 한 번 먼저 한다
  const w = await browser.newContext({ viewport: { width: 1280, height: 720 }, recordVideo: { dir: out + "/warmup", size: { width: 1280, height: 720 } } });
  const wp = await w.newPage(); await wp.goto(B + "/"); await new Promise((r) => setTimeout(r, 1200)); await w.close();
}

// 자막 막대와 마우스 표시(녹화에는 실제 커서가 찍히지 않음)
const OVERLAY = () => {
  const mk = () => {
    if (document.getElementById("__cap")) return;
    const c = document.createElement("div");
    c.id = "__cap";
    c.style.cssText = "position:fixed;left:50%;bottom:28px;transform:translateX(-50%);max-width:1100px;padding:12px 28px;border-radius:12px;background:rgba(22,25,30,.86);color:#fff;font:600 22px/1.45 'Apple SD Gothic Neo',sans-serif;z-index:99999;text-align:center;pointer-events:none;display:none";
    document.body.appendChild(c);
    const d = document.createElement("div");
    d.id = "__cur";
    d.style.cssText = "position:fixed;width:22px;height:22px;margin:-11px 0 0 -11px;border-radius:50%;background:rgba(47,91,183,.35);border:2px solid #2F5BB7;z-index:99999;pointer-events:none;left:-50px;top:-50px;transition:left .12s,top .12s";
    document.body.appendChild(d);
    window.addEventListener("mousemove", (e) => { d.style.left = e.clientX + "px"; d.style.top = e.clientY + "px"; }, true);
    window.addEventListener("mousedown", () => { d.style.background = "rgba(47,91,183,.7)"; }, true);
    window.addEventListener("mouseup", () => { d.style.background = "rgba(47,91,183,.35)"; }, true);
  };
  window.__cap = (t) => { mk(); const c = document.getElementById("__cap"); c.textContent = t; c.style.display = t ? "block" : "none"; };
  document.addEventListener("DOMContentLoaded", mk);
};

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
async function newPage() {
  const ctx = await browser.newContext({ viewport: { width: 1280, height: 720 }, recordVideo: { dir: out, size: { width: 1280, height: 720 } } });
  await ctx.grantPermissions(["clipboard-read", "clipboard-write"], { origin: B });
  await ctx.addInitScript(OVERLAY);
  const p = await ctx.newPage();
  p.on("dialog", (d) => d.accept());
  return [ctx, p];
}
const cap = async (p, t, ms = 2200) => { await p.evaluate((x) => window.__cap && window.__cap(x), t); await sleep(ms); };
const click = async (p, loc, ms = 700) => { await loc.scrollIntoViewIfNeeded(); await loc.hover(); await sleep(350); await loc.click(); await sleep(ms); };
const type = async (p, loc, text) => { await loc.click(); await loc.pressSequentially(text, { delay: 90 }); await sleep(300); };
const scroll = async (p, dy, steps = 8) => { for (let i = 0; i < steps; i++) { await p.mouse.wheel(0, dy / steps); await sleep(70); } await sleep(500); };

// ---------- 관리자 ----------
let ctx, p;
if (which === "admin") {
[ctx, p] = await newPage();
await p.goto(B + "/"); await sleep(800);
await cap(p, "도핑 예방 교육 — 관리자 사용 영상", 2600);
await cap(p, "1. 관리자 로그인 코드 입력", 600);
await type(p, p.locator("#code"), admin);
await click(p, p.getByRole("button", { name: /로그인/ }).first(), 1500);
await cap(p, "최초 접속 시 관리자 안내 화면 표시", 1800);
for (let i = 0; i < 2; i++) await click(p, p.getByRole("button", { name: "다음", exact: true }), 900);
await click(p, p.locator(".dialog .onboarding-skip"), 900);
await cap(p, "2. 선수 관리: 단계·실제−예측·이번 주 진행 현황 확인", 1200);
await click(p, p.getByRole("button", { name: "숨기기" }), 600);
await scroll(p, 300); await sleep(1500); await scroll(p, -300);
await cap(p, "3. 선수 등록: 이름·출생연도 입력", 600);
await click(p, p.getByRole("button", { name: "선수 등록" }).first(), 600);
await type(p, p.locator("#name"), "홍길동");
await type(p, p.locator("#birth"), "2004");
await click(p, p.getByRole("button", { name: "등록하고 코드 받기" }), 1200);
await cap(p, "로그인 코드와 선수에게 보낼 안내문이 함께 발급됨", 2400);
await click(p, p.getByRole("button", { name: "안내문 복사" }), 900);
await click(p, p.locator(".dialog .btn").last(), 900);
await cap(p, "4. 선수 상세: 경기 기록과 예측 결과 확인", 600);
await click(p, p.locator(".athlete-table tbody a").nth(1), 1500);
await sleep(1200);
await scroll(p, 520); await sleep(600);
await cap(p, "5. 경기 기록 입력: 대회 연월·계체·인상·용상", 600);
const form = p.locator("form.record-add");
await type(p, form.locator("input").nth(0), "2026-10");
await type(p, form.locator("input").nth(1), "88.4");
await type(p, form.locator("input").nth(2), "150");
await type(p, form.locator("input").nth(3), "186");
await click(p, form.getByRole("button", { name: /추가/ }), 1500);
await scroll(p, -800); await sleep(300);
await cap(p, "기록 추가 즉시 예측과 전체 선수의 단계가 다시 정해짐", 2800);
await cap(p, "6. 단계 설정: 단계별 주당 교육 수·깜짝 퀴즈 확률", 600);
await click(p, p.getByRole("link", { name: "단계 설정" }), 1500);
await sleep(1800);
await cap(p, "7. 자료 내려받기: 엑셀(CSV) 5종", 600);
await click(p, p.getByRole("link", { name: "선수 관리" }), 1200);
await p.locator(".export-menu a").first().hover(); await sleep(900);
await p.locator(".export-menu a").nth(2).hover(); await sleep(900);
await cap(p, "관리자 사용 영상 끝", 1800);
const v1 = p.video(); await ctx.close(); console.log("admin", await v1.path());
}

// ---------- 선수 ----------
if (which === "athlete") {
[ctx, p] = await newPage();
await p.goto(B + "/"); await sleep(800);
await cap(p, "도핑 예방 교육 — 선수 사용 영상", 2600);
await cap(p, "1. 관리자에게 받은 로그인 코드 입력", 600);
await type(p, p.locator("#code"), ath.code);
await click(p, p.getByRole("button", { name: /로그인/ }).first(), 1500);
await cap(p, "최초 접속 시 사용 안내 4장 표시", 1800);
for (let i = 0; i < 3; i++) await click(p, p.getByRole("button", { name: "다음", exact: true }), 1100);
await cap(p, "2. 이번 주 교육 시작", 900);
await click(p, p.getByRole("button", { name: /첫 교육 시작하기/ }), 1500);
await cap(p, "교육 설명문 확인 — 밑줄 표시 용어는 클릭 시 풀이", 1200);
const term = p.locator(".term-btn").first();
if (await term.count()) { await click(p, term, 1800); await p.mouse.click(30, 300); await sleep(400); }
await scroll(p, 700); await sleep(900); await scroll(p, 900);
const quiz = p.locator("section.card").last();
await quiz.scrollIntoViewIfNeeded(); await sleep(600);
await cap(p, "3. 객관식 퀴즈 1문항 풀이 → 교육 완료", 900);
await click(p, quiz.locator("button").nth(1), 2600);
await cap(p, "4. 질문하기: 약 이름을 입력하면 금지 여부 판정", 600);
await click(p, p.getByRole("link", { name: "질문하기" }), 1200);
await type(p, p.locator("input[aria-label=질문]"), "판콜 먹어도 돼?");
await p.keyboard.press("Enter");
await cap(p, "AI가 교육 자료를 근거로 답변 작성 중", 600);
await p.waitForSelector(".answer-block", { timeout: 60000 }); await sleep(1500);
await cap(p, "답변: 제품별 판정, 평소·경기기간 중 구분", 1200);
await scroll(p, 360); await sleep(1400);
await p.evaluate(() => document.querySelector(".drug-cards")?.scrollIntoView({ behavior: "smooth", block: "start" })); await sleep(900);
await cap(p, "판정 카드: 2026 금지목록 규칙으로 판정한 결과(제품별)", 2600);
await scroll(p, 500); await sleep(1400);
await p.evaluate(() => document.querySelector(".chip-source")?.scrollIntoView({ behavior: "smooth", block: "center" })); await sleep(900);
await cap(p, "답에 쓴 교육과 근거 문서(출처) 표시", 2200);
await cap(p, "5. 내 학습 기록: 완료 교육·첫 시도 정답률·오답 다시 풀기", 600);
await click(p, p.getByRole("link", { name: "내 학습 기록" }), 1500);
await sleep(1200); await scroll(p, 600); await sleep(1500);
await cap(p, "선수 사용 영상 끝", 1800);
const v2 = p.video(); await ctx.close(); console.log("athlete", await v2.path());
}
await browser.close();
