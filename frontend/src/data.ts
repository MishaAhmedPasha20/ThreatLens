export type Snap = { id: string; digest: string; approved: boolean };
export type Job = {
  id: string;
  state: string;
  created: string;
  reason: string | null;
};
export type Run = {
  tool: string;
  status: string;
  count: number | null;
  version: string;
};
export type Item = {
  id: string;
  path: string;
  severity: string;
  tool: string;
  decision: string | null;
  priority: string | null;
  action: string | null;
  unresolved: boolean;
  suggestion: string | null;
};
export type Suggestion = {
  priority: string;
  disposition: string;
  reason: string;
  recommendation: string;
  uncertainty: string;
  evidence_ids: string[];
};
export type Report = {
  provider: "mock" | "ollama";
  model: string;
  id: string;
  state: string;
  suggestion: Suggestion | null;
  calls: { tool: string; outcome: string }[];
  evidence: { id: string; kind: string; digest: string }[];
};
export type Decision = {
  seq: number;
  actor: string;
  action: string;
  priority: string;
  disposition: string;
  note: string;
  created: string;
  investigation: string;
};
export type EventRow = {
  id: string;
  created: string;
  event: string;
  subject: string;
};
export type Evaluation = {
  status: string;
  cases: number;
  citations: number;
  valid: number;
  unauthorized_executions: number;
  digest: string;
  arms: {
    name: string;
    coverage: number;
    all_positive_recall: number;
    duplicate_accuracy: number;
    appropriate_abstention: number;
    precision: number | null;
    recall: number | null;
    missed: string[];
    abstentions: number;
  }[];
  limitations: string;
};
export async function api<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(
    "/api/v1" + path,
    body === undefined
      ? { cache: "no-store" }
      : {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify(body),
        },
  );
  if (!res.ok)
    throw new Error(
      res.status === 409
        ? "State changed. Refresh before trying again."
        : res.status === 422
          ? "Check your input and try again."
          : "Request failed (" +
            res.status +
            "). Check the backend and database migration.",
    );
  return res.json();
}
export function filtered(
  rows: Item[],
  term: string,
  scope: string,
  descending: boolean,
) {
  return rows
    .filter(
      (x) =>
        (scope === "all" ||
          (scope === "open"
            ? x.unresolved
            : scope === "reviewed"
              ? !!x.decision
              : scope === x.tool)) &&
        [x.path, x.severity, x.tool, x.decision, x.suggestion]
          .join(" ")
          .toLowerCase()
          .includes(term.trim().toLowerCase()),
    )
    .sort((x, y) => x.path.localeCompare(y.path) * (descending ? -1 : 1));
}
export function page<T>(rows: T[], index: number) {
  return rows.slice(index * 6, index * 6 + 6);
}
export const label = (s: string) => s.replaceAll("_", " ");
export const short = (id: string) => id.slice(0, 8);
export async function all<T>(route: string): Promise<T[]> {
  const result: T[] = [];
  for (let offset = 0; offset <= 10000; offset += 50) {
    const batch = await api<T[]>(route + "?limit=50&offset=" + offset);
    result.push(...batch);
    if (batch.length < 50) return result;
  }
  throw new Error("History exceeds the local pagination limit.");
}
