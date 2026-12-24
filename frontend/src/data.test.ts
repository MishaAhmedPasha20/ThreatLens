import { test, expect } from "vitest";
import { filtered, page, type Item } from "./data";
const rows: Item[] = ["z.py", "a.py"].map((path, i) => ({
  path,
  id: String(i),
  tool: i ? "osv" : "semgrep",
  decision: i ? "supported" : null,
  unresolved: !i,
  priority: null,
  action: null,
  severity: "INFO",
  suggestion: null,
}));
test("sorting preserves the input", () => {
  expect(filtered(rows, "", "all", false)[0].path).toBe("a.py");
  expect(rows[0].path).toBe("z.py");
});
test("scope and search intersect", () => {
  expect(filtered(rows, "Z.PY", "open", true)).toHaveLength(1);
  expect(filtered(rows, "z.py", "reviewed", false)).toHaveLength(0);
  expect(filtered(rows, "", "osv", false)).toEqual([rows[1]]);
});
test("pagination is disjoint", () => {
  expect(page([1, 2, 3, 4, 5, 6, 7], 1)).toEqual([7]);
});
