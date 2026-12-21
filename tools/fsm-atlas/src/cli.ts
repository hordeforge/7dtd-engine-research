import {
  existsSync,
  mkdirSync,
  readFileSync,
  readdirSync,
  statSync,
  writeFileSync,
} from "node:fs";
import { join, resolve } from "node:path";
import { DOCS_ROOT, scan, sliceOf } from "./scan";
import { type LedgerRow, type Machine, validateMachine } from "./schema";

export const ROOT = resolve(import.meta.dir, "../../..");
export const ATLAS = join(ROOT, "atlas");
export const BASELINE = join(ROOT, "workspace/outputs/baseline/methods.txt");

export type DocFile = { lines: number };

export function indexDocs(
  files: Iterable<[string, string]>,
): Map<string, DocFile> {
  const indexed = new Map<string, DocFile>();
  for (const [file, text] of files) {
    if (!file.startsWith(`${DOCS_ROOT}/`) || !file.endsWith(".md")) continue;
    indexed.set(file, {
      lines: text.replace(/\r?\n$/, "").split(/\r?\n/).length,
    });
  }
  return indexed;
}

// Method index from workspace/outputs/baseline/methods.txt. Each line is
// `Type::Method(args)`; the key is the text before the opening parenthesis.
export function loadBaseline(root = ROOT): Set<string> {
  const path = join(root, "workspace/outputs/baseline/methods.txt");
  if (!existsSync(path)) return new Set();
  const methods = new Set<string>();
  for (const line of readFileSync(path, "utf8").split(/\r?\n/)) {
    const i = line.indexOf("(");
    if (i > 0) methods.add(line.slice(0, i));
  }
  return methods;
}

export function validateSources(
  m: Machine,
  docs: ReadonlyMap<string, DocFile>,
  methods: ReadonlySet<string>,
): string[] {
  const errors: string[] = [];
  for (const source of m.sources ?? []) {
    if (source.basis !== "source") {
      errors.push(`source basis must be "source": ${source.function}`);
    }
    if (typeof source.file !== "string" || !docs.has(source.file)) {
      errors.push(
        `source file must be a corpus document under docs/: ${source.file ?? "missing"}`,
      );
    }
    if (typeof source.function !== "string" || !methods.has(source.function)) {
      errors.push(
        `source function not found in workspace/outputs/baseline/methods.txt: ${source.function ?? "missing"}`,
      );
    }
  }
  for (const transition of m.transitions ?? []) {
    const at = `transition ${transition.from} -> ${transition.to}`;
    if (transition.src === undefined) {
      errors.push(`${at} needs a source reference`);
      continue;
    }
    const ref = /^(docs\/[^/:\s]+\/[^:\s]+\.md):([1-9]\d*)$/.exec(
      transition.src,
    );
    if (!ref) {
      errors.push(`invalid transition source reference: ${transition.src}`);
      continue;
    }
    const lines = docs.get(ref[1])?.lines;
    if (lines === undefined)
      errors.push(`transition source file not found: ${ref[1]}`);
    else if (Number(ref[2]) > lines)
      errors.push(
        `transition source reference past end of file: ${transition.src}`,
      );
  }
  return errors;
}

export function loadMachines(
  sourceFiles = scan(ROOT).all,
  scope?: string,
): { machines: Machine[]; errors: string[]; broken: Set<string> } {
  const broken = new Set<string>();
  const machines: Machine[] = [];
  const errors: string[] = [];
  const dataDir = join(ATLAS, "data");
  if (!existsSync(dataDir))
    return { machines, errors: ["atlas data directory missing"], broken };

  const docs = indexDocs(
    sourceFiles.map((file) => [file, readFileSync(join(ROOT, file), "utf8")]),
  );
  const methods = loadBaseline();
  if (!existsSync(BASELINE))
    errors.push(
      "baseline methods list missing: workspace/outputs/baseline/methods.txt",
    );

  type Entry = { m: Machine; path: string; slice: string; errs: string[] };
  type ScopedError = { slice: string; message: string };
  const entries: Entry[] = [];
  const scopedErrors: ScopedError[] = [];
  for (const slice of readdirSync(dataDir).sort()) {
    const sliceDir = join(dataDir, slice);
    if (!statSync(sliceDir).isDirectory()) continue;
    for (const f of readdirSync(sliceDir).sort()) {
      if (!f.endsWith(".json")) continue;
      const path = `atlas/data/${slice}/${f}`;
      try {
        const m = JSON.parse(readFileSync(join(ROOT, path), "utf8")) as Machine;
        const errs = validateMachine(m);
        if (m.id !== f.slice(0, -5))
          errs.push(`id ${m.id} must equal the file name`);
        if (m.subsystem !== slice)
          errs.push(
            `subsystem ${m.subsystem} must equal the directory ${slice}`,
          );
        errs.push(...validateSources(m, docs, methods));
        entries.push({ m, path, slice, errs });
        machines.push(m);
      } catch (err) {
        scopedErrors.push({
          slice,
          message: `${path}: ${(err as Error).message}`,
        });
      }
    }
  }

  for (const entry of entries) {
    if (entry.errs.length) broken.add(entry.m.id);
  }

  const ids = new Map<string, Entry>();
  const duplicateErrors: { slices: string[]; message: string }[] = [];
  for (const entry of entries) {
    if (typeof entry.m.id !== "string") continue;
    const prior = ids.get(entry.m.id);
    if (prior) {
      duplicateErrors.push({
        slices: [prior.slice, entry.slice],
        message: `duplicate machine id ${entry.m.id}`,
      });
    } else {
      ids.set(entry.m.id, entry);
    }
  }
  if (!scope && !ids.has("dedicated-server"))
    errors.push("dedicated-server root machine missing");

  for (const entry of entries) {
    const m = entry.m;
    if (m.id === "dedicated-server") {
      if (m.level !== 0) entry.errs.push("dedicated-server must be level 0");
      if (m.parent !== null)
        entry.errs.push("dedicated-server must have a null parent");
    } else {
      if (m.level === 0)
        entry.errs.push("only dedicated-server may be level 0");
      if (m.parent === null || m.parent === undefined) {
        entry.errs.push("only dedicated-server may have a null parent");
      } else {
        const parent = ids.get(m.parent);
        if (!parent) {
          if (!scope) entry.errs.push(`parent ${m.parent} does not exist`);
        } else if (parent.m.level >= m.level) {
          entry.errs.push(`parent ${m.parent} must have a lower level`);
        }
      }
    }
    for (const s of m.states ?? []) {
      if (s.machine && !ids.has(s.machine))
        entry.errs.push(`state ${s.id} links to missing machine ${s.machine}`);
    }
    if (entry.errs.length) broken.add(m.id);
  }

  const includeSlice = (slice: string): boolean => !scope || scope === slice;
  for (const se of scopedErrors)
    if (includeSlice(se.slice)) errors.push(se.message);
  for (const entry of entries) {
    if (!includeSlice(entry.slice)) continue;
    for (const err of entry.errs) errors.push(`${entry.path}: ${err}`);
  }
  for (const dup of duplicateErrors) {
    if (!scope || dup.slices.includes(scope)) errors.push(dup.message);
  }
  return { machines, errors, broken };
}

