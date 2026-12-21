import { type Candidate, sliceOf } from "./scan";
import type { LedgerRow, Machine } from "./schema";
import { THEME, esc } from "./svg";

export type FileVerdict = {
  file: string;
  slice: string;
  verdict: LedgerRow["verdict"] | "unruled";
  machine?: string;
  reason?: string;
  signals?: string[];
};
export type SliceCoverage = {
  slice: string;
  candidates: number;
  ruled: number;
  machines: number;
  states: number;
  transitions: number;
  verdicts: Record<string, number>;
};
export type CoverageReport = {
  candidates: number;
  ruled: number;
  pct: number;
  documents: number;
  machines: number;
  states: number;
  transitions: number;
  transitionsWithSrc: number;
  totalSourceFunctions: number;
  verifiedFunctions: number;
  reviewable: number;
  reviewed: number;
  slices: SliceCoverage[];
  files: FileVerdict[];
  errors: string[];
};

const VERDICTS = new Set(["machine", "part-of", "lookup", "stateless"]);
const VERDICT_ORDER = [
  "machine",
  "part-of",
  "lookup",
  "stateless",
  "unruled",
] as const;
const byVerdict = (a: FileVerdict, b: FileVerdict): number =>
  VERDICT_ORDER.indexOf(a.verdict) - VERDICT_ORDER.indexOf(b.verdict);
export const isHub = (id: string): boolean =>
  id === "dedicated-server" || id.endsWith("-overview");

export function computeCoverage(
  scanned: { all: string[]; candidates: Candidate[] },
  rows: LedgerRow[],
  machines: Machine[],
  methods: ReadonlySet<string>,
  reviewed: ReadonlySet<string> = new Set(),
): CoverageReport {
  const errors: string[] = [];
  const ids = new Set(machines.map((m) => m.id));
  const known = new Set(scanned.all);
  const best = new Map<string, LedgerRow>();
  for (const r of rows) {
    if (!known.has(r.file)) {
      errors.push(
        `ledger: file is not a corpus document under docs/: ${r.file}`,
      );
      continue;
    }
    if (!VERDICTS.has(r.verdict)) {
      errors.push(`ledger: ${r.file}: unknown verdict ${r.verdict}`);
      continue;
    }
    if (
      (r.verdict === "machine" || r.verdict === "part-of") &&
      !(r.machine && ids.has(r.machine))
    ) {
      errors.push(`ledger: ${r.file}: machine ${r.machine} does not exist`);
      continue;
    }
    if (
      (r.verdict === "lookup" || r.verdict === "stateless") &&
      (typeof r.reason !== "string" || r.reason.trim().length < 8)
    ) {
      errors.push(
        `ledger: ${r.file}: ${r.verdict} needs a reason of at least 8 characters`,
      );
      continue;
    }
    if (best.has(r.file)) errors.push(`ledger: ${r.file}: ruled twice`);
    best.set(r.file, r);
  }
  const signals = new Map(scanned.candidates.map((c) => [c.file, c.signals]));
  const files: FileVerdict[] = scanned.all.map((file) => {
    const r = best.get(file);
    const base = { file, slice: sliceOf(file), signals: signals.get(file) };
    if (base.slice === "unassigned")
      errors.push(`scan: ${file}: no slice assigned`);
    if (!r) errors.push(`ledger: ${file}: missing ruling`);
    return r
      ? { ...base, verdict: r.verdict, machine: r.machine, reason: r.reason }
      : { ...base, verdict: "unruled" };
  });
  const sliceNames = [
    ...new Set([
      ...files.map((f) => f.slice),
      ...machines.map((m) => m.subsystem),
    ]),
  ].sort();
  const slices = sliceNames.map((slice): SliceCoverage => {
    const fs = files.filter((f) => f.slice === slice);
    const ms = machines.filter((m) => m.subsystem === slice);
    const verdicts: Record<string, number> = {};
    for (const f of fs) verdicts[f.verdict] = (verdicts[f.verdict] ?? 0) + 1;
    return {
      slice,
      candidates: fs.length,
      ruled: fs.filter((f) => f.verdict !== "unruled").length,
      machines: ms.length,
      states: ms.reduce((a, m) => a + m.states.length, 0),
      transitions: ms.reduce((a, m) => a + m.transitions.length, 0),
      verdicts,
    };
  });
  for (const id of reviewed) {
    if (!ids.has(id))
      errors.push(`reviewed.json: machine ${id} does not exist`);
  }
  const citedFunctions = new Set(
    machines.flatMap((m) => m.sources.map((source) => source.function)),
  );
  const ruled = files.filter((f) => f.verdict !== "unruled").length;
  const transitions = machines.flatMap((m) => m.transitions);
  const totalSourceFunctions = citedFunctions.size;
  return {
    candidates: files.length,
    ruled,
    pct: files.length ? (100 * ruled) / files.length : 0,
    documents: scanned.all.length,
    machines: machines.length,
    states: machines.reduce((a, m) => a + m.states.length, 0),
    transitions: transitions.length,
    transitionsWithSrc: transitions.filter((t) => t.src).length,
    totalSourceFunctions,
    verifiedFunctions: [...citedFunctions].filter((fn) => methods.has(fn))
      .length,
    reviewable: machines.filter((m) => !isHub(m.id)).length,
    reviewed: machines.filter((m) => reviewed.has(m.id)).length,
    slices,
    files,
    errors,
  };
}

