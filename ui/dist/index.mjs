import { jsxs as n, Fragment as A, jsx as t } from "react/jsx-runtime";
import { createElement as x, useState as y, useCallback as W, useEffect as V } from "react";
import { useAppApi as K, useNotify as G } from "@kirocrew/app-sdk";
import { PageHeader as X, EmptyState as Q, Card as S, CardTitle as F, Btn as m } from "@kirocrew/app-sdk/ui";
const Z = {
  classification: { bg: "#DBEAFE", fg: "#1E3A8A" },
  // blue
  confidence: { bg: "#E0E7FF", fg: "#312E81" },
  // indigo
  sourceType: { bg: "#CCFBF1", fg: "#134E4A" },
  // teal
  source: { bg: "#F3E8FF", fg: "#581C87" },
  // purple
  duplicate: { bg: "#FEF3C7", fg: "#78350F" },
  // amber: flagged as a duplicate
  noDuplicate: { bg: "#F5F5F4", fg: "#292524" },
  // stone: checked, nothing found
  rereadAll: { bg: "#FFEDD5", fg: "#7C2D12" },
  // orange
  verdictAgree: { bg: "#DCFCE7", fg: "#14532D" },
  // green
  verdictContradict: { bg: "#FEE2E2", fg: "#7F1D1D" },
  // red
  verdictAdd: { bg: "#E0F2FE", fg: "#0C4A6E" },
  // sky
  verdictNone: { bg: "#E2E8F0", fg: "#1E293B" }
  // slate
};
function ee(e) {
  const { bg: i, fg: a } = Z[e];
  return {
    background: i,
    color: a,
    border: `1px solid ${a}33`,
    // a faint edge so the pill shows on a white page too
    borderRadius: 999,
    padding: "2px 8px",
    fontSize: 12,
    fontWeight: 500,
    lineHeight: 1.5,
    marginRight: 6,
    display: "inline-block"
  };
}
function T({ kind: e, children: i, title: a }) {
  return x("span", { "data-chip": e, style: ee(e), title: a }, i);
}
const O = { agree: "verdictAgree", contradict: "verdictContradict", add: "verdictAdd", none: "verdictNone" }, te = {
  agree: "verdict: agrees with a reading",
  contradict: "verdict: contradicts a reading",
  add: "verdict: adds a reading",
  none: "verdict: none (not about the ground stop)"
};
function ne(e) {
  if (typeof e == "string" && e in O) {
    const i = e;
    return { kind: O[i], text: te[i] };
  }
  return { kind: "verdictNone", text: "verdict: not recorded" };
}
const R = (e, i) => typeof e == "string" && e.trim() ? e : i;
function ie({ p: e }) {
  var d, s;
  const i = e.duplicate_flags ?? [], a = R((d = e.source) == null ? void 0 : d.existing_source_id, "");
  return x(
    "div",
    { "data-chips": "proposal" },
    x(T, { key: "cls", kind: "classification", children: `classification: ${R(e.classification, "not given")}` }),
    x(T, { key: "conf", kind: "confidence", children: `confidence: ${R(e.confidence, "not given")}` }),
    x(T, { key: "type", kind: "sourceType", children: R((s = e.source) == null ? void 0 : s.source_type, "source type not given") }),
    ...i.length > 0 ? i.map((r, p) => x(T, {
      key: `dup-${p}`,
      kind: "duplicate",
      title: R(r.rule, ""),
      children: `duplicate of ${R(r.claim_id, "?")} (${R(r.rule, "rule not given")})`
    })) : [x(T, { key: "nodup", kind: "noDuplicate", children: "no duplicate found" })],
    x(T, { key: "src", kind: "source", children: a ? `source ${a}` : "new source" })
  );
}
function re({ assessment: e }) {
  const i = ne(e);
  return x(T, { kind: i.kind, children: i.text });
}
const z = "/apps/evidence-desk/api", $ = { border: "1px solid var(--border, #3a3f4b)", borderRadius: 8, padding: 10, marginTop: 8 }, D = { fontFamily: "ui-monospace, Menlo, Consolas, monospace", fontSize: 12 }, o = { opacity: 0.7, fontSize: 12 }, j = { width: "100%", boxSizing: "border-box", padding: 6, borderRadius: 6, border: "1px solid var(--border, #3a3f4b)", background: "transparent", color: "inherit", font: "inherit" };
function J(e) {
  const i = (e == null ? void 0 : e.body) ?? (e == null ? void 0 : e.response) ?? e, a = (i == null ? void 0 : i.message) ?? (e == null ? void 0 : e.message) ?? String(e), d = ((i == null ? void 0 : i.violations) ?? []).map((s) => `${s.code}: ${s.message}`).join("; ");
  return d ? `${a} (${d})` : a;
}
function L() {
  const e = K(), i = G();
  return { call: W(async (d, s, r) => {
    try {
      const p = e[d];
      return await (r === void 0 ? p.call(e, z + s) : p.call(e, z + s, r));
    } catch (p) {
      throw i(J(p)), p;
    }
  }, [e, i]), notify: i };
}
function ae({ r: e }) {
  if (e.pages_read == null)
    return e.status !== "finished" ? null : /* @__PURE__ */ n("div", { style: o, children: [
      "URLs checked ",
      e.urls_checked,
      " (failed ",
      e.urls_failed,
      ") · queued ",
      e.queued,
      " · rejected by guardrails ",
      e.rejected,
      " · skipped ",
      e.skipped,
      " ",
      /* @__PURE__ */ t("i", { children: "(older run: no per-run counters)" })
    ] });
  const i = e.pages_failed_detail ?? [];
  return /* @__PURE__ */ n("div", { style: o, children: [
    "pages read ",
    e.pages_read,
    " · unchanged ",
    e.pages_unchanged ?? "–",
    " · failed ",
    e.pages_failed,
    i.length > 0 && ` (${i.map((a) => `${a.http_status ? `HTTP ${a.http_status}` : a.code}: ${de(a.url)}`).join(", ")})`,
    " · ",
    "queued ",
    e.queued,
    " · refused as already proposed ",
    e.refused_already_proposed,
    " · refused as already in evidence ",
    e.refused_already_in_evidence,
    " · ",
    "refused as page unchanged ",
    e.refused_page_unchanged ?? "–",
    " · rejected by guardrails ",
    e.rejected,
    !!e.reread_all && /* @__PURE__ */ n(A, { children: [
      " ",
      /* @__PURE__ */ t(T, { kind: "rereadAll", children: "re-read all pages" })
    ] })
  ] });
}
function de(e) {
  try {
    return new URL(e).host;
  } catch {
    return e;
  }
}
function Y({ tabs: e, value: i, onChange: a }) {
  return /* @__PURE__ */ t("div", { style: { display: "flex", gap: 6, margin: "0 0 12px" }, children: e.map(([d, s]) => /* @__PURE__ */ t(
    "button",
    {
      onClick: () => a(d),
      style: {
        padding: "6px 12px",
        borderRadius: 6,
        border: "1px solid var(--border, #3a3f4b)",
        cursor: "pointer",
        color: "inherit",
        background: i === d ? "var(--accent, #6d5efc)" : "transparent",
        fontWeight: i === d ? 600 : 400
      },
      children: s
    },
    d
  )) });
}
function le({ value: e }) {
  return /* @__PURE__ */ t("pre", { style: { ...D, maxHeight: 280, overflow: "auto", whiteSpace: "pre-wrap", margin: 0 }, children: JSON.stringify(e, null, 2) });
}
function M({ name: e, value: i }) {
  const a = JSON.stringify(i).length;
  return /* @__PURE__ */ n("details", { style: { marginTop: 6 }, children: [
    /* @__PURE__ */ n("summary", { style: { cursor: "pointer" }, children: [
      e,
      " ",
      /* @__PURE__ */ n("span", { style: o, children: [
        "saved, ",
        a.toLocaleString(),
        " characters · click to show"
      ] })
    ] }),
    /* @__PURE__ */ t(le, { value: i })
  ] });
}
function se({ checks: e }) {
  var s, r;
  const i = (e == null ? void 0 : e.scout) ?? {}, a = i.ground_stop ?? {}, d = ((s = e == null ? void 0 : e.desk) == null ? void 0 : s.raw) ?? {};
  return /* @__PURE__ */ n("div", { style: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 10, marginTop: 8 }, children: [
    /* @__PURE__ */ n("div", { style: $, children: [
      /* @__PURE__ */ t("b", { children: "Scout's assessment (agent judgment)" }),
      /* @__PURE__ */ n("div", { style: { marginTop: 6 }, children: [
        /* @__PURE__ */ t(re, { assessment: a.assessment }),
        a.boundary && /* @__PURE__ */ n("span", { style: o, children: [
          "boundary: ",
          a.boundary
        ] })
      ] }),
      a.candidate && /* @__PURE__ */ n("div", { style: o, children: [
        "compared with: ",
        a.candidate
      ] }),
      a.reason && /* @__PURE__ */ t("div", { style: { marginTop: 4 }, children: a.reason }),
      /* @__PURE__ */ n("div", { style: { ...o, marginTop: 6 }, children: [
        "Not a fact. EVENTWEFT checked by the scout: ",
        i.eventweft_status ?? "unknown",
        "; tools: ",
        (i.tools_called ?? []).join(", ") || "none recorded",
        ". You decide."
      ] }),
      (i.duplicate_candidates ?? []).length > 0 && /* @__PURE__ */ n("div", { style: { ...o, marginTop: 4 }, children: [
        "Scout thinks it matches: ",
        i.duplicate_candidates.join(", ")
      ] })
    ] }),
    /* @__PURE__ */ n("div", { style: $, children: [
      /* @__PURE__ */ t("b", { children: "Raw EVENTWEFT output (fetched by the Desk, not the agent)" }),
      d.unavailable && /* @__PURE__ */ n("div", { style: o, children: [
        "Unavailable: ",
        d.unavailable
      ] }),
      d.skipped && /* @__PURE__ */ n("div", { style: o, children: [
        "Not fetched: ",
        d.skipped
      ] }),
      d.get_ground_stop_candidates && /* @__PURE__ */ t(M, { name: "get_ground_stop_candidates", value: d.get_ground_stop_candidates }),
      d.find_conflicts && /* @__PURE__ */ t(M, { name: "find_conflicts", value: d.find_conflicts }),
      ((r = e == null ? void 0 : e.desk) == null ? void 0 : r.raw_fetched_at) && /* @__PURE__ */ n("div", { style: { ...o, marginTop: 4 }, children: [
        "fetched ",
        e.desk.raw_fetched_at
      ] })
    ] })
  ] });
}
function oe({ p: e }) {
  var a, d, s;
  const i = ((a = e.checks) == null ? void 0 : a.snapshot) ?? {};
  return /* @__PURE__ */ n("details", { style: { marginTop: 8 }, children: [
    /* @__PURE__ */ t("summary", { children: "Audit trail" }),
    /* @__PURE__ */ n("div", { style: { ...o, margin: "6px 0" }, children: [
      "Page fetched ",
      i.fetched_at ?? ((d = e.snapshot) == null ? void 0 : d.fetched_at),
      "; SHA-256 ",
      /* @__PURE__ */ t("span", { style: D, children: i.content_hash ?? ((s = e.snapshot) == null ? void 0 : s.content_hash) }),
      "; run ",
      e.run_id ?? "-",
      "; created ",
      e.created_at
    ] }),
    (e.events ?? []).map((r) => /* @__PURE__ */ n("div", { style: { ...D, padding: "2px 0" }, children: [
      r.at,
      " ",
      r.kind,
      " ",
      r.kind !== "created" ? JSON.stringify(r.detail) : ""
    ] }, r.id)),
    e.decision_reason && /* @__PURE__ */ n("div", { style: { marginTop: 4 }, children: [
      "Reviewer reason: ",
      e.decision_reason
    ] })
  ] });
}
function ce({ id: e, status: i, onChanged: a }) {
  var I, q, B, U, H;
  const { call: d, notify: s } = L(), [r, p] = y(null), [u, v] = y("view"), [_, c] = y(""), [g, b] = y({}), [f, w] = y(!1), E = W(async () => {
    p(await d("get", `/proposals/${e}`));
  }, [d, e]);
  if (V(() => {
    E().catch(() => {
    });
  }, [E]), !r) return /* @__PURE__ */ t(S, { children: /* @__PURE__ */ n("div", { style: o, children: [
    "Loading ",
    e,
    "…"
  ] }) });
  const k = async (h, N) => {
    w(!0);
    try {
      await h(), s(N), v("view"), await E(), a();
    } catch {
    } finally {
      w(!1);
    }
  }, P = () => {
    b({ text: r.text, excerpt: r.excerpt, locator: r.locator, valid_time: r.valid_time ?? "", uncertainty_note: r.uncertainty_note ?? "", confidence: r.confidence }), v("edit");
  }, l = () => d("post", `/proposals/${e}/edit`, { ...g, valid_time: g.valid_time || null, uncertainty_note: g.uncertainty_note || null }), C = r.status === "pending";
  return /* @__PURE__ */ n(S, { children: [
    /* @__PURE__ */ n(F, { children: [
      r.id,
      " ",
      /* @__PURE__ */ n("span", { style: { ...o, marginLeft: 8 }, children: [
        r.status,
        r.exported_claim_id ? ` as ${r.exported_claim_id}` : ""
      ] })
    ] }),
    /* @__PURE__ */ t(ie, { p: r }),
    /* @__PURE__ */ n("blockquote", { style: { margin: "10px 0", paddingLeft: 12, borderLeft: "3px solid var(--accent, #6d5efc)" }, children: [
      "“",
      r.excerpt,
      "”"
    ] }),
    /* @__PURE__ */ n("div", { children: [
      /* @__PURE__ */ t("a", { href: (I = r.source) == null ? void 0 : I.url, target: "_blank", rel: "noreferrer noopener", children: ((q = r.source) == null ? void 0 : q.title) || ((B = r.source) == null ? void 0 : B.url) }),
      /* @__PURE__ */ n("span", { style: o, children: [
        " · ",
        (U = r.source) == null ? void 0 : U.publisher,
        (H = r.source) != null && H.published_on ? ` · ${r.source.published_on}` : ""
      ] })
    ] }),
    /* @__PURE__ */ n("div", { style: { marginTop: 4 }, children: [
      /* @__PURE__ */ t("b", { children: "Locator:" }),
      " ",
      r.locator
    ] }),
    /* @__PURE__ */ n("div", { style: { marginTop: 4 }, children: [
      /* @__PURE__ */ t("b", { children: "Statement:" }),
      " ",
      r.text
    ] }),
    /* @__PURE__ */ n("div", { style: { marginTop: 4 }, children: [
      /* @__PURE__ */ t("b", { children: "Valid time:" }),
      " ",
      r.valid_time ?? /* @__PURE__ */ t("span", { style: o, children: "none stated" }),
      r.uncertainty_note && /* @__PURE__ */ n("span", { style: o, children: [
        " · ",
        r.uncertainty_note
      ] })
    ] }),
    /* @__PURE__ */ t(se, { checks: r.checks }),
    /* @__PURE__ */ t(oe, { p: r }),
    u === "edit" && /* @__PURE__ */ n("div", { style: $, children: [
      ["text", "excerpt", "locator", "valid_time", "uncertainty_note"].map((h) => /* @__PURE__ */ n("label", { style: { display: "block", marginBottom: 6 }, children: [
        /* @__PURE__ */ n("span", { style: o, children: [
          h,
          h === "excerpt" ? " (must stay verbatim in the page, max 300)" : ""
        ] }),
        h === "text" || h === "excerpt" || h === "uncertainty_note" ? /* @__PURE__ */ t("textarea", { rows: 2, style: j, value: g[h] ?? "", onChange: (N) => b({ ...g, [h]: N.target.value }) }) : /* @__PURE__ */ t("input", { style: j, value: g[h] ?? "", onChange: (N) => b({ ...g, [h]: N.target.value }) })
      ] }, h)),
      /* @__PURE__ */ n("label", { children: [
        /* @__PURE__ */ t("span", { style: o, children: "confidence " }),
        /* @__PURE__ */ t("select", { value: g.confidence, onChange: (h) => b({ ...g, confidence: h.target.value }), style: j, children: ["high", "medium", "low"].map((h) => /* @__PURE__ */ t("option", { children: h }, h)) })
      ] }),
      /* @__PURE__ */ n("div", { style: { marginTop: 8, display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => k(l, "Edit saved"), children: "Save edit" }),
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => k(async () => {
          await l(), await d("post", `/proposals/${e}/approve`, {});
        }, "Saved and approved"), children: "Save and approve" }),
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => v("view"), children: "Cancel" })
      ] })
    ] }),
    u === "reject" && /* @__PURE__ */ n("div", { style: $, children: [
      /* @__PURE__ */ n("label", { children: [
        /* @__PURE__ */ t("span", { style: o, children: "Reason (required)" }),
        /* @__PURE__ */ t("textarea", { rows: 2, style: j, value: _, onChange: (h) => c(h.target.value), placeholder: "Why is this being rejected?" })
      ] }),
      /* @__PURE__ */ n("div", { style: { marginTop: 8, display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ t(m, { disabled: f || !_.trim(), onClick: () => k(() => d("post", `/proposals/${e}/reject`, { reason: _ }), "Rejected"), children: "Confirm reject" }),
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => v("view"), children: "Cancel" })
      ] })
    ] }),
    C && u === "view" && /* @__PURE__ */ n("div", { style: { marginTop: 10, display: "flex", gap: 8 }, children: [
      /* @__PURE__ */ t(m, { disabled: f, onClick: () => k(() => d("post", `/proposals/${e}/approve`, {}), "Approved"), children: "Approve" }),
      /* @__PURE__ */ t(m, { disabled: f, onClick: () => {
        c(""), v("reject");
      }, children: "Reject…" }),
      /* @__PURE__ */ t(m, { disabled: f, onClick: P, children: "Edit" })
    ] })
  ] });
}
function pe({ onChanged: e }) {
  const { call: i } = L(), [a, d] = y("pending"), [s, r] = y(null), p = W(async () => {
    const u = await i("get", `/proposals?status=${a}`);
    r(u.proposals.map((v) => v.id));
  }, [i, a]);
  return V(() => {
    p().catch(() => {
    });
  }, [p]), /* @__PURE__ */ n(A, { children: [
    /* @__PURE__ */ t(Y, { tabs: [["pending", "Pending"], ["approved", "Approved"], ["rejected", "Rejected"], ["exported", "Exported"]], value: a, onChange: d }),
    s === null ? /* @__PURE__ */ t("div", { style: o, children: "Loading…" }) : s.length === 0 ? /* @__PURE__ */ t(Q, { title: `No ${a} proposals`, description: "Run the scout, or check the Watch list tab." }) : s.map((u) => /* @__PURE__ */ t(ce, { id: u, status: a, onChanged: () => {
      p().catch(() => {
      }), e();
    } }, `${a}-${u}`))
  ] });
}
function ue({ state: e, reload: i }) {
  const { call: a, notify: d } = L(), [s, r] = y(""), [p, u] = y(null), [v, _] = y(null), [c, g] = y(e.settings.eventweft_path), b = e.run_active, f = async () => {
    try {
      await a("post", "/watchlist", { url: s }), r(""), i();
    } catch {
    }
  }, [w, E] = y(!1), k = async () => {
    try {
      await a("post", "/run", { reread_all: w }), d(w ? "Scout run requested (re-reading all pages)" : "Scout run requested"), E(!1);
    } catch {
    }
    i();
  }, P = async (l) => {
    _(l), u((await a("get", `/runs/${l}/log`)).log);
  };
  return /* @__PURE__ */ n(A, { children: [
    /* @__PURE__ */ n(S, { children: [
      /* @__PURE__ */ t(F, { children: "Scout" }),
      /* @__PURE__ */ n("div", { style: { display: "flex", gap: 10, alignItems: "center" }, children: [
        /* @__PURE__ */ t(m, { disabled: !!b, onClick: k, children: b ? "Run in progress…" : "Run scout now" }),
        /* @__PURE__ */ n("label", { style: { display: "inline-flex", alignItems: "center", gap: 4 }, title: "Normally a page with the same SHA-256 as the last finished run is skipped. Tick to read every page in full for this one run.", children: [
          /* @__PURE__ */ t("input", { type: "checkbox", checked: w, disabled: !!b, onChange: (l) => E(l.target.checked) }),
          "Re-read all pages"
        ] }),
        /* @__PURE__ */ t("span", { style: o, children: "Also runs daily at 06:00 local time. Unchanged pages are skipped unless you tick Re-read." })
      ] })
    ] }),
    /* @__PURE__ */ n(S, { children: [
      /* @__PURE__ */ n(F, { children: [
        "Watch list (",
        e.watchlist.length,
        ")"
      ] }),
      /* @__PURE__ */ n("div", { style: { display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ t("input", { style: j, placeholder: "https://… (http or https)", value: s, onChange: (l) => r(l.target.value), onKeyDown: (l) => l.key === "Enter" && f() }),
        /* @__PURE__ */ t(m, { onClick: f, disabled: !s.trim(), children: "Add URL" })
      ] }),
      e.watchlist.map((l) => /* @__PURE__ */ n("div", { style: $, children: [
        /* @__PURE__ */ t("a", { href: l.url, target: "_blank", rel: "noreferrer noopener", children: l.title || l.url }),
        /* @__PURE__ */ n("div", { style: o, children: [
          l.publisher ?? "",
          " ",
          l.source_type ? `· ${l.source_type}` : "",
          " · ",
          l.origin === "seed" ? "from evidence.yaml" : "added in the UI"
        ] }),
        /* @__PURE__ */ n("div", { style: o, children: [
          "last check: ",
          l.last_checked_at ?? "never",
          " · ",
          l.last_status ?? "-",
          l.last_error ? ` · ${l.last_error}` : ""
        ] }),
        /* @__PURE__ */ t(m, { onClick: async () => {
          await a("del", "/watchlist", { url: l.url }), i();
        }, children: "Remove" })
      ] }, l.url))
    ] }),
    /* @__PURE__ */ n(S, { children: [
      /* @__PURE__ */ t(F, { children: "Runs" }),
      e.runs.length === 0 && /* @__PURE__ */ t("div", { style: o, children: "No runs yet." }),
      e.runs.map((l) => /* @__PURE__ */ n("div", { style: $, children: [
        /* @__PURE__ */ n("b", { children: [
          "#",
          l.id
        ] }),
        " ",
        l.trigger,
        " · ",
        l.status,
        " · ",
        l.started_at ?? l.requested_at,
        /* @__PURE__ */ t(ae, { r: l }),
        l.summary && /* @__PURE__ */ t("div", { style: l.status === "abandoned" ? { color: "var(--danger, #f87171)", ...D, whiteSpace: "pre-wrap", wordBreak: "break-word" } : void 0, children: l.summary }),
        /* @__PURE__ */ t(m, { onClick: () => P(l.id), children: "Show log" }),
        v === l.id && p && /* @__PURE__ */ t("div", { style: { marginTop: 6 }, children: p.length === 0 ? /* @__PURE__ */ t("span", { style: o, children: "empty" }) : p.map((C) => /* @__PURE__ */ n("div", { style: D, children: [
          C.at,
          " ",
          C.event,
          " ",
          C.code ?? "",
          " ",
          C.url ?? "",
          " ",
          C.detail ?? ""
        ] }, C.id)) })
      ] }, l.id))
    ] }),
    /* @__PURE__ */ n(S, { children: [
      /* @__PURE__ */ t(F, { children: "Setting" }),
      /* @__PURE__ */ n("label", { children: [
        /* @__PURE__ */ t("span", { style: o, children: "EVENTWEFT repository path (evidence.yaml and its MCP server are found from here)" }),
        /* @__PURE__ */ t("input", { style: j, value: c, onChange: (l) => g(l.target.value) })
      ] }),
      /* @__PURE__ */ t("div", { style: { marginTop: 6 }, children: /* @__PURE__ */ t(m, { onClick: async () => {
        await a("put", "/settings", { eventweft_path: c }), d("Saved"), i();
      }, children: "Save path" }) })
    ] })
  ] });
}
function he({ state: e, reload: i }) {
  var _;
  const { call: a, notify: d } = L(), [s, r] = y(null), p = ((_ = e.counts) == null ? void 0 : _.approved) ?? 0, u = async () => {
    try {
      const c = await a("post", "/export", {});
      r(c), d("Export written"), i();
    } catch {
    }
  }, v = (c) => {
    var g, b, f, w;
    return /* @__PURE__ */ n("div", { style: $, children: [
      /* @__PURE__ */ t("div", { style: D, children: c.folder }),
      /* @__PURE__ */ n("div", { children: [
        "Claims: ",
        Object.entries(c.claims ?? c.claim_map ?? {}).map(([E, k]) => `${E} ← ${k.proposal_id}`).join(", ")
      ] }),
      /* @__PURE__ */ n("div", { children: [
        "Validation through EVENTWEFT's read_seed: ",
        ((g = c.validation) == null ? void 0 : g.ok) === !0 ? "passed" : ((b = c.validation) == null ? void 0 : b.ok) === !1 ? "FAILED" : "not run",
        " ",
        /* @__PURE__ */ t("span", { style: o, children: (f = c.validation) == null ? void 0 : f.detail })
      ] }),
      ((w = c.files) == null ? void 0 : w.patch) && /* @__PURE__ */ n(A, { children: [
        /* @__PURE__ */ t("div", { style: o, children: "Apply it yourself, from your terminal (the Desk will not):" }),
        /* @__PURE__ */ t("pre", { style: { ...D, whiteSpace: "pre-wrap" }, children: `cd "${e.settings.eventweft_path}" && git apply --check "${c.files.patch}" && git apply "${c.files.patch}"` })
      ] })
    ] }, c.export_id ?? c.id);
  };
  return /* @__PURE__ */ n(A, { children: [
    /* @__PURE__ */ n(S, { children: [
      /* @__PURE__ */ t(F, { children: "Export approved claims" }),
      /* @__PURE__ */ t("div", { style: o, children: "Writes a YAML block and a patch into the Desk's own storage. The Desk never writes to the EVENTWEFT repository: you apply the patch." }),
      /* @__PURE__ */ t("div", { style: { marginTop: 8 }, children: /* @__PURE__ */ n(m, { disabled: p === 0, onClick: u, children: [
        "Export ",
        p,
        " approved"
      ] }) }),
      s && v(s)
    ] }),
    /* @__PURE__ */ n(S, { children: [
      /* @__PURE__ */ t(F, { children: "Previous exports" }),
      (e.exports ?? []).length === 0 ? /* @__PURE__ */ t("div", { style: o, children: "None yet." }) : e.exports.map((c) => v({ ...c, export_id: c.id }))
    ] })
  ] });
}
function me() {
  var _, c;
  const { call: e } = L(), [i, a] = y("review"), [d, s] = y(null), [r, p] = y(null), u = W(async () => {
    try {
      s(await e("get", "/state")), p(null);
    } catch (g) {
      p(J(g));
    }
  }, [e]);
  V(() => {
    u();
    const g = setInterval(u, 15e3);
    return () => clearInterval(g);
  }, [u]);
  const v = ((_ = d == null ? void 0 : d.counts) == null ? void 0 : _.pending) ?? 0;
  return /* @__PURE__ */ n(A, { children: [
    /* @__PURE__ */ t(X, { title: "EVENTWEFT Evidence Desk", subtitle: "A scout drafts claims from watched sources. You approve every change." }),
    /* @__PURE__ */ n("div", { className: "px-6 pb-8 overflow-y-auto flex-1 min-h-0", style: { padding: "0 24px 32px", overflowY: "auto" }, children: [
      r && /* @__PURE__ */ n("div", { style: { ...$, borderColor: "#a33" }, children: [
        "Could not reach the Desk backend: ",
        r
      ] }),
      d ? /* @__PURE__ */ n(A, { children: [
        /* @__PURE__ */ t(
          Y,
          {
            value: i,
            onChange: a,
            tabs: [["review", `Review queue (${v})`], ["watch", "Watch list and runs"], ["export", `Export (${((c = d.counts) == null ? void 0 : c.approved) ?? 0} approved)`]]
          }
        ),
        i === "review" && /* @__PURE__ */ t(pe, { onChanged: u }),
        i === "watch" && /* @__PURE__ */ t(ue, { state: d, reload: u }),
        i === "export" && /* @__PURE__ */ t(he, { state: d, reload: u })
      ] }) : /* @__PURE__ */ t("div", { style: o, children: "Loading…" })
    ] })
  ] });
}
export {
  me as default
};