export function loadLedger(): { rows: LedgerRow[]; errors: string[] } {
  const rows: LedgerRow[] = [];
  const errors: string[] = [];
  const dir = join(ATLAS, "coverage");
  if (!existsSync(dir)) return { rows, errors };
  for (const f of readdirSync(dir).sort()) {
    if (!f.endsWith(".json")) continue;
    const slice = f.slice(0, -5);
    try {
      const entries = JSON.parse(
        readFileSync(join(dir, f), "utf8"),
      ) as LedgerRow[];
      if (!Array.isArray(entries)) throw new Error("expected an array");
      for (const row of entries) {
        if (typeof row?.file !== "string") {
          errors.push(`coverage/${f}: row needs a file`);
        } else {
          const fileSlice = sliceOf(row.file);
          if (fileSlice !== slice)
            errors.push(`coverage/${f}: ${row.file} belongs to ${fileSlice}`);
          rows.push(row);
        }
      }
    } catch (err) {
      errors.push(`coverage/${f}: ${(err as Error).message}`);
    }
  }
  return { rows, errors };
}

export function loadReviewed(): { ids: Set<string>; errors: string[] } {
  const path = join(ATLAS, "reviewed.json");
  if (!existsSync(path)) return { ids: new Set(), errors: [] };
  try {
    const data = JSON.parse(readFileSync(path, "utf8")) as unknown;
    if (!Array.isArray(data) || data.some((id) => typeof id !== "string")) {
      return {
        ids: new Set(),
        errors: ["reviewed.json: must be an array of machine ids"],
      };
    }
    return { ids: new Set(data), errors: [] };
  } catch (err) {
    return {
      ids: new Set(),
      errors: [`reviewed.json: ${(err as Error).message}`],
    };
  }
}

if (import.meta.main) {
  const cmd = process.argv[2];
  if (cmd === "scan") {
    const { all, candidates } = scan(ROOT);
    const bySlice = new Map<
      string,
      { docs: number; lines: number; diagrams: number }
    >();
    for (const c of candidates) {
      const current = bySlice.get(c.slice) ?? {
        docs: 0,
        lines: 0,
        diagrams: 0,
      };
      current.docs += 1;
      current.lines += c.lines;
      if (c.signals.includes("state-diagram")) current.diagrams += 1;
      bySlice.set(c.slice, current);
    }
    const out = join(ROOT, ".scratch/fsm-atlas/candidates");
    mkdirSync(out, { recursive: true });
    for (const [slice, c] of [...bySlice].sort()) {
      const list = candidates.filter((x) => x.slice === slice);
      writeFileSync(
        join(out, `${slice}.tsv`),
        `${list.map((x) => `${x.file}\t${x.signals.join(",") || "-"}\t${x.lines}`).join("\n")}\n`,
      );
      console.log(
        `${slice}\t${c.docs} docs\t${c.lines} lines\t${c.diagrams} with state diagrams`,
      );
    }
    const diagrams = candidates.filter((c) =>
      c.signals.includes("state-diagram"),
    ).length;
    console.log(
      `${candidates.length} corpus documents across ${bySlice.size} slices; ${diagrams} contain state diagrams`,
    );
    console.log(
      `list: ${candidates.length} of ${all.length} documents written to ${out}`,
    );
  } else if (cmd === "validate") {
    const only = process.argv[3];
    const { machines, errors } = loadMachines(scan(ROOT).all, only);
    const shown = [...errors];
    if (only && !machines.some((m) => m.subsystem === only)) {
      shown.push(`no machines found in atlas/data/${only}`);
    }
    for (const e of shown) console.error(e);
    console.log(
      `${machines.length} machines, ${only ? `${shown.length} errors in ${only}` : `${shown.length} errors`}`,
    );
    process.exit(shown.length ? 1 : 0);
  } else {
    const { main } = await import("./build");
    await main(cmd, process.argv.slice(3));
  }
}
