import {
  cpSync,
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  rmSync,
  writeFileSync,
} from "node:fs";
import { dirname, join } from "node:path";
import {
  ATLAS,
  ROOT,
  loadBaseline,
  loadLedger,
  loadMachines,
  loadReviewed,
} from "./cli";
import {
  type CoverageReport,
  computeCoverage,
  coverageMarkdown,
  coverageSvg,
  isHub,
} from "./coverage";
import {
  atlasSvg,
  curiositiesMarkdown,
  functionsMarkdown,
  glossaryMarkdown,
  indexMarkdown,
  machineMarkdown,
  questionsMarkdown,
  sliceMarkdown,
} from "./docs";
import { scan } from "./scan";
import { type Curiosity, type Machine, validateCuriosities } from "./schema";
import { renderSvg } from "./svg";

type Term = { term: string; meaning: string };

function loadGlossary(errors: string[]): Term[] {
  const path = join(ATLAS, "glossary.json");
  if (!existsSync(path)) return [];
  try {
    const raw = JSON.parse(readFileSync(path, "utf8")) as unknown;
    if (!Array.isArray(raw)) throw new Error("must be an array");
    const terms: Term[] = [];
    raw.forEach((entry: Partial<Term>, i) => {
      if (
        typeof entry?.term !== "string" ||
        !entry.term.trim() ||
        typeof entry?.meaning !== "string" ||
        !entry.meaning.trim()
      ) {
        errors.push(
          `glossary.json[${i}]: term and meaning must be non-empty strings`,
        );
      } else {
        terms.push({ term: entry.term, meaning: entry.meaning });
      }
    });
    return terms.sort((a, b) => a.term.localeCompare(b.term));
  } catch (err) {
    errors.push(`glossary.json: ${(err as Error).message}`);
    return [];
  }
}

// Hand-written list of surprising game behaviour; validated by check and build.
function loadCuriosities(errors: string[]): unknown {
  const path = join(ATLAS, "curiosities.json");
  if (!existsSync(path)) return [];
  try {
    return JSON.parse(readFileSync(path, "utf8"));
  } catch (err) {
    errors.push(`curiosities.json: ${(err as Error).message}`);
    return [];
  }
}

function write(path: string, text: string): void {
  mkdirSync(dirname(path), { recursive: true });
  writeFileSync(path, text);
}

// Remove generated files whose machine no longer exists.
function prune(dir: string, keep: Set<string>, ext: string): void {
  if (!existsSync(dir)) return;
  for (const slice of readdirSync(dir, { withFileTypes: true })) {
    if (!slice.isDirectory()) continue;
    for (const f of readdirSync(join(dir, slice.name))) {
      if (
        f.endsWith(ext) &&
        f !== "README.md" &&
        !keep.has(`${slice.name}/${f}`)
      )
        rmSync(join(dir, slice.name, f));
    }
  }
}

