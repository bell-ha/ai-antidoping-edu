// 사용 설명서(file/manual 과 같은 내용·디자인)를 편집 가능한 PowerPoint 파일로 만든다. 마지막 장에 사용 영상 두 편을 넣는다.
//
// 준비: npm i pptxgenjs@3.12.0, ffmpeg(화면 캡처 잘라내기)
// 실행: NODE_PATH=<pptxgenjs 가 있는 node_modules> node file/make_pptx.cjs
// 결과: file/도핑_예방_교육_사용_설명서.pptx
//
// 좌표는 make_svg.py 와 같은 1920×1080 픽셀로 적고 인치(÷144)·포인트(×0.5)로 바꾼다.
const pptxgen = require("pptxgenjs");
const { execFileSync } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

const ROOT = path.resolve(__dirname, "..");
const IMG = path.join(__dirname, "img");
const OUTFILE = path.join(__dirname, "도핑_예방_교육_사용_설명서.pptx");
const D = JSON.parse(execFileSync("python3", [path.join(__dirname, "make_svg.py"), "--json"]).toString());
const TMP = fs.mkdtempSync(path.join(os.tmpdir(), "pptx-"));

const W = 1920, M = 128, TOP = 252, BOT = 968;
const FONT = "맑은 고딕";
const C = { ink: "111111", body: "333333", muted: "6B6B6B", accent: "1F3A68", rule: "CFCFCF", frame: "BDBDBD" };
const i = (px) => px / 144;   // 픽셀 → 인치
const pt = (px) => px / 2;    // 픽셀 → 포인트

// make_svg.py 의 글자 폭 추정과 같게(참고 문구 줄 수 계산용)
const charW = (c, s) => (/[가-힣ㄱ-ㆎ]/.test(c) ? s * 0.98 : c === " " ? s * 0.3 : /\d/.test(c) ? s * 0.6 : /[a-z]/.test(c) ? s * 0.58 : /[A-Z]/.test(c) ? s * 0.68 : s * 0.45);
const lines = (t, s, maxw) => {
  let n = 0;
  for (const para of t.split("\n")) {
    let cur = "";
    for (const w of para.split(" ")) {
      const trial = (cur + " " + w).trim();
      if ([...trial].reduce((a, c) => a + charW(c, s), 0) <= maxw || !cur) cur = trial; else { n++; cur = w; }
    }
    n++;
  }
  return n;
};

// 화면 캡처: crop 이 있으면 잘라서 임시 파일로
const pngSize = (f) => { const b = fs.readFileSync(f); return [b.readUInt32BE(16), b.readUInt32BE(20)]; };
let nImg = 0;
function picture(slide, name, crop, x, y, w, h) {
  let file = path.join(IMG, name);
  let [iw, ih] = pngSize(file);
  if (crop) {
    const [sx, sy, sw, sh] = crop;
    const out = path.join(TMP, `crop${++nImg}.png`);
    execFileSync("ffmpeg", ["-v", "error", "-y", "-i", file, "-vf", `crop=${sw}:${sh}:${sx}:${sy}`, out]);
    file = out; iw = sw; ih = sh;
  }
  const s = Math.min(w / iw, h / ih);
  const dw = iw * s, dh = ih * s, dx = x + (w - dw) / 2;
  slide.addImage({ path: file, x: i(dx), y: i(y), w: i(dw), h: i(dh), altText: name });
  slide.addShape("rect", { x: i(dx), y: i(y), w: i(dw), h: i(dh), fill: { type: "none" }, line: { color: C.frame, width: 0.75 } });
  return [dx, y, dw, dh];
}
const hline = (slide, x1, y, x2, color = C.rule, wpt = 0.75) =>
  slide.addShape("line", { x: i(x1), y: i(y), w: i(x2 - x1), h: 0, line: { color, width: wpt } });
