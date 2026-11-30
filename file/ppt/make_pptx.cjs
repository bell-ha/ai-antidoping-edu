// 학회 발표 슬라이드(file/ppt/content.json)를 편집 가능한 PowerPoint로 만든다. 시연 영상 장에는 file/video 의 mp4를 넣는다.
//
// 준비: npm i pptxgenjs@3.12.0, ffmpeg(화면 캡처 자르기)
// 실행: NODE_PATH=<pptxgenjs 가 있는 node_modules> node file/ppt/make_pptx.cjs
// 결과: file/ppt/학회_발표.pptx
//
// 격자(1920×1080 기준 px, PowerPoint에서 1px = 0.5pt): 왼쪽 128 · 오른쪽 1792 · 제목 아래 선 154 · 본문 210~968.
// 장 번호는 x128, 제목 글자는 번호가 있든 없든 x256(번호 없는 장은 x128)에서 시작해 장을 넘길 때 흔들리지 않게.
// 글자 크기는 세 가지: 제목 28pt · 본문 22pt · 출처·참고문헌·쪽 번호 16pt. 강조색(남색)은 장 번호에만.
// 표는 논문 표처럼 머리글 아래 선과 맨 아래 선만. 캡처는 글 반대편 가장자리에 맞추고 위쪽은 본문 시작선에 맞춤.
const pptxgen = require("pptxgenjs");
const { execFileSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const ROOT = path.resolve(__dirname, "..", "..");
const IMG = path.join(ROOT, "file", "img");
const OUT = path.join(__dirname, "학회_발표.pptx");
const D = JSON.parse(fs.readFileSync(path.join(__dirname, "content.json"), "utf8"));
const TMP = fs.mkdtempSync(path.join(os.tmpdir(), "conf-"));

const W = 1920, H = 1080, M = 128, R = W - M, CW = R - M, TOP = 210, BOT = 968;
const T = 56, B = 44, S = 32;
const FONT = "맑은 고딕";
const C = { ink: "111111", body: "333333", accent: "1F3A68", rule: "CFCFCF", frame: "BDBDBD" };
const i = (px) => px / 144;
const pt = (px) => px / 2;
const VIDEO = { 관리자: "관리자_사용영상.mp4", 선수: "선수_사용영상.mp4" };

const charW = (c, s) => (/[가-힣ㄱ-ㆎ]/.test(c) ? s * 0.98 : c === " " ? s * 0.3 : /\d/.test(c) ? s * 0.6 : /[a-z]/.test(c) ? s * 0.58 : /[A-Z]/.test(c) ? s * 0.68 : s * 0.45);
const width = (t, s) => [...t].reduce((a, c) => a + charW(c, s), 0);
function wrap(t, s, maxw) { // 띄어쓰기 단위, 긴 덩어리(주소)는 글자 단위로
  const out = [];
  for (const para of t.split("\n")) {
    let cur = "";
    for (const w of para.split(" ")) {
      const trial = (cur + " " + w).trim();
      if (width(trial, s) <= maxw || !cur) cur = trial; else { out.push(cur); cur = w; }
      while (width(cur, s) > maxw) { let k = cur.length; while (width(cur.slice(0, k), s) > maxw) k--; out.push(cur.slice(0, k)); cur = cur.slice(k); }
    }
    out.push(cur);
  }
  return out;
}

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE";
pres.title = D.slides[0].title;
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };
pres.defineSlideMaster({ title: "표지", background: { color: "FFFFFF" } });
pres.defineSlideMaster({
  title: "본문", background: { color: "FFFFFF" },
  slideNumber: { x: i(R - 100), y: i(H - 76), w: i(100), h: i(40), fontFace: FONT, fontSize: pt(S), color: C.body, align: "right" },
});

const text = (s, t, x, y, w, h, o = {}) =>
  s.addText(t, { x: i(x), y: i(y), w: i(w), h: i(h), margin: 0, valign: "top", align: "left", fontFace: FONT, fontSize: pt(B), color: C.ink,
    lineSpacingMultiple: 1.2, isTextBox: true, lang: "ko-KR", ...o });
const hline = (s, x1, y, x2, color = C.ink, w = 1) => s.addShape("line", { x: i(x1), y: i(y), w: i(x2 - x1), h: 0, line: { color, width: w } });
const arrowD = (s, x, y, h) => s.addShape("line", { x: i(x), y: i(y), w: 0, h: i(h), line: { color: C.ink, width: 1.5, endArrowType: "triangle" } });
const note = (s, t, y) => text(s, t, M, y, CW, 60, { color: C.ink }); // 본문 크기 한 줄 보충
const source = (s, t, y) => text(s, t, M, y, CW, 44, { fontSize: pt(S), color: C.body });

