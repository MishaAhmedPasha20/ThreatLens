import { useState, useEffect } from "react";
import { ArrowLeft, Sparkles, History, Check, ScanSearch } from "lucide-react";
import {
  api,
  all,
  label,
  short,
  type Decision,
  type Report,
  type Item,
} from "./data";

type Source = {
  source: { body: string; path: string };
  digest: string;
  size: number;
};
export default function Review({
  base,
  item,
  refresh,
  back,
}: {
  base: string;
  item: Item;
  refresh: () => void;
  back: () => void;
}) {
  const path = base + "/findings/" + item.id;
  const [state, set] = useState<{
    source: Source;
    reports: Report[];
    reviews: Decision[];
  }>();
  const [error, fail] = useState(""),
    [busy, wait] = useState(false);
  const [chosen, select] = useState(0);
  const [revision, reload] = useState(0);
  useEffect(() => {
    let live = true;
    Promise.all([
      api<Source>(path + "/evidence"),
      all<{ id: string }>(path + "/investigations").then((ids) =>
        Promise.all(
          ids.map((x) => api<Report>(path + "/investigations/" + x.id)),
        ),
      ),
      all<Decision>(path + "/reviews"),
    ])
      .then(([source, reports, reviews]) => {
        if (live) set({ source, reports, reviews });
      })
      .catch((e) => {
        if (live) fail(e.message);
      });
    return () => {
      live = false;
    };
  }, [path, revision]);
  async function submit(route: string, body: unknown) {
    wait(true);
    fail("");
    try {
      await api(path + route, body);
      select(0);
      set(undefined);
      reload((x) => x + 1);
      refresh();
    } catch (e) {
      fail(String(e));
    } finally {
      wait(false);
    }
  }
  const investigation = state?.reports[chosen],
    result = investigation?.suggestion;
  return (
    <>
      <button className="link" onClick={back}>
        <ArrowLeft /> All findings
      </button>
      <h1>{item.path}</h1>
      {error && <p role="alert">{error}</p>}
      {!state && !error && <p>Loading evidence…</p>}
      {state && (
        <div className="split">
          <div className="stack">
            <section>
              <h2>
                <ScanSearch /> Source evidence
              </h2>
              <p>
                {item.tool} · {item.severity} · Line 1
              </p>
              <pre>{state.source.source.body}</pre>
              <details>
                <summary>Raw evidence · {state.source.size} bytes</summary>
                <code>{state.source.digest}</code>
              </details>
            </section>
            <section>
              <div className="between">
                <h2>
                  <Sparkles /> {investigation ? investigation.provider + " / " + investigation.model : "Investigation"}
                </h2>
                <button
                  disabled={busy}
                  onClick={() => submit("/investigations", {})}
                >
                  {investigation ? "Investigate again" : "Investigate"}
                </button>
              </div>
              {!investigation ? (
                <p>
                  Inspect the observation and request a suggestion. Human
                  review is required.
                </p>
              ) : (
                <>
                  <select
                    aria-label="Investigation history"
                    value={chosen}
                    onChange={(e) => select(+e.target.value)}
                  >
                    {state.reports.map((r, i) => (
                      <option key={r.id} value={i}>
                        {!i ? "Latest · " : ""}
                        {short(r.id)} · {r.state}
                      </option>
                    ))}
                  </select>
                  {result ? (
                    <>
                      <h3>
                        {label(result.disposition)} · {result.priority}
                      </h3>
                      <p>{result.reason}</p>
                      <p>{result.recommendation}</p>
                      <p>{result.uncertainty}</p>
                      <details>
                        <summary>
                          {result.evidence_ids.length} citations and tool
                          history
                        </summary>
                        {investigation.evidence
                          .filter((e) => result.evidence_ids.includes(e.id))
                          .map((e) => (
                            <p key={e.id}>
                              {e.kind} · <code>{e.digest}</code>
                            </p>
                          ))}
                        {investigation.calls.map((c, i) => (
                          <p key={i}>
                            {c.tool} · {c.outcome}
                          </p>
                        ))}
                      </details>
                    </>
                  ) : (
                    <p>No suggestion. Review required.</p>
                  )}
                </>
              )}
            </section>
          </div>
          <div className="stack">
            <section>
              <h2>
                <Check /> Human review
              </h2>
              {result && !chosen ? (
                <form
                  key={investigation.id + "-" + state.reviews.length}
                  onSubmit={(e) => {
                    e.preventDefault();
                    const data = Object.fromEntries(
                      new FormData(e.currentTarget),
                    );
                    const action =
                      data.priority === result.priority &&
                      data.disposition === result.disposition
                        ? "accept"
                        : "override";
                    submit("/reviews", {
                      ...data,
                      actor: "Local reviewer",
                      action,
                      seq: state.reviews.length + 1,
                      investigation: investigation.id,
                    });
                  }}
                >
                  <label>
                    Disposition
                    <select
                      name="disposition"
                      defaultValue={result.disposition}
                    >
                      {[
                        "supported",
                        "likely_false_positive",
                        "needs_review",
                        ...(result.disposition === "duplicate"
                          ? ["duplicate"]
                          : []),
                      ].map((x) => (
                        <option value={x} key={x}>
                          {label(x)}
                        </option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Priority
                    <select name="priority" defaultValue={result.priority}>
                      {[
                        "critical",
                        "high",
                        "medium",
                        "low",
                        "informational",
                      ].map((x) => (
                        <option key={x}>{x}</option>
                      ))}
                    </select>
                  </label>
                  <label>
                    Review note
                    <textarea
                      required
                      maxLength={512}
                      name="note"
                      placeholder="Explain your decision"
                    />
                  </label>
                  <p>
                    Saved as Local reviewer. Changing the suggestion records an
                    override. Decisions are permanent.
                  </p>
                  <button disabled={busy}>Save review</button>
                </form>
              ) : (
                <p>
                  Review the latest successful investigation to record a
                  decision.
                </p>
              )}
            </section>
            <section>
              <h2>
                <History /> Decision history
              </h2>
              {!state.reviews.length ? (
                <p>No decisions yet.</p>
              ) : (
                state.reviews.map((r) => (
                  <article key={r.seq}>
                    <b>
                      #{r.seq} · {r.action} · {label(r.disposition)}
                    </b>
                    <p>
                      {r.priority} · {r.created} UTC · {short(r.investigation)}
                    </p>
                    <p>{r.note}</p>
                  </article>
                ))
              )}
            </section>
          </div>
        </div>
      )}
    </>
  );
}