const text = (slide, t, x, y, w, h, o = {}) =>
  slide.addText(t, { x: i(x), y: i(y), w: i(w), h: i(h), margin: 0, valign: "top", fontFace: FONT, color: C.body,
    lineSpacingMultiple: 1.2, isTextBox: true, lang: "ko-KR", ...o }); // ko-KR: 한글을 낱말 단위로 줄바꿈

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13.333 × 7.5 in = 1920 × 1080 px
pres.title = "도핑 예방 교육 플랫폼 사용 설명서";
pres.theme = { headFontFace: FONT, bodyFontFace: FONT };

pres.defineSlideMaster({ title: "표지", background: { color: "FFFFFF" } });
pres.defineSlideMaster({
  title: "본문", background: { color: "FFFFFF" },
  objects: [
    { line: { x: i(M), y: i(168), w: i(W - 2 * M), h: 0, line: { color: C.ink, width: 1 } } },
    { placeholder: { options: { name: "title", type: "title", x: i(M), y: i(80), w: i(W - 2 * M), h: i(72), margin: 0, valign: "middle", align: "left",
      fontFace: FONT, fontSize: pt(40), bold: true, color: C.ink }, text: "" } },
  ],
  slideNumber: { x: i(W - M - 100), y: i(1080 - 72), w: i(100), h: i(30), fontFace: FONT, fontSize: pt(20), color: C.muted, align: "right" },
});
const title = (slide, no, t) => slide.addText(no ? [{ text: no + "   ", options: { color: C.accent } }, { text: t }] : t, { placeholder: "title", lang: "ko-KR" });

// 1. 표지
pres.addSection({ title: "표지·목차" });
{
  const s = pres.addSlide({ masterName: "표지", sectionTitle: "표지·목차" });
  const [t1, t2, t3] = D.cover;
  text(s, t1, M, 372, W - 2 * M, 110, { fontSize: pt(76), bold: true, color: C.ink, lineSpacingMultiple: 1 });
  text(s, t2, M, 488, W - 2 * M, 70, { fontSize: pt(44), color: C.body, lineSpacingMultiple: 1 });
  hline(s, M, 600, W - M, C.ink, 1);
  text(s, t3, M, 630, W - 2 * M, 50, { fontSize: pt(28), color: C.muted });
}

// 2. 목차
{
  const s = pres.addSlide({ masterName: "본문", sectionTitle: "표지·목차" });
  title(s, "", "목차");
  const cw = (W - 2 * M - 160) / 2;
  D.toc.forEach((groups, col) => {
    const x = M + col * (cw + 160);
    let y = TOP + 8;
    for (const [no, t, pg, subs] of groups) {
      text(s, [{ text: no, options: { color: C.accent } }, { text: "   " + t, options: { color: C.ink } }], x, y, cw - 80, 48, { fontSize: pt(32), bold: true });
      if (pg) text(s, String(pg), x + cw - 80, y + 4, 80, 40, { fontSize: pt(28), color: C.muted, align: "right" });
      y += 76;
      for (const [sn, st, spg] of subs) {
        text(s, sn, x + 56, y, 70, 40, { fontSize: pt(28), color: C.muted });
        text(s, st, x + 130, y, cw - 230, 40, { fontSize: pt(28), color: C.body });
        text(s, String(spg), x + cw - 80, y, 80, 40, { fontSize: pt(28), color: C.muted, align: "right" });
        y += 64;
      }
      hline(s, x, y + 8, x + cw);
      y += 52;
    }
  });
}