const pngSize = (f) => { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };
let nImg = 0;
// align: "right"(오른쪽 끝에 맞춤) · "left" · "center"
function picture(s, name, crop, x, y, w, h, align = "right") {
  let file = path.join(IMG, name);
  let [iw, ih] = pngSize(file);
  if (crop) {
    const [sx, sy, sw, sh] = crop;
    const out = path.join(TMP, `c${++nImg}.png`);
    execFileSync("ffmpeg", ["-v", "error", "-y", "-i", file, "-vf", `crop=${sw}:${sh}:${sx}:${sy}`, out]);
    file = out; iw = sw; ih = sh;
  }
  const k = Math.min(w / iw, h / ih), dw = iw * k, dh = ih * k;
  const dx = align === "left" ? x : align === "center" ? x + (w - dw) / 2 : x + w - dw;
  s.addImage({ path: file, x: i(dx), y: i(y), w: i(dw), h: i(dh), altText: name });
  s.addShape("rect", { x: i(dx), y: i(y), w: i(dw), h: i(dh), fill: { type: "none" }, line: { color: C.frame, width: 0.75 } });
  return [dx, y, dw, dh];
}

function titleBar(s, no, title) {
  if (no) text(s, no, M, 64, 128, 80, { fontSize: pt(T), bold: true, color: C.accent });
  text(s, title, no ? 256 : M, 64, R - (no ? 256 : M), 80, { fontSize: pt(T), bold: true });
  hline(s, M, 154, R, C.ink, 1);
}

// 논문 표: 머리글 아래 선, 맨 아래 선. cols = 열 너비, center = 가운데 정렬할 열 번호
function table(s, x, y, cols, header, rows, rh = 100, center = []) {
  const tw = cols.reduce((a, b) => a + b, 0);
  [header, ...rows].forEach((row, r) => {
    let cx = x;
    row.forEach((cell, c) => {
      const bold = r === 0 || c === 0;
      text(s, cell, cx + 12, y, cols[c] - 24, rh, { valign: "middle", bold, align: center.includes(c) ? "center" : "left" });
      cx += cols[c];
    });
    y += rh;
    if (r === 0 || r === rows.length) hline(s, x, y, x + tw, C.ink, 1);
  });
  return y;
}

function bullets(s, items, x, y, w, h) {
  text(s, items.map((p, k) => ({ text: p, options: { bullet: { indent: 18 }, breakLine: k < items.length - 1, paraSpaceAfter: 18 } })),
    x, y, w, h, { lineSpacingMultiple: 1.25 });
}

const section = (sl) => (sl.type === "cover" || sl.type === "toc" || sl.type === "summary" ? "표지·요약"
  : !sl.no ? "참고문헌" : sl.no.startsWith("5") ? "개발 결과" : sl.no.startsWith("6") ? "시연 영상" : sl.no.startsWith("7") ? "결론" : "연구 개요");