const pct = (a: number, b: number): string =>
  b ? `${((100 * a) / b).toFixed(1)}%` : "n/a";

export function coverageMarkdown(r: CoverageReport): string {
  const unruled = r.files.filter((f) => f.verdict === "unruled");
  const lines = [
    "# State machine coverage",
    "",
    "Generated by `bun run build` in `tools/fsm-atlas`. Do not edit.",
    "",
    "![Coverage map](svg/coverage.svg)",
    "",
    "## Measures",
    "",
    "| Measure | Value |",
    "| --- | --- |",
    `| Corpus documents with a ledger ruling | ${r.ruled} of ${r.candidates} (${pct(r.ruled, r.candidates)}) |`,
    `| Corpus documents | ${r.documents} |`,
    `| Machines | ${r.machines} |`,
    `| States | ${r.states} |`,
    `| Transitions | ${r.transitions} |`,
    `| Transitions with a source reference | ${r.transitionsWithSrc} (${pct(r.transitionsWithSrc, r.transitions)}) |`,
    `| Functions cited as machine sources | ${r.totalSourceFunctions} |`,
    `| Functions resolved in the baseline method list | ${r.verifiedFunctions} of ${r.totalSourceFunctions} (${pct(r.verifiedFunctions, r.totalSourceFunctions)}) |`,
    `| Machines independently reviewed | ${r.reviewed} of ${r.reviewable} (${pct(r.reviewed, r.reviewable)}) |`,
    "",
    "Coverage counts Markdown documents under `docs/` (the research corpus).",
    "Each [slice ledger](coverage/) records a document's machine or the reason it",
    "has none. The percentage measures ledger coverage, not the completeness of",
    "each machine. Unverified parts are listed in each machine's notes.",
    "",
    "## Slices",
    "",
    "| Slice | Machines | States | Transitions | Documents | Ruled | Machine | Part of | Lookup | Stateless |",
    "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
  ];
  for (const s of r.slices) {
    const v = s.verdicts;
    lines.push(
      `| ${s.machines ? `[${s.slice}](machines/${s.slice}/README.md)` : s.slice} | ${s.machines} | ${s.states} | ${s.transitions} | ${s.candidates} | ${pct(s.ruled, s.candidates)} | ${v.machine ?? 0} | ${v["part-of"] ?? 0} | ${v.lookup ?? 0} | ${v.stateless ?? 0} |`,
    );
  }
  if (unruled.length) {
    lines.push("", "## Not ruled on", "");
    for (const f of unruled) lines.push(`- \`${f.file}\``);
  }
  return `${lines.join("\n")}\n`;
}