export async function main(
  cmd: string | undefined,
  args: string[],
): Promise<void> {
  if (cmd !== "build" && cmd !== "check") {
    console.error(
      "usage: cli.ts scan | validate [slice] | build [--allow-errors] | check",
    );
    process.exit(2);
  }
  const scanned = scan(ROOT);
  const methods = loadBaseline(ROOT);
  const loaded = loadMachines(scanned.all);
  const errors = [...loaded.errors];
  // With --allow-errors, machines that fail validation are left out instead of stopping the build.
  const machines = args.includes("--allow-errors")
    ? loaded.machines.filter((m) => !loaded.broken.has(m.id))
    : loaded.machines;
  const ledger = loadLedger();
  errors.push(...ledger.errors);
  const reviewed = loadReviewed();
  errors.push(...reviewed.errors);
  const report = computeCoverage(
    scanned,
    ledger.rows,
    machines,
    methods,
    reviewed.ids,
  );
  errors.push(...report.errors);
  const curiosities = loadCuriosities(errors);
  const curiosityErrors = validateCuriosities(
    curiosities,
    new Set(loaded.machines.map((m) => m.id)),
  );
  errors.push(...curiosityErrors);
  const curiosityList = curiosityErrors.length
    ? []
    : (curiosities as Curiosity[]);
  const glossary = loadGlossary(errors);
  for (const e of errors) console.error(e);
  const unruled = report.files.filter((f) => f.verdict === "unruled").length;
  console.log(
    `${machines.length} machines, ${report.ruled}/${report.candidates} corpus documents ruled (${report.pct.toFixed(1)}%), ${errors.length} errors`,
  );
  if (cmd === "check") {
    for (const f of report.files)
      if (f.verdict === "unruled") console.error(`unruled: ${f.file}`);
    process.exit(errors.length || unruled ? 1 : 0);
  }
  if (errors.length && !args.includes("--allow-errors")) process.exit(1);

  const bySlice = new Map<string, Machine[]>();
  for (const m of machines)
    bySlice.set(m.subsystem, [...(bySlice.get(m.subsystem) ?? []), m]);
  const svgs = new Map<string, string>();
  for (const m of machines) {
    try {
      svgs.set(m.id, await renderSvg(m));
    } catch (err) {
      console.error(
        `${m.id}: layout failed: ${String((err as Error).message).split("\n")[0]}`,
      );
      process.exit(1);
    }
  }

  if (!args.includes("--site-only")) {
    const keepSvg = new Set<string>();
    const keepMd = new Set<string>();
    for (const m of machines) {
      write(
        join(ATLAS, "svg", m.subsystem, `${m.id}.svg`),
        svgs.get(m.id) as string,
      );
      write(
        join(ATLAS, "machines", m.subsystem, `${m.id}.md`),
        machineMarkdown(m, machines, reviewed.ids),
      );
      keepSvg.add(`${m.subsystem}/${m.id}.svg`);
      keepMd.add(`${m.subsystem}/${m.id}.md`);
    }
    prune(join(ATLAS, "svg"), keepSvg, ".svg");
    prune(join(ATLAS, "machines"), keepMd, ".md");
    for (const [slice, list] of bySlice)
      write(
        join(ATLAS, "machines", slice, "README.md"),
        sliceMarkdown(slice, list, report),
      );
    write(join(ATLAS, "README.md"), indexMarkdown(machines, report));
    write(join(ATLAS, "coverage.md"), coverageMarkdown(report));
    write(join(ATLAS, "functions.md"), functionsMarkdown(machines, methods));
    write(join(ATLAS, "open-questions.md"), questionsMarkdown(machines));
    write(join(ATLAS, "GLOSSARY.md"), glossaryMarkdown(glossary));
    write(
      join(ATLAS, "curiosities.md"),
      curiositiesMarkdown(curiosityList, machines),
    );
    const coverageMap = coverageSvg(report);
    const atlasMap = atlasSvg(machines, report);
    write(join(ATLAS, "svg", "coverage.svg"), coverageMap);
    write(join(ATLAS, "svg", "atlas.svg"), atlasMap);
    write(join(ATLAS, "coverage.svg"), coverageMap);
    write(join(ATLAS, "atlas.svg"), atlasMap);
  }
  const dist = await buildSite();
  writeSiteData(
    dist,
    machines,
    svgs,
    report,
    curiosityList,
    glossary,
    reviewed.ids,
    methods,
  );
  console.log(`site: ${dist}`);
}