let cur = null;
for (const sl of D.slides) {
  const sec = section(sl);
  if (sec !== cur) { pres.addSection({ title: sec }); cur = sec; }
  const s = pres.addSlide({ masterName: sl.type === "cover" ? "표지" : "본문", sectionTitle: sec });
  const t = sl.type;
  if (t === "cover") {
    const n = wrap(sl.title, 76, CW).length, h = n * 76 * 1.25;
    text(s, sl.title, M, 300, CW, h + 20, { fontSize: pt(76), bold: true, lineSpacingMultiple: 1.1 });
    text(s, sl.subtitle, M, 300 + h + 30, CW, 70, { color: C.body });
    hline(s, M, 300 + h + 140, R, C.ink, 1);
    continue;
  }
  titleBar(s, sl.no || "", sl.title);

  if (t === "toc") {
    const rh = 96;
    sl.items.forEach(([no, name], k) => {
      const y = TOP + k * rh;
      text(s, no, M, y, 100, rh, { valign: "middle", bold: true, color: C.accent });
      text(s, name, 256, y, CW - 128, rh, { valign: "middle", bold: true });
    });
  } else if (t === "summary") {
    const rh = (BOT - TOP) / sl.rows.length;
    sl.rows.forEach(([a, b], k) => {
      const y = TOP + k * rh;
      text(s, a, M, y, 300, rh, { valign: "middle", bold: true });
      text(s, b, M + 330, y, CW - 330, rh, { valign: "middle" });
      if (k < sl.rows.length - 1) hline(s, M, y + rh, R, C.rule, 0.75);
    });
  } else if (t === "grid") {
    const cw = (CW - 96) / 2, rh = (BOT - TOP) / 2;
    sl.groups.forEach((g, k) => {
      const x = M + (k % 2) * (cw + 96), y = TOP + Math.floor(k / 2) * rh;
      text(s, g.head, x, y, cw, 70, { bold: true });
      hline(s, x, y + 80, x + cw, C.ink, 1);
      text(s, g.text, x, y + 108, cw, 140, { lineSpacingMultiple: 1.3 });
      if (g.cite) text(s, g.cite, x, y + 250, cw, 44, { fontSize: pt(S), color: C.body });
    });
  } else if (t === "table") {
    let y = TOP;
    if (sl.lead) { text(s, sl.lead, M, y, CW, 60, { bold: true }); y += 100; }
    const cols = sl.cols || sl.header.map(() => CW / sl.header.length);
    y = table(s, M, y, cols, sl.header, sl.rows, sl.rh || 100, sl.center || []);
    if (sl.note) note(s, sl.note, Math.min(y + 48, BOT - 60));
  } else if (t === "flowv") {
    const lw = 640, rh = 96, n = sl.rows.length + 1, boxH = rh * n;
    const sh = (boxH - B) / (sl.steps.length - 1);
    sl.steps.forEach((st, k) => {
      const y = TOP + k * sh;
      text(s, st, M, y - 6, lw, 60, { bold: (sl.bold || []).includes(k) });
      if (k < sl.steps.length - 1) arrowD(s, M + 22, y + B + 6, sh - B - 18);
    });
    const x = M + lw + 96, tw = R - x;
    table(s, x, TOP - 24, (sl.cols || [0.34, 0.33, 0.33]).map((r) => tw * r), sl.header, sl.rows, rh, [1, 2]);
    if (sl.note) note(s, sl.note, TOP - 24 + boxH + 56);
  } else if (t === "shot") { // 글 왼쪽, 캡처 오른쪽 끝
    const lw = sl.lw || 600;
    bullets(s, sl.points, M, TOP, lw, BOT - TOP - (sl.source ? 60 : 0));
    picture(s, sl.image[0], sl.image[1], M + lw + 72, TOP, R - (M + lw + 72), BOT - TOP - (sl.source ? 70 : 0));
    if (sl.source) source(s, sl.source, BOT - 40);
  } else if (t === "shotL") { // 캡처 왼쪽, 숫자 목록 오른쪽
    const rw = sl.rw || 420;
    const [dx, , dw] = picture(s, sl.image[0], sl.image[1], M, TOP, CW - rw - 72, BOT - TOP, "left");
    const x = dx + dw + 72;
    text(s, sl.list.map((p, k) => ({ text: p, options: { breakLine: k < sl.list.length - 1, paraSpaceAfter: 18, bold: k === sl.list.length - 1 } })),
      x, TOP, R - x, BOT - TOP, { lineSpacingMultiple: 1.3 });
  } else if (t === "drug") { // 설명 캡처 + 역할 두 줄 | 판정 카드 캡처, 아래 자료 출처
    text(s, sl.caption, M, TOP, CW, 60);
    const y = TOP + 96, cw = (CW - 72) / 2, x2 = M + cw + 72;
    text(s, sl.left.label, M, y, cw, 56, { bold: true });
    const [, , , lh] = picture(s, sl.left.image[0], sl.left.image[1], M, y + 70, cw, 300, "left");
    bullets(s, sl.left.points, M, y + 70 + lh + 40, cw, 200);
    text(s, sl.right.label, x2, y, cw, 56, { bold: true });
    picture(s, sl.right.image[0], sl.right.image[1], x2, y + 70, cw, BOT - 70 - (y + 70), "left");
    source(s, sl.source, BOT - 40);
  } else if (t === "video") {
    const vh = BOT - TOP, vw = (vh * 16) / 9, x = M + (CW - vw) / 2;
    const who = sl.title.includes("관리자") ? "관리자" : "선수";
    const poster = "data:image/png;base64," + fs.readFileSync(path.join(IMG, sl.poster)).toString("base64");
    s.addMedia({ type: "video", path: path.join(ROOT, "file", "video", VIDEO[who]), cover: poster, x: i(x), y: i(TOP), w: i(vw), h: i(vh) });
    s.addShape("rect", { x: i(x), y: i(TOP), w: i(vw), h: i(vh), fill: { type: "none" }, line: { color: C.frame, width: 0.75 } });
  } else if (t === "refs") { // 내어쓰기, 주소는 앞에서 줄을 바꿈
    let y = TOP - 16;
    for (const r of sl.items) {
      const parts = r.split(/ (?=https?:\/\/)/);
      const ls = wrap(parts[0], S, CW - 48);
      if (parts[1]) ls.push(...wrap(parts[1], S, CW - 48));
      ls.forEach((ln, k) => text(s, ln, k ? M + 48 : M, y + k * 44, CW - (k ? 48 : 0) + 40, 44, { fontSize: pt(S) }));
      y += ls.length * 44 + 26;
    }
  }
}

pres.writeFile({ fileName: OUT }).then(() => {
  fs.rmSync(TMP, { recursive: true, force: true });
  console.log(path.relative(ROOT, OUT), (fs.statSync(OUT).size / 1e6).toFixed(1) + "MB", D.slides.length + "장");
});
