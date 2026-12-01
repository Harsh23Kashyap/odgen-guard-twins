import "./base.css";
import "./site.css";
import { loadData, type StudyData } from "./data";
import { downloadJson } from "./export";
import { Playback, reducedMotion } from "./playback";
import { readPrefs, writePrefs } from "./prefs";

type RunKey = "seed0" | "seed1" | "rerun";
interface Program {
  program: string; template: string; path: string; read: string; style: string; location: string; guard: string; source: string;
  detected: Record<RunKey, boolean>; returncode: Record<RunKey, number>; timed_out: Record<RunKey, boolean>; succ_log: Record<RunKey, string>;
}
interface Bar { guard: string; style: string | null; reported: number; of: number }
interface Data extends StudyData { programs: Program[]; chart: Bar[]; hero: string; guards: string[] }

const PREFS_KEY = "odgen-twins-prefs";
const GUARD_LABEL: Record<string, string> = { none: "No guard", prefix: "Prefix check", dotdot: 'Rejects ".."', basename: "path.basename", constant: "Constant true" };
const PART_LABEL: Record<string, string> = {
  concat: "string concat", join: "path.join", joinslash: "path.join with '/'", readfile: "fs.readFile", stream: "fs.createReadStream",
  early_return: "guard returns early", else_block: "read in else block", inline: "inline handler", helper: "helper function",
};
const RUN_LABEL: Record<RunKey, string> = { seed0: "seed 0", seed1: "seed 1", rerun: "clean rerun of seed 0" };

const $ = <T extends HTMLElement>(sel: string) => document.querySelector<T>(sel)!;
const status = $("#status");
const errorBox = $("#error");
const app = $("#app");

function el<K extends keyof HTMLElementTagNameMap>(tag: K, cls?: string, text?: string): HTMLElementTagNameMap[K] {
  const node = document.createElement(tag);
  if (cls) node.className = cls;
  if (text !== undefined) node.textContent = text;
  return node;
}

function verdict(p: Program, run: RunKey): string {
  return p.detected[run] ? "reported" : "not reported";
}

function templateLabel(t: string): string {
  return t.split("-").map((part) => PART_LABEL[part] ?? part).join(", ");
}

