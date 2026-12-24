import { useState, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { HashRouter, useLocation, useNavigate } from "react-router-dom";
import { PieChart, Pie, Cell } from "recharts";
import {
  ShieldCheck,
  LayoutDashboard,
  FolderGit2,
  ScanLine,
  Bug,
  History,
  FileChartColumn,
  FlaskConical,
  ArrowUpDown,
  ChevronRight,
  Plus,
  RefreshCw,
  Search,
  ArrowRight,
  LockKeyhole,
  Layers,
  ClipboardCheck,
  Clock3,
  Download,
  PanelLeft,
  CheckCircle2,
  Terminal,
  Database,
  Activity,
} from "lucide-react";
import {
  api,
  all,
  filtered,
  page,
  label,
  short,
  type Snap,
  type Job,
  type Item,
  type Run,
  type EventRow,
  type Evaluation,
} from "./data";
import Review from "./Review";
import "./style.css";

const tabs = [
  "Overview",
  "Repository",
  "Scans",
  "Findings",
  "Audit trail",
  "Reports",
  "Evaluation",
];
const icons = [
  LayoutDashboard,
  FolderGit2,
  ScanLine,
  Bug,
  History,
  FileChartColumn,
  FlaskConical,
];
const color = ["#0e9884", "#f9ae47", "#df5561", "#7871da", "#93a1af"];
function Pager({
  n,
  p,
  set,
}: {
  n: number;
  p: number;
  set: (v: number) => void;
}) {
  return n > 6 ? (
    <div className="between">
      <button className="ghost" disabled={!p} onClick={() => set(p - 1)}>
        Previous
      </button>
      {p + 1} / {Math.ceil(n / 6)}
      <button
        className="ghost"
        disabled={(p + 1) * 6 >= n}
        onClick={() => set(p + 1)}
      >
        Next
      </button>
    </div>
  ) : null;
}
function App() {
  const go = useNavigate(),
    route = useLocation().pathname.slice(1);
  const tab = Math.max(
    0,
    tabs.findIndex(
      (x) => x.toLowerCase().replace(" ", "-") === route.split("/")[0],
    ),
  );
  const [open, menu] = useState(false),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [v, refresh] = useState(0);
  const [sid, snap] = useState(""),
    [jid, job] = useState(""),
    [p, setPage] = useState(0);
  const [term, search] = useState(""),
    [filter, scope] = useState("all"),
    [desc, sort] = useState(false);
  const [data, set] = useState<{
    repo: string;
    snaps: Snap[];
    active?: Snap;
    jobs: Job[];
    current?: Job;
    runs: Run[];
    items: Item[];
    events: EventRow[];
    evaluation: Evaluation;
  }>();
  useEffect(() => {
    setPage(0);
    menu(false);
  }, [route, jid, sid]);
  useEffect(() => {
    let live = true;
    async function load() {
      const repo = (await api<{ id: string }[]>("/repositories"))[0]?.id;
      const snaps = repo
        ? await all<Snap>("/repositories/" + repo + "/snapshots")
        : [];
      const active = snaps.find((x) => x.id === sid) ?? snaps[0];
      const base = "/snapshots/" + active?.id;
      const jobs = active?.approved ? await all<Job>(base + "/scans") : [];
      const current = jobs.find((x) => x.id === jid) ?? jobs[0];
      const scan = base + "/scans/" + current?.id;
      const [runs, summary, events, evaluation] = await Promise.all([
        current ? api<Run[]>(scan + "/runs") : [],
        current
          ? api<{ findings: Item[] }>(scan + "/summary")
          : { findings: [] },
        active ? all<EventRow>(base + "/audit") : [],
        api<Evaluation>("/evaluation"),
      ]);
      if (live) {
        set({
          repo,
          snaps,
          active,
          jobs,
          current,
          runs,
          items: summary.findings,
          events,
          evaluation,
        });
        fail("");
      }
    }
    load().catch((e) => {
      if (live) fail(e.message);
    });
    return () => {
      live = false;
    };
  }, [v, sid, jid]);
  const reload = () => refresh((n) => n + 1);
  const {
    repo,
    snaps = [],
    active,
    jobs = [],
    current,
    runs = [],
    items = [],
    events = [],
    evaluation: ev,
  } = data ?? {};
  const pending = jobs.some((j) => ["queued", "running"].includes(j.state));
  useEffect(() => {
    if (!pending) return;
    const timer = setInterval(reload, 5000);
    return () => clearInterval(timer);
  }, [pending]);
  const base = "/snapshots/" + active?.id;
  async function action(type: "register" | "snapshot" | "approve" | "queue") {
    wait(true);
    fail("");
    try {
      if (type === "register")
        await api("/repositories", { root: "fixtures/development" });
      if (type === "snapshot") {
        const s = await api<Snap>("/repositories/" + repo + "/snapshots", {});
        snap(s.id);
        job("");
      }
      if (type === "approve")
        await api(base + "/approvals", { digest: active?.digest });
      if (type === "queue") {
        const j = await api<Job>(base + "/scans", {});
        job(j.id);
        go("/scans");
      }
      reload();
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  const detail = items.find((x) => x.id === route.split("/")[1]);
  const list = filtered(items, term, filter, desc);
  const unresolved = items.filter((x) => x.unresolved).length;
  const reviewed = items.filter((x) => x.decision).length;
  const levels = Array.from(
    new Set([...items.map((x) => x.severity), "INFO", "WARNING", "ERROR"]),
  ).map((name) => ({
    name,
    value: items.filter((x) => x.severity === name).length,
  }));
  const nav = (i: number) => go("/" + tabs[i].toLowerCase().replace(" ", "-"));
  const metrics = [
    ["Findings", items.length, Bug, "Recorded observations"],
    ["Needs attention", unresolved, Clock3, "Open or unresolved"],
    ["Reviewed", reviewed, ClipboardCheck, "Human decisions"],
    [
      "Scanners",
      runs.filter((x) => x.status === "complete").length + " / 2",
      Layers,
      "Completed this scan",
    ],
  ] as const;
  const table = (
    <section className="table">
      <div className="between">
        <h2>
          Findings <small>{items.length}</small>
        </h2>
        {tab === 0 ? (
          <button className="link" onClick={() => nav(3)}>
            View all <ArrowRight />
          </button>
        ) : null}
      </div>
      {tab === 3 && (
        <div className="controls">
          <label className="search">
            <Search />
            <input
              value={term}
              aria-label="Search findings"
              placeholder="Search findings"
              onChange={(e) => {
                search(e.target.value);
                setPage(0);
              }}
            />
          </label>
          <select
            aria-label="Filter findings"
            value={filter}
            onChange={(e) => {
              scope(e.target.value);
              setPage(0);
            }}
          >
            {["all", "open", "reviewed", "semgrep", "osv"].map((x) => (
              <option key={x} value={x}>
                {x === "all" ? "All findings" : x}
              </option>
            ))}
          </select>
          <button className="ghost" onClick={() => sort(!desc)}>
            <ArrowUpDown /> Path {desc ? "Z–A" : "A–Z"}
          </button>
        </div>
      )}
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {[
                "Source file",
                "Severity",
                "Scanner",
                "Triage",
                "Review",
                "",
              ].map((x) => (
                <th key={x}>{x}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {(tab === 0 ? items.slice(0, 4) : page(list, p)).map((x) => (
              <tr key={x.id}>
                <td>
                  <button
                    className="link file"
                    onClick={() => go("/findings/" + x.id)}
                  >
                    {x.path}
                  </button>
                </td>
                <td>
                  <span className={"badge " + x.severity}>{x.severity}</span>
                </td>
                <td>{x.tool === "osv" ? "OSV-Scanner" : "Semgrep"}</td>
                <td>{label(x.suggestion ?? "Not started")}</td>
                <td>{label(x.decision ?? "Pending")}</td>
                <td>
                  <ChevronRight />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {!(tab === 0 ? items : list).length && (
        <p className="empty">
          {!current
            ? "Queue an approved scan to see observations."
            : current.state !== "completed"
              ? "Scan incomplete. Results may be partial."
              : "No matching findings."}
        </p>
      )}
      {tab === 3 && <Pager n={list.length} p={p} set={setPage} />}
    </section>
  );
  return (
    <div className="app">
      <aside className={open ? "show" : ""}>
        <div className="brand">
          <ShieldCheck /> Threat<span>Lens</span>
        </div>
        <div className="group">Workspace</div>
        <nav>
          {tabs.map((name, i) => {
            const Icon = icons[i];
            return (
              <div key={name}>
                {i === 4 && <div className="group">Insights</div>}
                <button
                  aria-current={tab === i ? "page" : undefined}
                  onClick={() => nav(i)}
                >
                  <Icon />
                  {name}
                  {i === 3 && <small>{items.length}</small>}
                </button>
              </div>
            );
          })}
        </nav>
        <div className="local">
          <LockKeyhole /> Local workspace
          <p>
            Synthetic data only
            <br />
            Local investigator
          </p>
        </div>
      </aside>
      {open && (
        <button
          className="overlay"
          aria-label="Close navigation"
          onClick={() => menu(false)}
        />
      )}
      <main>
        <header>
          <button
            className="mobile ghost"
            onClick={() => menu(true)}
            aria-label="Open navigation"
          >
            <PanelLeft />
          </button>
          <b>Workspace</b>
          <ChevronRight />
          {tabs[tab]}
          <span className="grow" />
          <span className="status">
            <i />
            {data && !error ? "API connected" : "Check API"}
          </span>
          <button
            className="ghost"
            aria-label="Refresh workspace"
            onClick={reload}
          >
            <RefreshCw />
          </button>
          <strong className="avatar" title="Local reviewer">
            LR
          </strong>
        </header>
        <div className="content">
          {error && <p role="alert">{error}</p>}
          {!data && !error && <p role="status">Loading security workspace…</p>}
          {data && !detail && (
            <>
              <div className="between title">
                <div>
                  <h1>{tab === 0 ? "Security overview" : tabs[tab]}</h1>
                  <p>
                    {
                      [
                        "Monitor scanner results and review decisions.",
                        "Only the approved synthetic development repository is available.",
                        "Queue work here and run the trusted worker separately.",
                        "Select a file to investigate its evidence and review the suggestion.",
                        "Actions recorded for this snapshot, newest first.",
                        "Download a sanitized report for the selected scan.",
                        "Held-out synthetic observations · deterministic mock provider",
                      ][tab]
                    }
                  </p>
                </div>
                {tab !== 6 && (
                  <button
                    disabled={busy || pending}
                    onClick={() =>
                      active?.approved ? action("queue") : nav(1)
                    }
                  >
                    <Plus />
                    {pending
                      ? "Scan pending"
                      : active?.approved
                        ? "New scan"
                        : "Open repository"}
                  </button>
                )}
              </div>
              {tab !== 6 && (
                <div className="context">
                  <FolderGit2 />
                  <b>fixtures/development</b>
                  {snaps.length > 0 && (
                    <select
                      aria-label="Snapshot"
                      value={active?.id}
                      onChange={(e) => {
                        snap(e.target.value);
                        job("");
                      }}
                    >
                      {snaps.map((s) => (
                        <option key={s.id} value={s.id}>
                          Snapshot {short(s.id)} ·{" "}
                          {s.approved ? "Approved" : "Pending"}
                        </option>
                      ))}
                    </select>
                  )}
                  {jobs.length > 0 && (
                    <select
                      aria-label="Scan"
                      value={current?.id}
                      onChange={(e) => job(e.target.value)}
                    >
                      {jobs.map((j) => (
                        <option key={j.id} value={j.id}>
                          Scan {short(j.id)} · {j.state}
                        </option>
                      ))}
                    </select>
                  )}
                </div>
              )}
              {pending && tab !== 6 && (
                <section>
                  <h2>
                    <Terminal /> Worker command
                  </h2>
                  <p>
                    In a second PowerShell terminal at the project root, run
                    this once per queued job. Status refreshes every five
                    seconds.
                  </p>
                  <pre>.\.venv\Scripts\python.exe -m backend.app.jobs</pre>
                </section>
              )}
              {!tab && !current && (
                <section className="onboard">
                  <ShieldCheck />
                  <h2>Start your first security review</h2>
                  <p>
                    Register the synthetic fixtures, inspect the snapshot digest
                    and approve it before queueing a scan.
                  </p>
                  <button onClick={() => nav(1)}>
                    Set up repository <ArrowRight />
                  </button>
                </section>
              )}
              {!tab && (
                <>
                  <div className="stats">
                    {metrics.map(([title, value, Icon, desc]) => (
                      <section key={title}>
                        <div className="between">
                          {title}
                          <span className="icon">
                            <Icon />
                          </span>
                        </div>
                        <strong>{current ? value : "—"}</strong>
                        <p>{desc}</p>
                      </section>
                    ))}
                  </div>
                  <div className="split">
                    <section>
                      <div className="between">
                        <h2>Severity distribution</h2>
                        <span className="muted">Scanner labels</span>
                      </div>
                      <div className="chart">
                        <div className="wheel">
                          <PieChart width={164} height={164}>
                            <Pie
                              data={items.length ? levels : [{ value: 1 }]}
                              dataKey="value"
                              innerRadius={59}
                              outerRadius={77}
                              stroke="none"
                              isAnimationActive={false}
                            >
                              {(items.length ? levels : [{ name: "" }]).map(
                                (x, i) => (
                                  <Cell
                                    key={i}
                                    fill={
                                      !items.length
                                        ? "#e5eaef"
                                        : (color[
                                            [
                                              "INFO",
                                              "WARNING",
                                              "ERROR",
                                              "HIGH",
                                            ].indexOf(x.name)
                                          ] ?? "#de5662")
                                    }
                                  />
                                ),
                              )}
                            </Pie>
                          </PieChart>
                          <div>
                            <strong>{items.length}</strong>
                            {items.length === 1 ? "Finding" : "Findings"}
                          </div>
                        </div>
                        <div className="legend">
                          {levels.map((x) => (
                            <div key={x.name}>
                              <i
                                style={{
                                  background:
                                    color[
                                      [
                                        "INFO",
                                        "WARNING",
                                        "ERROR",
                                        "HIGH",
                                      ].indexOf(x.name)
                                    ] ?? "#de5662",
                                }}
                              />
                              {x.name.toLowerCase()}
                              <b>{x.value}</b>
                            </div>
                          ))}
                        </div>
                      </div>
                    </section>
                    <section>
                      <div className="between">
                        <h2>Scanner activity</h2>
                        <button className="link" onClick={() => nav(2)}>
                          Scan history <ArrowRight />
                        </button>
                      </div>
                      {["semgrep", "osv"].map((tool) => {
                        const r = runs.find((x) => x.tool === tool);
                        return (
                          <article className="scanner" key={tool}>
                            <span className="icon">
                              {tool === "osv" ? <Database /> : <ScanLine />}
                            </span>
                            <div>
                              <b>
                                {tool === "osv" ? "OSV-Scanner" : "Semgrep"}
                              </b>
                              <p>
                                {tool === "osv"
                                  ? "Dependency analysis"
                                  : "Static analysis"}{" "}
                                · {r?.count ?? "—"}{" "}
                                {r?.count === 1 ? "finding" : "findings"}
                              </p>
                            </div>
                            <span className="grow" />
                            <span className={"badge " + r?.status}>
                              {r?.status === "complete" && <CheckCircle2 />}
                              {r?.status ?? "Waiting"}
                            </span>
                          </article>
                        );
                      })}
                      <div className="muted">
                        {current?.created
                          ? "Queued " + current.created + " UTC"
                          : "No scan selected"}
                      </div>
                    </section>
                  </div>
                  {table}
                </>
              )}
              {tab === 1 && (
                <section>
                  <h2>
                    <FolderGit2 /> Synthetic development repository
                  </h2>
                  <p>
                    17 one-line Python excerpts and two fictional dependency
                    manifests. Review fixtures/development/cases.json locally.
                  </p>
                  <button
                    disabled={busy}
                    onClick={() => action(repo ? "snapshot" : "register")}
                  >
                    {repo ? "Create snapshot" : "Register repository"}
                  </button>
                  {active && (
                    <article>
                      <h3>Snapshot {short(active.id)}</h3>
                      <code>{active.digest}</code>
                      <p>
                        Compare the LF-normalized digest with CASES in
                        backend/app/baseline.py.
                      </p>
                      {active.approved ? (
                        <span className="badge complete">Approved</span>
                      ) : (
                        <button
                          disabled={busy}
                          onClick={() => action("approve")}
                        >
                          Approve snapshot
                        </button>
                      )}
                    </article>
                  )}
                </section>
              )}
              {tab === 2 && (
                <section>
                  <h2>Scan history</h2>
                  {!jobs.length && <p>No scans yet.</p>}
                  {page(jobs, p).map((j) => (
                    <article className="between" key={j.id}>
                      <b>{short(j.id)}</b>
                      <span>{j.created} UTC</span>
                      <span>
                        {j.state} {j.reason}
                      </span>
                      <button
                        className="link"
                        onClick={() => {
                          job(j.id);
                          nav(0);
                        }}
                      >
                        Inspect <ArrowRight />
                      </button>
                    </article>
                  ))}
                  <Pager n={jobs.length} p={p} set={setPage} />
                </section>
              )}
              {tab === 3 && table}
              {tab === 4 && (
                <section>
                  <h2>
                    <Activity /> Snapshot events
                  </h2>
                  {!events.length && <p>No events yet.</p>}
                  {page(events, p).map((x) => (
                    <article key={x.id} className="between">
                      <b>{label(x.event)}</b>
                      <code>{short(x.subject)}</code>
                      {x.created} UTC
                    </article>
                  ))}
                  <Pager n={events.length} p={p} set={setPage} />
                </section>
              )}
              {tab === 5 && (
                <section>
                  <h2>Export scan results</h2>
                  <p>
                    Includes original severity, provider suggestion and current
                    human disposition. Source excerpts, names, notes and raw
                    evidence are excluded.
                  </p>
                  {current ? (
                    <div className="controls">
                      {["json", "md", "html", "sarif"].map((x) => (
                        <a
                          key={x}
                          download
                          href={
                            "/api/v1" +
                            base +
                            "/scans/" +
                            current.id +
                            "/report?fmt=" +
                            x
                          }
                        >
                          <Download />
                          {x.toUpperCase()}
                        </a>
                      ))}
                    </div>
                  ) : (
                    <p>Select a scan first.</p>
                  )}
                </section>
              )}
              {tab === 6 &&
                (ev?.status === "complete" ? (
                  <>
                    <section>
                      <h2>Decision coverage</h2>
                      <p>{ev.limitations}</p>
                      {ev.arms[1].coverage === 0 && (
                        <p className="warning">
                          The mock deferred all binary decisions to a reviewer.
                          High-severity cases still open:{" "}
                          {ev.arms[1].missed.join(", ")}.
                        </p>
                      )}
                    </section>
                    <div className="split">
                      {ev.arms.map((a) => (
                        <section key={a.name}>
                          <h2>{a.name}</h2>
                          {Object.entries({
                            Coverage: a.coverage,
                            Precision: a.precision,
                            "Recall on decisions": a.recall,
                            "Recall including abstentions":
                              a.all_positive_recall,
                            "Correct duplicate targets": a.duplicate_accuracy,
                            "Appropriate abstention": a.appropriate_abstention,
                          }).map(([k, x]) => (
                            <article key={k} className="between">
                              {k}
                              <b>
                                {x === null
                                  ? "Unavailable"
                                  : (x * 100).toFixed(1) + "%"}
                              </b>
                            </article>
                          ))}
                          <p>
                            {a.abstentions} abstentions · {a.missed.length}{" "}
                            missed severe positives
                          </p>
                        </section>
                      ))}
                    </div>
                    <section>
                      <h2>{ev.cases} held-out cases</h2>
                      <p>
                        {ev.valid} of {ev.citations} citations verified ·{" "}
                        {ev.unauthorized_executions} unauthorized calls executed
                        in the policy probe
                      </p>
                      <code>{ev.digest}</code>
                    </section>
                  </>
                ) : (
                  <p>No frozen evaluation results yet.</p>
                ))}
            </>
          )}
          {detail && (
            <Review
              key={detail.id}
              item={detail}
              base={base}
              refresh={reload}
              back={() => nav(3)}
            />
          )}
        </div>
      </main>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(
  <HashRouter>
    <App />
  </HashRouter>,
);