async function buildSite(): Promise<string> {
  const dist = join(ROOT, "tools/fsm-atlas/dist");
  rmSync(dist, { recursive: true, force: true });
  mkdirSync(dist, { recursive: true });
  const site = join(ROOT, "tools/fsm-atlas/src/site");
  const hash = (f: string): string =>
    new Bun.CryptoHasher("sha256")
      .update(new Uint8Array(readFileSync(join(dist, f))))
      .digest("hex")
      .slice(0, 12);
  const result = await Bun.build({
    entrypoints: [join(site, "app.ts")],
    outdir: dist,
    minify: true,
    target: "browser",
  });
  if (!result.success) {
    for (const l of result.logs) console.error(l);
    process.exit(1);
  }
  cpSync(join(site, "style.css"), join(dist, "style.css"));
  // Pages caches assets for 10 minutes; content-hashed URLs keep a new page from loading an old script.
  const html = readFileSync(join(site, "index.html"), "utf8")
    .replace('href="style.css"', `href="style.css?v=${hash("style.css")}"`)
    .replace('src="app.js"', `src="app.js?v=${hash("app.js")}"`);
  if (!html.includes("style.css?v=") || !html.includes("app.js?v="))
    throw new Error("index.html: style.css or app.js reference not found");
  writeFileSync(join(dist, "index.html"), html);
  cpSync(join(site, "favicon.svg"), join(dist, "favicon.svg"));
  writeFileSync(join(dist, ".nojekyll"), "");
  const mods = join(ROOT, "tools/fsm-atlas/node_modules");
  const fontFiles: [string, string][] = [
    [
      "@fontsource-variable/ibm-plex-sans/files/ibm-plex-sans-latin-wght-normal.woff2",
      "plex-sans.woff2",
    ],
    ["@fontsource-variable/ibm-plex-sans/LICENSE", "plex-sans-LICENSE.txt"],
    [
      "@fontsource-variable/jetbrains-mono/files/jetbrains-mono-latin-wght-normal.woff2",
      "mono.woff2",
    ],
    ["@fontsource-variable/jetbrains-mono/LICENSE", "mono-LICENSE.txt"],
  ];
  mkdirSync(join(dist, "fonts"), { recursive: true });
  for (const [src, dst] of fontFiles)
    cpSync(join(mods, src), join(dist, "fonts", dst));
  return dist;
}

function writeSiteData(
  dist: string,
  machines: Machine[],
  svgs: Map<string, string>,
  report: CoverageReport,
  curiosities: Curiosity[],
  glossary: Term[],
  reviewed: ReadonlySet<string>,
  methods: ReadonlySet<string>,
): void {
  mkdirSync(join(dist, "data/m"), { recursive: true });
  mkdirSync(join(dist, "svg"), { recursive: true });
  const index = machines.map((m) => ({
    id: m.id,
    title: m.title,
    level: m.level,
    parent: m.parent,
    subsystem: m.subsystem,
    kind: m.kind,
    summary: m.summary,
    states: m.states.length,
    transitions: m.transitions.length,
    reviewed: isHub(m.id) ? null : reviewed.has(m.id),
    stateNames: m.states.flatMap((s) => [s.id, s.label]),
    functions: m.sources.map((s) => s.function),
  }));
  writeFileSync(join(dist, "data/index.json"), JSON.stringify(index));
  writeFileSync(join(dist, "data/coverage.json"), JSON.stringify(report));
  const functions = machines
    .flatMap((m) =>
      m.sources.map((s) => ({
        function: s.function,
        machine: m.id,
        machineTitle: m.title,
        file: s.file,
        evidence: s.basis,
        verified: methods.has(s.function),
      })),
    )
    .sort(
      (a, b) =>
        a.function.localeCompare(b.function) ||
        a.machineTitle.localeCompare(b.machineTitle),
    );
  writeFileSync(join(dist, "data/functions.json"), JSON.stringify(functions));
  const noted = machines.filter((m) => m.notes?.length || m.findings?.length);
  writeFileSync(
    join(dist, "data/notes.json"),
    JSON.stringify(
      noted.map((m) => ({
        id: m.id,
        title: m.title,
        subsystem: m.subsystem,
        notes: m.notes ?? [],
        findings: m.findings ?? [],
      })),
    ),
  );
  writeFileSync(join(dist, "data/glossary.json"), JSON.stringify(glossary));
  writeFileSync(
    join(dist, "data/curiosities.json"),
    JSON.stringify(curiosities),
  );
  for (const m of machines) {
    writeFileSync(join(dist, "data/m", `${m.id}.json`), JSON.stringify(m));
    writeFileSync(join(dist, "svg", `${m.id}.svg`), svgs.get(m.id) as string);
  }
}