const COLORS: Record<string, string> = {
  machine: THEME.teal,
  "part-of": "#d9745b",
  lookup: "#37836e",
  stateless: "#a27d43",
  unruled: THEME.coral,
};

export function coverageSvg(r: CoverageReport): string {
  const W = 980;
  const cell = 9;
  const gap = 2;
  const perRow = 78;
  const T = THEME;
  const out: string[] = [];
  let y = 150;
  const body: string[] = [];
  for (const s of r.slices) {
    if (!s.candidates) continue;
    const fs = r.files.filter((f) => f.slice === s.slice).sort(byVerdict);
    body.push(`<text class="s" x="32" y="${y + 9}">${esc(s.slice)}</text>`);
    body.push(
      `<text class="n" x="${W - 32}" y="${y + 9}" text-anchor="end">${s.ruled}/${s.candidates}</text>`,
    );
    fs.forEach((f, i) => {
      const cx = 150 + (i % perRow) * (cell + gap);
      const cy = y + Math.floor(i / perRow) * (cell + gap);
      body.push(
        `<rect x="${cx}" y="${cy}" width="${cell}" height="${cell}" rx="1.5" fill="${COLORS[f.verdict]}"><title>${esc(f.file)}</title></rect>`,
      );
    });
    y += Math.ceil(fs.length / perRow) * (cell + gap) + 12;
  }
  const H = y + 54;
  const barW = W - 64;
  out.push(
    `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${W} ${H}" width="${W}" height="${H}" role="img" aria-label="Corpus document coverage map">`,
    `<style>.t{font:600 24px 'Bricolage Grotesque','Palatino Linotype',Palatino,'Book Antiqua',Georgia,serif;fill:${T.ink}}.k{font:500 10.5px 'IBM Plex Sans','Segoe UI',system-ui,sans-serif;fill:${T.muted};letter-spacing:.12em;text-transform:uppercase}.big{font:600 44px 'Bricolage Grotesque','Palatino Linotype',Palatino,'Book Antiqua',Georgia,serif;fill:${T.teal}}.s{font:500 12px 'IBM Plex Sans','Segoe UI',system-ui,sans-serif;fill:${T.ink}}.n{font:400 11px ui-monospace,Menlo,Consolas,monospace;fill:${T.muted}}</style>`,
    `<rect width="${W}" height="${H}" rx="10" fill="${T.bg}"/>`,
    `<text class="k" x="32" y="34">Coverage map · one cell per corpus document</text>`,
    `<text class="t" x="32" y="66">${r.machines} machines, ${r.states} states, ${r.transitions} transitions</text>`,
    `<text class="big" x="${W - 32}" y="72" text-anchor="end">${r.pct.toFixed(1)}%</text>`,
    `<rect x="32" y="92" width="${barW}" height="10" rx="5" fill="${T.panelHi}"/>`,
  );
  let bx = 32;
  for (const k of VERDICT_ORDER) {
    const n = r.files.filter((f) => f.verdict === k).length;
    const w = r.candidates ? (barW * n) / r.candidates : 0;
    if (w > 0)
      out.push(
        `<rect x="${bx.toFixed(1)}" y="92" width="${w.toFixed(1)}" height="10" fill="${COLORS[k]}"/>`,
      );
    bx += w;
  }
  let lx = 32;
  for (const k of VERDICT_ORDER) {
    const n = r.files.filter((f) => f.verdict === k).length;
    out.push(
      `<rect x="${lx}" y="116" width="10" height="10" rx="2" fill="${COLORS[k]}"/><text class="s" x="${lx + 16}" y="125">${k} ${n}</text>`,
    );
    lx += 132;
  }
  out.push(...body);
  out.push(
    `<text class="k" x="32" y="${H - 22}">${r.ruled} of ${r.candidates} corpus documents with a ledger ruling</text>`,
    "</svg>",
  );
  return `${out.join("\n")}\n`;
}
