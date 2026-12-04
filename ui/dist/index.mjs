import { jsxs as n, Fragment as L, jsx as t } from "react/jsx-runtime";
import { useState as g, useCallback as N, useEffect as W } from "react";
import { useAppApi as G, useNotify as K } from "@kirocrew/app-sdk";
import { PageHeader as Q, EmptyState as X, Card as T, CardTitle as $, Btn as m } from "@kirocrew/app-sdk/ui";
const H = "/apps/evidence-desk/api", C = { border: "1px solid var(--border, #3a3f4b)", borderRadius: 8, padding: 10, marginTop: 8 }, R = { fontFamily: "ui-monospace, Menlo, Consolas, monospace", fontSize: 12 }, o = { opacity: 0.7, fontSize: 12 }, x = (e) => ({ background: e, borderRadius: 999, padding: "2px 8px", fontSize: 12, marginRight: 6, display: "inline-block" }), j = { width: "100%", boxSizing: "border-box", padding: 6, borderRadius: 6, border: "1px solid var(--border, #3a3f4b)", background: "transparent", color: "inherit", font: "inherit" };
function O(e) {
  const l = (e == null ? void 0 : e.body) ?? (e == null ? void 0 : e.response) ?? e, s = (l == null ? void 0 : l.message) ?? (e == null ? void 0 : e.message) ?? String(e), a = ((l == null ? void 0 : l.violations) ?? []).map((d) => `${d.code}: ${d.message}`).join("; ");
  return a ? `${s} (${a})` : s;
}
function A() {
  const e = G(), l = K();
  return { call: N(async (a, d, i) => {
    try {
      const p = e[a];
      return await (i === void 0 ? p.call(e, H + d) : p.call(e, H + d, i));
    } catch (p) {
      throw l(O(p)), p;
    }
  }, [e, l]), notify: l };
}
function Z({ r: e }) {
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
  const l = e.pages_failed_detail ?? [];
  return /* @__PURE__ */ n("div", { style: o, children: [
    "pages read ",
    e.pages_read,
    " · pages failed ",
    e.pages_failed,
    l.length > 0 && ` (${l.map((s) => `${s.http_status ? `HTTP ${s.http_status}` : s.code}: ${ee(s.url)}`).join(", ")})`,
    " · ",
    "queued ",
    e.queued,
    " · refused as already proposed ",
    e.refused_already_proposed,
    " · refused as already in evidence ",
    e.refused_already_in_evidence,
    " · rejected by guardrails ",
    e.rejected
  ] });
}
function ee(e) {
  try {
    return new URL(e).host;
  } catch {
    return e;
  }
}
function Y({ tabs: e, value: l, onChange: s }) {
  return /* @__PURE__ */ t("div", { style: { display: "flex", gap: 6, margin: "0 0 12px" }, children: e.map(([a, d]) => /* @__PURE__ */ t(
    "button",
    {
      onClick: () => s(a),
      style: {
        padding: "6px 12px",
        borderRadius: 6,
        border: "1px solid var(--border, #3a3f4b)",
        cursor: "pointer",
        color: "inherit",
        background: l === a ? "var(--accent, #6d5efc)" : "transparent",
        fontWeight: l === a ? 600 : 400
      },
      children: d
    },
    a
  )) });
}
function M({ value: e }) {
  return /* @__PURE__ */ t("pre", { style: { ...R, maxHeight: 280, overflow: "auto", whiteSpace: "pre-wrap", margin: 0 }, children: JSON.stringify(e, null, 2) });
}
function te({ checks: e }) {
  var i, p;
  const l = (e == null ? void 0 : e.scout) ?? {}, s = l.ground_stop ?? {}, a = ((i = e == null ? void 0 : e.desk) == null ? void 0 : i.raw) ?? {}, d = s.assessment ?? "none";
  return /* @__PURE__ */ n("div", { style: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 10, marginTop: 8 }, children: [
    /* @__PURE__ */ n("div", { style: C, children: [
      /* @__PURE__ */ t("b", { children: "Scout's assessment (agent judgment)" }),
      /* @__PURE__ */ n("div", { style: { marginTop: 6 }, children: [
        /* @__PURE__ */ t("span", { style: x(d === "contradict" ? "#7a2e2e" : d === "agree" ? "#2e5a3a" : d === "add" ? "#2e4a7a" : "#444"), children: d }),
        s.boundary && /* @__PURE__ */ n("span", { style: o, children: [
          "boundary: ",
          s.boundary
        ] })
      ] }),
      s.candidate && /* @__PURE__ */ n("div", { style: o, children: [
        "compared with: ",
        s.candidate
      ] }),
      s.reason && /* @__PURE__ */ t("div", { style: { marginTop: 4 }, children: s.reason }),
      /* @__PURE__ */ n("div", { style: { ...o, marginTop: 6 }, children: [
        "Not a fact. EVENTWEFT checked by the scout: ",
        l.eventweft_status ?? "unknown",
        "; tools: ",
        (l.tools_called ?? []).join(", ") || "none recorded",
        ". You decide."
      ] }),
      (l.duplicate_candidates ?? []).length > 0 && /* @__PURE__ */ n("div", { style: { ...o, marginTop: 4 }, children: [
        "Scout thinks it matches: ",
        l.duplicate_candidates.join(", ")
      ] })
    ] }),
    /* @__PURE__ */ n("div", { style: C, children: [
      /* @__PURE__ */ t("b", { children: "Raw EVENTWEFT output (fetched by the Desk, not the agent)" }),
      a.unavailable && /* @__PURE__ */ n("div", { style: o, children: [
        "Unavailable: ",
        a.unavailable
      ] }),
      a.skipped && /* @__PURE__ */ n("div", { style: o, children: [
        "Not fetched: ",
        a.skipped
      ] }),
      a.get_ground_stop_candidates && /* @__PURE__ */ n("details", { style: { marginTop: 6 }, children: [
        /* @__PURE__ */ t("summary", { children: "get_ground_stop_candidates" }),
        /* @__PURE__ */ t(M, { value: a.get_ground_stop_candidates })
      ] }),
      a.find_conflicts && /* @__PURE__ */ n("details", { style: { marginTop: 6 }, children: [
        /* @__PURE__ */ t("summary", { children: "find_conflicts" }),
        /* @__PURE__ */ t(M, { value: a.find_conflicts })
      ] }),
      ((p = e == null ? void 0 : e.desk) == null ? void 0 : p.raw_fetched_at) && /* @__PURE__ */ n("div", { style: { ...o, marginTop: 4 }, children: [
        "fetched ",
        e.desk.raw_fetched_at
      ] })
    ] })
  ] });
}
function ne({ p: e }) {
  var s, a, d;
  const l = ((s = e.checks) == null ? void 0 : s.snapshot) ?? {};
  return /* @__PURE__ */ n("details", { style: { marginTop: 8 }, children: [
    /* @__PURE__ */ t("summary", { children: "Audit trail" }),
    /* @__PURE__ */ n("div", { style: { ...o, margin: "6px 0" }, children: [
      "Page fetched ",
      l.fetched_at ?? ((a = e.snapshot) == null ? void 0 : a.fetched_at),
      "; SHA-256 ",
      /* @__PURE__ */ t("span", { style: R, children: l.content_hash ?? ((d = e.snapshot) == null ? void 0 : d.content_hash) }),
      "; run ",
      e.run_id ?? "-",
      "; created ",
      e.created_at
    ] }),
    (e.events ?? []).map((i) => /* @__PURE__ */ n("div", { style: { ...R, padding: "2px 0" }, children: [
      i.at,
      " ",
      i.kind,
      " ",
      i.kind !== "created" ? JSON.stringify(i.detail) : ""
    ] }, i.id)),
    e.decision_reason && /* @__PURE__ */ n("div", { style: { marginTop: 4 }, children: [
      "Reviewer reason: ",
      e.decision_reason
    ] })
  ] });
}
function ie({ id: e, status: l, onChanged: s }) {
  var q, F, V, I, U, B, z;
  const { call: a, notify: d } = A(), [i, p] = g(null), [u, v] = g("view"), [_, c] = g(""), [y, b] = g({}), [f, E] = g(!1), k = N(async () => {
    p(await a("get", `/proposals/${e}`));
  }, [a, e]);
  if (W(() => {
    k().catch(() => {
    });
  }, [k]), !i) return /* @__PURE__ */ t(T, { children: /* @__PURE__ */ n("div", { style: o, children: [
    "Loading ",
    e,
    "…"
  ] }) });
  const r = async (h, S) => {
    E(!0);
    try {
      await h(), d(S), v("view"), await k(), s();
    } catch {
    } finally {
      E(!1);
    }
  }, w = () => {
    b({ text: i.text, excerpt: i.excerpt, locator: i.locator, valid_time: i.valid_time ?? "", uncertainty_note: i.uncertainty_note ?? "", confidence: i.confidence }), v("edit");
  }, D = () => a("post", `/proposals/${e}/edit`, { ...y, valid_time: y.valid_time || null, uncertainty_note: y.uncertainty_note || null }), J = i.status === "pending", P = i.duplicate_flags ?? [];
  return /* @__PURE__ */ n(T, { children: [
    /* @__PURE__ */ n($, { children: [
      i.id,
      " ",
      /* @__PURE__ */ n("span", { style: { ...o, marginLeft: 8 }, children: [
        i.status,
        i.exported_claim_id ? ` as ${i.exported_claim_id}` : ""
      ] })
    ] }),
    /* @__PURE__ */ n("div", { children: [
      /* @__PURE__ */ n("span", { style: x("#3a3f4b"), children: [
        "classification: ",
        i.classification
      ] }),
      /* @__PURE__ */ n("span", { style: x("#3a3f4b"), children: [
        "confidence: ",
        i.confidence
      ] }),
      /* @__PURE__ */ t("span", { style: x("#3a3f4b"), children: (q = i.source) == null ? void 0 : q.source_type }),
      P.length > 0 ? P.map((h, S) => /* @__PURE__ */ n("span", { style: x("#8a6d1f"), title: h.rule, children: [
        "duplicate of ",
        h.claim_id,
        " (",
        h.rule,
        ")"
      ] }, S)) : /* @__PURE__ */ t("span", { style: x("#2e5a3a"), children: "no duplicate found" }),
      (F = i.source) != null && F.existing_source_id ? /* @__PURE__ */ n("span", { style: x("#3a3f4b"), children: [
        "source ",
        i.source.existing_source_id
      ] }) : /* @__PURE__ */ t("span", { style: x("#2e4a7a"), children: "new source" })
    ] }),
    /* @__PURE__ */ n("blockquote", { style: { margin: "10px 0", paddingLeft: 12, borderLeft: "3px solid var(--accent, #6d5efc)" }, children: [
      "“",
      i.excerpt,
      "”"
    ] }),
    /* @__PURE__ */ n("div", { children: [
      /* @__PURE__ */ t("a", { href: (V = i.source) == null ? void 0 : V.url, target: "_blank", rel: "noreferrer noopener", children: ((I = i.source) == null ? void 0 : I.title) || ((U = i.source) == null ? void 0 : U.url) }),
      /* @__PURE__ */ n("span", { style: o, children: [
        " · ",
        (B = i.source) == null ? void 0 : B.publisher,
        (z = i.source) != null && z.published_on ? ` · ${i.source.published_on}` : ""
      ] })
    ] }),
    /* @__PURE__ */ n("div", { style: { marginTop: 4 }, children: [
      /* @__PURE__ */ t("b", { children: "Locator:" }),
      " ",
      i.locator
    ] }),
    /* @__PURE__ */ n("div", { style: { marginTop: 4 }, children: [
      /* @__PURE__ */ t("b", { children: "Statement:" }),
      " ",
      i.text
    ] }),
    /* @__PURE__ */ n("div", { style: { marginTop: 4 }, children: [
      /* @__PURE__ */ t("b", { children: "Valid time:" }),
      " ",
      i.valid_time ?? /* @__PURE__ */ t("span", { style: o, children: "none stated" }),
      i.uncertainty_note && /* @__PURE__ */ n("span", { style: o, children: [
        " · ",
        i.uncertainty_note
      ] })
    ] }),
    /* @__PURE__ */ t(te, { checks: i.checks }),
    /* @__PURE__ */ t(ne, { p: i }),
    u === "edit" && /* @__PURE__ */ n("div", { style: C, children: [
      ["text", "excerpt", "locator", "valid_time", "uncertainty_note"].map((h) => /* @__PURE__ */ n("label", { style: { display: "block", marginBottom: 6 }, children: [
        /* @__PURE__ */ n("span", { style: o, children: [
          h,
          h === "excerpt" ? " (must stay verbatim in the page, max 300)" : ""
        ] }),
        h === "text" || h === "excerpt" || h === "uncertainty_note" ? /* @__PURE__ */ t("textarea", { rows: 2, style: j, value: y[h] ?? "", onChange: (S) => b({ ...y, [h]: S.target.value }) }) : /* @__PURE__ */ t("input", { style: j, value: y[h] ?? "", onChange: (S) => b({ ...y, [h]: S.target.value }) })
      ] }, h)),
      /* @__PURE__ */ n("label", { children: [
        /* @__PURE__ */ t("span", { style: o, children: "confidence " }),
        /* @__PURE__ */ t("select", { value: y.confidence, onChange: (h) => b({ ...y, confidence: h.target.value }), style: j, children: ["high", "medium", "low"].map((h) => /* @__PURE__ */ t("option", { children: h }, h)) })
      ] }),
      /* @__PURE__ */ n("div", { style: { marginTop: 8, display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => r(D, "Edit saved"), children: "Save edit" }),
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => r(async () => {
          await D(), await a("post", `/proposals/${e}/approve`, {});
        }, "Saved and approved"), children: "Save and approve" }),
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => v("view"), children: "Cancel" })
      ] })
    ] }),
    u === "reject" && /* @__PURE__ */ n("div", { style: C, children: [
      /* @__PURE__ */ n("label", { children: [
        /* @__PURE__ */ t("span", { style: o, children: "Reason (required)" }),
        /* @__PURE__ */ t("textarea", { rows: 2, style: j, value: _, onChange: (h) => c(h.target.value), placeholder: "Why is this being rejected?" })
      ] }),
      /* @__PURE__ */ n("div", { style: { marginTop: 8, display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ t(m, { disabled: f || !_.trim(), onClick: () => r(() => a("post", `/proposals/${e}/reject`, { reason: _ }), "Rejected"), children: "Confirm reject" }),
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => v("view"), children: "Cancel" })
      ] })
    ] }),
    J && u === "view" && /* @__PURE__ */ n("div", { style: { marginTop: 10, display: "flex", gap: 8 }, children: [
      /* @__PURE__ */ t(m, { disabled: f, onClick: () => r(() => a("post", `/proposals/${e}/approve`, {}), "Approved"), children: "Approve" }),
      /* @__PURE__ */ t(m, { disabled: f, onClick: () => {
        c(""), v("reject");
      }, children: "Reject…" }),
      /* @__PURE__ */ t(m, { disabled: f, onClick: w, children: "Edit" })
    ] })
  ] });
}
function ae({ onChanged: e }) {
  const { call: l } = A(), [s, a] = g("pending"), [d, i] = g(null), p = N(async () => {
    const u = await l("get", `/proposals?status=${s}`);
    i(u.proposals.map((v) => v.id));
  }, [l, s]);
  return W(() => {
    p().catch(() => {
    });
  }, [p]), /* @__PURE__ */ n(L, { children: [
    /* @__PURE__ */ t(Y, { tabs: [["pending", "Pending"], ["approved", "Approved"], ["rejected", "Rejected"], ["exported", "Exported"]], value: s, onChange: a }),
    d === null ? /* @__PURE__ */ t("div", { style: o, children: "Loading…" }) : d.length === 0 ? /* @__PURE__ */ t(X, { title: `No ${s} proposals`, description: "Run the scout, or check the Watch list tab." }) : d.map((u) => /* @__PURE__ */ t(ie, { id: u, status: s, onChanged: () => {
      p().catch(() => {
      }), e();
    } }, `${s}-${u}`))
  ] });
}
function re({ state: e, reload: l }) {
  const { call: s, notify: a } = A(), [d, i] = g(""), [p, u] = g(null), [v, _] = g(null), [c, y] = g(e.settings.eventweft_path), b = e.run_active, f = async () => {
    try {
      await s("post", "/watchlist", { url: d }), i(""), l();
    } catch {
    }
  }, E = async () => {
    try {
      await s("post", "/run", {}), a("Scout run requested");
    } catch {
    }
    l();
  }, k = async (r) => {
    _(r), u((await s("get", `/runs/${r}/log`)).log);
  };
  return /* @__PURE__ */ n(L, { children: [
    /* @__PURE__ */ n(T, { children: [
      /* @__PURE__ */ t($, { children: "Scout" }),
      /* @__PURE__ */ n("div", { style: { display: "flex", gap: 10, alignItems: "center" }, children: [
        /* @__PURE__ */ t(m, { disabled: !!b, onClick: E, children: b ? "Run in progress…" : "Run scout now" }),
        /* @__PURE__ */ t("span", { style: o, children: "Also runs daily at 06:00 local time." })
      ] })
    ] }),
    /* @__PURE__ */ n(T, { children: [
      /* @__PURE__ */ n($, { children: [
        "Watch list (",
        e.watchlist.length,
        ")"
      ] }),
      /* @__PURE__ */ n("div", { style: { display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ t("input", { style: j, placeholder: "https://… (http or https)", value: d, onChange: (r) => i(r.target.value), onKeyDown: (r) => r.key === "Enter" && f() }),
        /* @__PURE__ */ t(m, { onClick: f, disabled: !d.trim(), children: "Add URL" })
      ] }),
      e.watchlist.map((r) => /* @__PURE__ */ n("div", { style: C, children: [
        /* @__PURE__ */ t("a", { href: r.url, target: "_blank", rel: "noreferrer noopener", children: r.title || r.url }),
        /* @__PURE__ */ n("div", { style: o, children: [
          r.publisher ?? "",
          " ",
          r.source_type ? `· ${r.source_type}` : "",
          " · ",
          r.origin === "seed" ? "from evidence.yaml" : "added in the UI"
        ] }),
        /* @__PURE__ */ n("div", { style: o, children: [
          "last check: ",
          r.last_checked_at ?? "never",
          " · ",
          r.last_status ?? "-",
          r.last_error ? ` · ${r.last_error}` : ""
        ] }),
        /* @__PURE__ */ t(m, { onClick: async () => {
          await s("del", "/watchlist", { url: r.url }), l();
        }, children: "Remove" })
      ] }, r.url))
    ] }),
    /* @__PURE__ */ n(T, { children: [
      /* @__PURE__ */ t($, { children: "Runs" }),
      e.runs.length === 0 && /* @__PURE__ */ t("div", { style: o, children: "No runs yet." }),
      e.runs.map((r) => /* @__PURE__ */ n("div", { style: C, children: [
        /* @__PURE__ */ n("b", { children: [
          "#",
          r.id
        ] }),
        " ",
        r.trigger,
        " · ",
        r.status,
        " · ",
        r.started_at ?? r.requested_at,
        /* @__PURE__ */ t(Z, { r }),
        r.summary && /* @__PURE__ */ t("div", { style: r.status === "abandoned" ? { color: "var(--danger, #f87171)", ...R, whiteSpace: "pre-wrap", wordBreak: "break-word" } : void 0, children: r.summary }),
        /* @__PURE__ */ t(m, { onClick: () => k(r.id), children: "Show log" }),
        v === r.id && p && /* @__PURE__ */ t("div", { style: { marginTop: 6 }, children: p.length === 0 ? /* @__PURE__ */ t("span", { style: o, children: "empty" }) : p.map((w) => /* @__PURE__ */ n("div", { style: R, children: [
          w.at,
          " ",
          w.event,
          " ",
          w.code ?? "",
          " ",
          w.url ?? "",
          " ",
          w.detail ?? ""
        ] }, w.id)) })
      ] }, r.id))
    ] }),
    /* @__PURE__ */ n(T, { children: [
      /* @__PURE__ */ t($, { children: "Setting" }),
      /* @__PURE__ */ n("label", { children: [
        /* @__PURE__ */ t("span", { style: o, children: "EVENTWEFT repository path (evidence.yaml and its MCP server are found from here)" }),
        /* @__PURE__ */ t("input", { style: j, value: c, onChange: (r) => y(r.target.value) })
      ] }),
      /* @__PURE__ */ t("div", { style: { marginTop: 6 }, children: /* @__PURE__ */ t(m, { onClick: async () => {
        await s("put", "/settings", { eventweft_path: c }), a("Saved"), l();
      }, children: "Save path" }) })
    ] })
  ] });
}
function le({ state: e, reload: l }) {
  var _;
  const { call: s, notify: a } = A(), [d, i] = g(null), p = ((_ = e.counts) == null ? void 0 : _.approved) ?? 0, u = async () => {
    try {
      const c = await s("post", "/export", {});
      i(c), a("Export written"), l();
    } catch {
    }
  }, v = (c) => {
    var y, b, f, E;
    return /* @__PURE__ */ n("div", { style: C, children: [
      /* @__PURE__ */ t("div", { style: R, children: c.folder }),
      /* @__PURE__ */ n("div", { children: [
        "Claims: ",
        Object.entries(c.claims ?? c.claim_map ?? {}).map(([k, r]) => `${k} ← ${r.proposal_id}`).join(", ")
      ] }),
      /* @__PURE__ */ n("div", { children: [
        "Validation through EVENTWEFT's read_seed: ",
        ((y = c.validation) == null ? void 0 : y.ok) === !0 ? "passed" : ((b = c.validation) == null ? void 0 : b.ok) === !1 ? "FAILED" : "not run",
        " ",
        /* @__PURE__ */ t("span", { style: o, children: (f = c.validation) == null ? void 0 : f.detail })
      ] }),
      ((E = c.files) == null ? void 0 : E.patch) && /* @__PURE__ */ n(L, { children: [
        /* @__PURE__ */ t("div", { style: o, children: "Apply it yourself, from your terminal (the Desk will not):" }),
        /* @__PURE__ */ t("pre", { style: { ...R, whiteSpace: "pre-wrap" }, children: `cd "${e.settings.eventweft_path}" && git apply --check "${c.files.patch}" && git apply "${c.files.patch}"` })
      ] })
    ] }, c.export_id ?? c.id);
  };
  return /* @__PURE__ */ n(L, { children: [
    /* @__PURE__ */ n(T, { children: [
      /* @__PURE__ */ t($, { children: "Export approved claims" }),
      /* @__PURE__ */ t("div", { style: o, children: "Writes a YAML block and a patch into the Desk's own storage. The Desk never writes to the EVENTWEFT repository: you apply the patch." }),
      /* @__PURE__ */ t("div", { style: { marginTop: 8 }, children: /* @__PURE__ */ n(m, { disabled: p === 0, onClick: u, children: [
        "Export ",
        p,
        " approved"
      ] }) }),
      d && v(d)
    ] }),
    /* @__PURE__ */ n(T, { children: [
      /* @__PURE__ */ t($, { children: "Previous exports" }),
      (e.exports ?? []).length === 0 ? /* @__PURE__ */ t("div", { style: o, children: "None yet." }) : e.exports.map((c) => v({ ...c, export_id: c.id }))
    ] })
  ] });
}
function pe() {
  var _, c;
  const { call: e } = A(), [l, s] = g("review"), [a, d] = g(null), [i, p] = g(null), u = N(async () => {
    try {
      d(await e("get", "/state")), p(null);
    } catch (y) {
      p(O(y));
    }
  }, [e]);
  W(() => {
    u();
    const y = setInterval(u, 15e3);
    return () => clearInterval(y);
  }, [u]);
  const v = ((_ = a == null ? void 0 : a.counts) == null ? void 0 : _.pending) ?? 0;
  return /* @__PURE__ */ n(L, { children: [
    /* @__PURE__ */ t(Q, { title: "EVENTWEFT Evidence Desk", subtitle: "A scout drafts claims from watched sources. You approve every change." }),
    /* @__PURE__ */ n("div", { className: "px-6 pb-8 overflow-y-auto flex-1 min-h-0", style: { padding: "0 24px 32px", overflowY: "auto" }, children: [
      i && /* @__PURE__ */ n("div", { style: { ...C, borderColor: "#a33" }, children: [
        "Could not reach the Desk backend: ",
        i
      ] }),
      a ? /* @__PURE__ */ n(L, { children: [
        /* @__PURE__ */ t(
          Y,
          {
            value: l,
            onChange: s,
            tabs: [["review", `Review queue (${v})`], ["watch", "Watch list and runs"], ["export", `Export (${((c = a.counts) == null ? void 0 : c.approved) ?? 0} approved)`]]
          }
        ),
        l === "review" && /* @__PURE__ */ t(ae, { onChanged: u }),
        l === "watch" && /* @__PURE__ */ t(re, { state: a, reload: u }),
        l === "export" && /* @__PURE__ */ t(le, { state: a, reload: u })
      ] }) : /* @__PURE__ */ t("div", { style: o, children: "Loading…" })
    ] })
  ] });
}
export {
  pe as default
};