// 3~10. 기능별 사용 방법
const section = (no) => (no.startsWith("2") ? "관리자 기능" : no.startsWith("3") ? "선수 기능" : "접속");
let cur = null;
for (const [no, t, items, imgs, , nt] of D.tasks) {
  const sec = section(no);
  if (sec !== cur) { pres.addSection({ title: sec }); cur = sec; }
  const s = pres.addSlide({ masterName: "본문", sectionTitle: sec });
  title(s, no, t);
  const lw = 680;
  let y1 = BOT;
  if (nt) {
    const h = lines(nt, 24, lw) * 36;
    text(s, nt, M, BOT - h, lw, h + 8, { fontSize: pt(24), color: C.muted });
    y1 = BOT - h - 28;
  }
  const rh = (y1 - TOP) / items.length;
  hline(s, M, TOP, M + lw, C.ink, 1);
  items.forEach((it, k) => {
    const y = TOP + k * rh;
    text(s, String(k + 1), M, y + 26, 40, 40, { fontSize: pt(28), bold: true, color: C.ink });
    text(s, it, M + 52, y + 26, lw - 52, rh - 40, { fontSize: pt(28), color: C.body });
    hline(s, M, y + rh, M + lw);
  });
  const rx = M + lw + 80, rw = W - M - rx;
  if (imgs.length === 1) picture(s, imgs[0][0], imgs[0][1], rx, TOP, rw, BOT - TOP);
  else {
    const iw = (rw - 40) / 2;
    imgs.forEach(([im, cr], k) => picture(s, im, cr, rx + k * (iw + 40), TOP, iw, BOT - TOP));
  }
}

// 11. 유의 사항(표)
pres.addSection({ title: "참고" });
{
  const s = pres.addSlide({ masterName: "본문", sectionTitle: "참고" });
  title(s, "4", "유의 사항");
  const rh = (BOT - TOP) / D.notes.length;
  const n = D.notes.length;
  const b = (k) => [
    { type: "solid", pt: k === 0 ? 1 : 0.75, color: k === 0 ? C.ink : C.rule }, { type: "none" },
    { type: "solid", pt: k === n - 1 ? 1 : 0.75, color: k === n - 1 ? C.ink : C.rule }, { type: "none" },
  ];
  const rows = D.notes.map(([k, v], r) => [
    { text: k, options: { bold: true, color: C.ink, border: b(r) } },
    { text: v, options: { color: C.body, border: b(r) } },
  ]);
  s.addTable(rows, { x: i(M), y: i(TOP), w: i(W - 2 * M), colW: [i(360), i(W - 2 * M - 360)], rowH: i(rh),
    fontFace: FONT, fontSize: pt(30), valign: "middle", margin: [0, 0, 0, 0.06], lang: "ko-KR" });
}

// 12. 사용 영상(영상 직접 넣기, 미리보기 그림을 표지로)
{
  const s = pres.addSlide({ masterName: "본문", sectionTitle: "참고" });
  title(s, "5", "사용 영상");
  const g = 80, vw = (W - 2 * M - g) / 2, vh = (vw * 810) / 1600;
  D.videos.forEach(([t, f, d, flow, thumb], k) => {
    const x = M + k * (vw + g);
    const poster = "data:image/png;base64," + fs.readFileSync(path.join(IMG, thumb)).toString("base64");
    s.addMedia({ type: "video", path: path.join(ROOT, f), cover: poster, x: i(x), y: i(TOP), w: i(vw), h: i(vh) });
    s.addShape("rect", { x: i(x), y: i(TOP), w: i(vw), h: i(vh), fill: { type: "none" }, line: { color: C.frame, width: 0.75 } });
    const y = TOP + vh + 48;
    text(s, [{ text: t, options: { bold: true, color: C.ink, fontSize: pt(32) } }, { text: "   " + d, options: { color: C.muted, fontSize: pt(28) } }], x, y, vw, 50);
    hline(s, x, y + 68, x + vw);
    text(s, flow, x, y + 96, vw, 90, { fontSize: pt(26) });
    text(s, f, x, y + 200, vw, 36, { fontSize: pt(22), color: C.muted });
  });
}

pres.writeFile({ fileName: OUTFILE }).then(() => {
  fs.rmSync(TMP, { recursive: true, force: true });
  console.log(path.relative(ROOT, OUTFILE), (fs.statSync(OUTFILE).size / 1e6).toFixed(1) + "MB");
});
