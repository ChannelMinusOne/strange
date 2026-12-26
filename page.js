"use strict";
const $ = id => document.getElementById(id);
const PHRASE = "which is strange", START = 1;   // step 0 is the run that shouldn't have passed; the counting starts after it
const add = (parent, tag, name, text) => { const e = document.createElement(tag); if (name) e.className = name; if (text) e.textContent = text; parent.append(e); return e; };
const count = text => (text.match(/\S+/g) || []).length;

function marked(parent, text) {
  text.split(PHRASE).forEach((part, i) => { if (i) add(parent, "mark", "", PHRASE); parent.append(part); });
}

function prose(parent, text, note) {   // paragraphs and ``` blocks, nothing else is changed
  text.split(/```\w*\n?/).forEach((part, i) => {
    if (i % 2) { const pre = add(parent, "pre"); marked(pre, part.replace(/\n$/, "")); note(pre, "``` " + part + " ```"); return; }
    for (const line of part.split(/\n+/)) if (line.trim()) { const p = add(parent, "p"); marked(p, line); note(p, line); }
  });
}

const clock = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
let pieces = [], marks = [], steps = [], total = 0;

function build(story) {
  const box = $("story");
  box.textContent = "";
  story.steps.forEach((s, i) => {
    const part = add(box, "section");
    if (i > 0) add(part, "p", "stamp", clock(story.steps[i - 1].at));
    if (s.thought) prose(add(part, "div", "thought"), s.thought, (e, text) => { if (i >= START) { total += count(text); pieces.push([e, total]); } });
    if (s.said) prose(add(part, "div", "loud"), s.said, () => 0);
    if (s.tool === "think" && s.did) prose(add(part, "div", "loud"), s.did, () => 0);
    if (s.tool === "terminal") {
      const pre = add(part, "pre", "term");
      add(pre, "span", "cmd", "$ " + s.did.replace(/^cd \/workspace\/django && /, "cd /workspace/django && "));
      if (s.output) pre.append("\n" + s.output);
    }
    if (s.tool === "finish") prose(add(part, "div", "loud"), s.did, () => 0);
    steps.push([part, i ? story.steps[i - 1].at : 0, s.at]);
  });
  marks = [...box.querySelectorAll(".thought mark")];
}

let at = { pieces: [], marks: [], steps: [] };
const topOf = e => e.getBoundingClientRect().top + scrollY;
function measure() {
  at = { pieces: pieces.map(([e, n]) => [topOf(e), n]), marks: marks.map(topOf), steps: steps.map(([e, a, b]) => { const r = e.getBoundingClientRect(); return [r.top + scrollY, r.bottom + scrollY, a, b]; }) };
  show();
}
function below(list, y, key) {   // how many are above the line y
  let a = 0, b = list.length;
  while (a < b) { const m = (a + b) >> 1; if (key(list[m]) <= y) a = m + 1; else b = m; }
  return a;
}
function show() {
  const y = scrollY + innerHeight * .75, p = below(at.pieces, y, x => x[0]), s = at.steps[below(at.steps, y, x => x[0]) - 1];
  $("words").textContent = (p ? at.pieces[p - 1][1] : 0).toLocaleString("en-US");
  $("hits").textContent = below(at.marks, y, x => x);
  $("clock").textContent = clock(s ? s[2] + (s[3] - s[2]) * Math.min(1, Math.max(0, (y - s[0]) / (s[1] - s[0]))) : 0);
}

let rolling = 0;
function halt() { cancelAnimationFrame(rolling); rolling = 0; $("roll").textContent = "Scroll for me"; }
function roll() {
  if (rolling) return halt();
  const from = Math.max(scrollY, topOf($("story")) - innerHeight * .3), to = topOf($("answer")) - innerHeight * .55, begin = performance.now(), length = 42000, k = 4.2;
  if (to - from < 200) return scrollTo(0, 0);
  $("roll").textContent = "Stop";
  let last = 0;
  const frame = now => {
    const t = Math.min(1, (now - begin) / length), f = (Math.exp(k * t) - 1) / (Math.exp(k) - 1);   // reading speed at first, then faster and faster
    const y = from + (to - from) * f, far = Math.abs(y - scrollY) > innerHeight * .5;
    if (t === 1 || !far || now - last > 110) { scrollTo(0, y); last = now; }   // when it gets too fast to draw, it turns pages
    if (t < 1) rolling = requestAnimationFrame(frame); else halt();
  };
  rolling = requestAnimationFrame(frame);
}
$("roll").addEventListener("click", roll);
for (const kind of ["wheel", "touchstart", "keydown"]) addEventListener(kind, () => { if (rolling) halt(); }, { passive: true });

for (const bar of document.querySelectorAll("[data-share]")) bar.style.width = bar.dataset.share + "%";

let wait = 0;
addEventListener("scroll", () => { if (!wait) wait = requestAnimationFrame(() => { wait = 0; show(); }); }, { passive: true });
addEventListener("resize", () => { clearTimeout(measure.later); measure.later = setTimeout(measure, 150); });

fetch("data/thoughts.json").then(r => { if (!r.ok) throw r.status; return r.json(); }).then(story => {
  build(story);
  measure();
  if (document.fonts) document.fonts.ready.then(measure);
  if (location.hash === "#answer") $("answer").scrollIntoView();
}).catch(() => { $("story").textContent = "The session didn't load. It's in the repository, in data/thoughts.json."; });