// The planted flow runs from the line that reads req.url to the line that opens the file; the guard is the if line,
// or the req.url line itself for the path.basename twin.
function flowLines(lines: string[], guard: string): { source: number; sink: number; guardLine: number } {
  const source = lines.findIndex((l) => l.includes("req.url") && l.includes("var file"));
  const sink = lines.findIndex((l) => /fs\.(readFile|createReadStream)\(/.test(l));
  let guardLine = -1;
  if (guard === "basename") guardLine = source;
  else if (guard !== "none") guardLine = lines.findIndex((l) => l.trim().startsWith("if ("));
  return { source, sink, guardLine };
}

function guardText(p: Program): string | null {
  const lines = p.source.split("\n");
  const { guardLine } = flowLines(lines, p.guard);
  return guardLine >= 0 ? lines[guardLine].trim() : null;
}

function renderListing(target: HTMLElement, p: Program, run: RunKey = "seed0"): void {
  const lines = p.source.replace(/\n$/, "").split("\n");
  const { source, sink, guardLine } = flowLines(lines, p.guard);
  const reported = p.detected[run];
  const list = el("ol", `listing ${reported ? "is-reported" : "is-not-reported"}`);
  list.setAttribute("aria-label", `${p.program}, ${verdict(p, run)} under ${RUN_LABEL[run]}`);
  lines.forEach((text, i) => {
    const row = el("li", "row");
    const gutter = el("span", "gutter");
    gutter.setAttribute("aria-hidden", "true");
    if (i >= source && i <= sink) gutter.classList.add("wire");
    if (i === source) gutter.classList.add("wire-start");
    if (i === sink) gutter.classList.add("wire-end");
    if (i === guardLine) { gutter.classList.add("guard-tick"); row.classList.add("guard-row"); }
    const code = el("code", "line", text || " ");
    row.append(gutter, code);
    list.append(row);
  });
  const note = el("p", "margin-note");
  const word = el("strong", "verdict-word", verdict(p, run));
  note.append("ODGen, ", RUN_LABEL[run], ": ", word);
  target.replaceChildren(list, note);
}

function renderBars(data: Data): void {
  const bars = $("#bars");
  bars.replaceChildren(...data.chart.map((b) => {
    const li = el("li", `bar-row${b.guard === "prefix" ? " is-primary" : ""}`);
    const label = el("span", "bar-label", GUARD_LABEL[b.guard] + (b.style ? (b.style === "else_block" ? ", if/else form" : ", ends in return") : ""));
    const track = el("span", "bar-track");
    track.setAttribute("aria-hidden", "true");
    const fill = el("span", "bar-fill");
    fill.style.inlineSize = `${b.of ? (100 * b.reported) / b.of : 0}%`;
    track.append(fill);
    const value = el("span", "bar-value", `${b.reported} of ${b.of}`);
    li.append(label, track, value);
    return li;
  }));
}

function start(data: Data): void {
  const programs = new Map(data.programs.map((p) => [p.program, p]));
  const templates = [...new Set(data.programs.map((p) => p.template))].sort();
  const heroProgram = programs.get(data.hero)!;
  const prefs = readPrefs(PREFS_KEY, { template: heroProgram.template, guard: "prefix", compare: "none" });
  const state = {
    template: templates.includes(prefs.template) ? prefs.template : heroProgram.template,
    guard: data.guards.includes(prefs.guard) ? prefs.guard : "prefix",
    compare: data.guards.includes(prefs.compare) ? prefs.compare : "none",
  };

  renderListing($("#hero-listing"), heroProgram);
  renderBars(data);

  const select = $<HTMLSelectElement>("#template");
  select.replaceChildren(...templates.map((t) => { const o = el("option", undefined, t); o.value = t; return o; }));
  const twinBox = $("#twin-options");
  twinBox.replaceChildren(...data.guards.map((g) => {
    const label = el("label", "twin");
    const input = el("input");
    input.type = "radio"; input.name = "twin"; input.value = g; input.dataset.guard = g;
    label.append(input, el("span", undefined, GUARD_LABEL[g]));
    return label;
  }));
  const compare = $<HTMLSelectElement>("#compare");

  const current = () => programs.get(`${state.template}__${state.guard}`)!;
  const other = () => programs.get(`${state.template}__${state.compare}`)!;

  function update(): void {
    select.value = state.template;
    $("#template-desc").textContent = templateLabel(state.template);
    twinBox.querySelectorAll<HTMLInputElement>("input").forEach((i) => { i.checked = i.value === state.guard; });
    compare.replaceChildren(...data.guards.filter((g) => g !== state.guard).map((g) => { const o = el("option", undefined, GUARD_LABEL[g]); o.value = g; return o; }));
    if (state.compare === state.guard) state.compare = state.guard === "none" ? "prefix" : "none";
    compare.value = state.compare;
    const p = current();
    renderListing($("#listing"), p);
    (["seed0", "seed1", "rerun"] as RunKey[]).forEach((run) => {
      $(`#verdict-${run}`).textContent = verdict(p, run);
    });
    const runs = ["seed0", "seed1", "rerun"] as RunKey[];
    const uniform = runs.every((r) => p.returncode[r] === p.returncode.seed0 && p.timed_out[r] === p.timed_out.seed0);
    $("#exit").textContent = uniform
      ? `exit ${p.returncode.seed0} in all three runs, ${p.timed_out.seed0 ? "timed out" : "no timeout"}`
      : runs.map((r) => `${RUN_LABEL[r]}: exit ${p.returncode[r]}${p.timed_out[r] ? ", timed out" : ", no timeout"}`).join("; ");
    $("#succ").textContent = p.succ_log.seed0 || "(empty)";
    const q = other();
    const same = (["seed0", "seed1", "rerun"] as RunKey[]).every((r) => p.detected[r] === q.detected[r]);
    $("#compare-result").textContent = same
      ? `Same verdict in all three runs: both ${verdict(p, "seed0")}.`
      : `Different verdicts in all three runs: ${GUARD_LABEL[p.guard]} ${verdict(p, "seed0")}, ${GUARD_LABEL[q.guard]} ${verdict(q, "seed0")}.`;
    $("#walk-list").replaceChildren(...data.guards.map((g, i) => {
      const t = programs.get(`${state.template}__${g}`)!;
      const li = el("li", g === state.guard ? "is-current" : undefined);
      li.dataset.step = String(i);
      if (g === state.guard) li.setAttribute("aria-current", "true");
      li.append(el("span", "walk-guard", GUARD_LABEL[g]), el("span", `walk-verdict ${t.detected.seed0 ? "is-reported" : ""}`, verdict(t, "seed0")));
      return li;
    }));
    writePrefs(PREFS_KEY, state);
  }

  select.addEventListener("change", () => { state.template = select.value; update(); });
  twinBox.addEventListener("change", (e) => { state.guard = (e.target as HTMLInputElement).value; update(); });
  compare.addEventListener("change", () => { state.compare = compare.value; update(); });

  $("#export").addEventListener("click", () => {
    const pair = [current(), other()];
    const claimFor = (p: Program) => (p.guard === "none" ? "C5" : p.guard === "prefix" ? "C1" : p.guard === "constant" ? (p.style === "else_block" ? "C6" : "C9") : "C7");
    const claimIds = [...new Set([...pair.map(claimFor), "C12", "C14"])].sort();
    downloadJson(`odgen-twins-${state.template}-${state.guard}-vs-${state.compare}.json`, {
      template: state.template,
      twins: pair.map((p) => ({ guard: p.guard, program: p.program, guard_line: guardText(p), reported: { ...p.detected } })),
      same_verdict: (["seed0", "seed1", "rerun"] as RunKey[]).every((r) => pair[0].detected[r] === pair[1].detected[r]),
    }, data, claimIds);
  });

  const playState = $("#playstate");
  const playback = new Playback(data.guards.length, 1200, (i) => { state.guard = data.guards[i]; update(); }, (s) => { playState.textContent = s; });
  const play = $<HTMLButtonElement>("#play");
  const pause = $<HTMLButtonElement>("#pause");
  const syncMotion = () => { play.hidden = reducedMotion.matches; pause.hidden = reducedMotion.matches; playState.hidden = reducedMotion.matches; };
  syncMotion();
  reducedMotion.addEventListener("change", () => { playback.pause(); syncMotion(); });
  play.addEventListener("click", () => { playback.reset(); playback.play(); });
  pause.addEventListener("click", () => playback.pause());

  update();
}

async function boot(): Promise<void> {
  status.setAttribute("aria-busy", "true");
  status.textContent = "Loading saved results";
  errorBox.hidden = true;
  try {
    const data = (await loadData()) as Data;
    if (!Array.isArray(data.programs) || !Array.isArray(data.chart) || !data.programs.some((p) => p.program === data.hero)) throw new Error("unexpected data shape");
    start(data);
    app.hidden = false;
    app.setAttribute("data-ready", "");
    status.setAttribute("aria-busy", "false");
    status.textContent = "Saved results loaded";
  } catch {
    status.setAttribute("aria-busy", "false");
    status.textContent = "";
    errorBox.hidden = false;
  }
}

$("#retry").addEventListener("click", () => void boot());
void boot();
