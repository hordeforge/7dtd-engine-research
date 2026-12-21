import { readdirSync, readFileSync, statSync } from "node:fs";
import { join, relative } from "node:path";

export const DOCS_ROOT = "docs";
const STATE_DIAGRAM = /```mermaid[\s\S]*?\bstateDiagram(?:-v2)?\b/;

export type Candidate = {
  file: string;
  signals: string[];
  slice: string;
  lines: number;
};

// The slice is the first folder under docs/. Root documents such as
// docs/INDEX.md belong to the meta slice.
export function sliceOf(file: string): string {
  const rel = file.replace(/\\/g, "/").replace(/^\.\//, "");
  if (!rel.startsWith(`${DOCS_ROOT}/`)) return "unassigned";
  const parts = rel.slice(DOCS_ROOT.length + 1).split("/");
  if (parts.length === 1) return "meta";
  return parts[0] || "unassigned";
}

function walk(dir: string, out: string[]): void {
  for (const name of readdirSync(dir).sort()) {
    const path = join(dir, name);
    if (statSync(path).isDirectory()) walk(path, out);
    else if (name.endsWith(".md")) out.push(path);
  }
}

export function scan(root: string): { all: string[]; candidates: Candidate[] } {
  const files: string[] = [];
  walk(join(root, DOCS_ROOT), files);
  const all = files
    .map((file) => relative(root, file).replace(/\\/g, "/"))
    .sort();
  const candidates: Candidate[] = all.map((file) => {
    const text = readFileSync(join(root, file), "utf8");
    const signals: string[] = [];
    if (STATE_DIAGRAM.test(text)) signals.push("state-diagram");
    return {
      file,
      signals,
      slice: sliceOf(file),
      lines: text.replace(/\r?\n$/, "").split(/\r?\n/).length,
    };
  });
  return { all, candidates };
}
