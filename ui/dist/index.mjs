import { jsxs as n, Fragment as L, jsx as t } from "react/jsx-runtime";
import { useState as g, useCallback as A, useEffect as W } from "react";
import { useAppApi as G, useNotify as K } from "@kirocrew/app-sdk";
import { PageHeader as Q, EmptyState as X, Card as T, CardTitle as $, Btn as m } from "@kirocrew/app-sdk/ui";
const O = "/apps/evidence-desk/api", C = { border: "1px solid var(--border, #3a3f4b)", borderRadius: 8, padding: 10, marginTop: 8 }, R = { fontFamily: "ui-monospace, Menlo, Consolas, monospace", fontSize: 12 }, d = { opacity: 0.7, fontSize: 12 }, x = (e) => ({ background: e, borderRadius: 999, padding: "2px 8px", fontSize: 12, marginRight: 6, display: "inline-block" }), j = { width: "100%", boxSizing: "border-box", padding: 6, borderRadius: 6, border: "1px solid var(--border, #3a3f4b)", background: "transparent", color: "inherit", font: "inherit" };
function J(e) {
  const a = (e == null ? void 0 : e.body) ?? (e == null ? void 0 : e.response) ?? e, l = (a == null ? void 0 : a.message) ?? (e == null ? void 0 : e.message) ?? String(e), r = ((a == null ? void 0 : a.violations) ?? []).map((o) => `${o.code}: ${o.message}`).join("; ");
  return r ? `${l} (${r})` : l;
}
function N() {
  const e = G(), a = K();
  return { call: A(async (r, o, i) => {
    try {
      const p = e[r];
      return await (i === void 0 ? p.call(e, O + o) : p.call(e, O + o, i));
    } catch (p) {
      throw a(J(p)), p;
    }
  }, [e, a]), notify: a };
}
function Z({ r: e }) {
  if (e.pages_read == null)
    return e.status !== "finished" ? null : /* @__PURE__ */ n("div", { style: d, children: [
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
  const a = e.pages_failed_detail ?? [];
  return /* @__PURE__ */ n("div", { style: d, children: [
    "pages read ",
    e.pages_read,
    " · pages failed ",
    e.pages_failed,
    a.length > 0 && ` (${a.map((l) => `${l.http_status ? `HTTP ${l.http_status}` : l.code}: ${ee(l.url)}`).join(", ")})`,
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
function M({ tabs: e, value: a, onChange: l }) {
  return /* @__PURE__ */ t("div", { style: { display: "flex", gap: 6, margin: "0 0 12px" }, children: e.map(([r, o]) => /* @__PURE__ */ t(
    "button",
    {
      onClick: () => l(r),
      style: {
        padding: "6px 12px",
        borderRadius: 6,
        border: "1px solid var(--border, #3a3f4b)",
        cursor: "pointer",
        color: "inherit",
        background: a === r ? "var(--accent, #6d5efc)" : "transparent",
        fontWeight: a === r ? 600 : 400
      },
      children: o
    },
    r
  )) });
}
function te({ value: e }) {
  return /* @__PURE__ */ t("pre", { style: { ...R, maxHeight: 280, overflow: "auto", whiteSpace: "pre-wrap", margin: 0 }, children: JSON.stringify(e, null, 2) });
}
function H({ name: e, value: a }) {
  const l = JSON.stringify(a).length;
  return /* @__PURE__ */ n("details", { style: { marginTop: 6 }, children: [
    /* @__PURE__ */ n("summary", { style: { cursor: "pointer" }, children: [
      e,
      " ",
      /* @__PURE__ */ n("span", { style: d, children: [
        "saved, ",
        l.toLocaleString(),
        " characters · click to show"
      ] })
    ] }),
    /* @__PURE__ */ t(te, { value: a })
  ] });
}
function ne({ checks: e }) {
  var i, p;
  const a = (e == null ? void 0 : e.scout) ?? {}, l = a.ground_stop ?? {}, r = ((i = e == null ? void 0 : e.desk) == null ? void 0 : i.raw) ?? {}, o = l.assessment ?? "none";
  return /* @__PURE__ */ n("div", { style: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 10, marginTop: 8 }, children: [
    /* @__PURE__ */ n("div", { style: C, children: [
      /* @__PURE__ */ t("b", { children: "Scout's assessment (agent judgment)" }),
      /* @__PURE__ */ n("div", { style: { marginTop: 6 }, children: [
        /* @__PURE__ */ t("span", { style: x(o === "contradict" ? "#7a2e2e" : o === "agree" ? "#2e5a3a" : o === "add" ? "#2e4a7a" : "#444"), children: o }),
        l.boundary && /* @__PURE__ */ n("span", { style: d, children: [
          "boundary: ",
          l.boundary
        ] })
      ] }),
      l.candidate && /* @__PURE__ */ n("div", { style: d, children: [
        "compared with: ",
        l.candidate
      ] }),
      l.reason && /* @__PURE__ */ t("div", { style: { marginTop: 4 }, children: l.reason }),
      /* @__PURE__ */ n("div", { style: { ...d, marginTop: 6 }, children: [
        "Not a fact. EVENTWEFT checked by the scout: ",
        a.eventweft_status ?? "unknown",
        "; tools: ",
        (a.tools_called ?? []).join(", ") || "none recorded",
        ". You decide."
      ] }),
      (a.duplicate_candidates ?? []).length > 0 && /* @__PURE__ */ n("div", { style: { ...d, marginTop: 4 }, children: [
        "Scout thinks it matches: ",
        a.duplicate_candidates.join(", ")
      ] })
    ] }),
    /* @__PURE__ */ n("div", { style: C, children: [
      /* @__PURE__ */ t("b", { children: "Raw EVENTWEFT output (fetched by the Desk, not the agent)" }),
      r.unavailable && /* @__PURE__ */ n("div", { style: d, children: [
        "Unavailable: ",
        r.unavailable
      ] }),
      r.skipped && /* @__PURE__ */ n("div", { style: d, children: [
        "Not fetched: ",
        r.skipped
      ] }),
      r.get_ground_stop_candidates && /* @__PURE__ */ t(H, { name: "get_ground_stop_candidates", value: r.get_ground_stop_candidates }),
      r.find_conflicts && /* @__PURE__ */ t(H, { name: "find_conflicts", value: r.find_conflicts }),
      ((p = e == null ? void 0 : e.desk) == null ? void 0 : p.raw_fetched_at) && /* @__PURE__ */ n("div", { style: { ...d, marginTop: 4 }, children: [
        "fetched ",
        e.desk.raw_fetched_at
      ] })
    ] })
  ] });
}
function ie({ p: e }) {
  var l, r, o;
  const a = ((l = e.checks) == null ? void 0 : l.snapshot) ?? {};
  return /* @__PURE__ */ n("details", { style: { marginTop: 8 }, children: [
    /* @__PURE__ */ t("summary", { children: "Audit trail" }),
    /* @__PURE__ */ n("div", { style: { ...d, margin: "6px 0" }, children: [
      "Page fetched ",
      a.fetched_at ?? ((r = e.snapshot) == null ? void 0 : r.fetched_at),
      "; SHA-256 ",
      /* @__PURE__ */ t("span", { style: R, children: a.content_hash ?? ((o = e.snapshot) == null ? void 0 : o.content_hash) }),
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
function ae({ id: e, status: a, onChanged: l }) {
  var q, F, V, I, U, z, B;
  const { call: r, notify: o } = N(), [i, p] = g(null), [u, v] = g("view"), [_, c] = g(""), [y, b] = g({}), [f, E] = g(!1), k = A(async () => {
    p(await r("get", `/proposals/${e}`));
  }, [r, e]);
  if (W(() => {
    k().catch(() => {
    });
  }, [k]), !i) return /* @__PURE__ */ t(T, { children: /* @__PURE__ */ n("div", { style: d, children: [
    "Loading ",
    e,
    "…"
  ] }) });
  const s = async (h, S) => {
    E(!0);
    try {
      await h(), o(S), v("view"), await k(), l();
    } catch {
    } finally {
      E(!1);
    }
  }, w = () => {
    b({ text: i.text, excerpt: i.excerpt, locator: i.locator, valid_time: i.valid_time ?? "", uncertainty_note: i.uncertainty_note ?? "", confidence: i.confidence }), v("edit");
  }, D = () => r("post", `/proposals/${e}/edit`, { ...y, valid_time: y.valid_time || null, uncertainty_note: y.uncertainty_note || null }), Y = i.status === "pending", P = i.duplicate_flags ?? [];
  return /* @__PURE__ */ n(T, { children: [
    /* @__PURE__ */ n($, { children: [
      i.id,
      " ",
      /* @__PURE__ */ n("span", { style: { ...d, marginLeft: 8 }, children: [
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
      /* @__PURE__ */ n("span", { style: d, children: [
        " · ",
        (z = i.source) == null ? void 0 : z.publisher,
        (B = i.source) != null && B.published_on ? ` · ${i.source.published_on}` : ""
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
      i.valid_time ?? /* @__PURE__ */ t("span", { style: d, children: "none stated" }),
      i.uncertainty_note && /* @__PURE__ */ n("span", { style: d, children: [
        " · ",
        i.uncertainty_note
      ] })
    ] }),
    /* @__PURE__ */ t(ne, { checks: i.checks }),
    /* @__PURE__ */ t(ie, { p: i }),
    u === "edit" && /* @__PURE__ */ n("div", { style: C, children: [
      ["text", "excerpt", "locator", "valid_time", "uncertainty_note"].map((h) => /* @__PURE__ */ n("label", { style: { display: "block", marginBottom: 6 }, children: [
        /* @__PURE__ */ n("span", { style: d, children: [
          h,
          h === "excerpt" ? " (must stay verbatim in the page, max 300)" : ""
        ] }),
        h === "text" || h === "excerpt" || h === "uncertainty_note" ? /* @__PURE__ */ t("textarea", { rows: 2, style: j, value: y[h] ?? "", onChange: (S) => b({ ...y, [h]: S.target.value }) }) : /* @__PURE__ */ t("input", { style: j, value: y[h] ?? "", onChange: (S) => b({ ...y, [h]: S.target.value }) })
      ] }, h)),
      /* @__PURE__ */ n("label", { children: [
        /* @__PURE__ */ t("span", { style: d, children: "confidence " }),
        /* @__PURE__ */ t("select", { value: y.confidence, onChange: (h) => b({ ...y, confidence: h.target.value }), style: j, children: ["high", "medium", "low"].map((h) => /* @__PURE__ */ t("option", { children: h }, h)) })
      ] }),
      /* @__PURE__ */ n("div", { style: { marginTop: 8, display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => s(D, "Edit saved"), children: "Save edit" }),
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => s(async () => {
          await D(), await r("post", `/proposals/${e}/approve`, {});
        }, "Saved and approved"), children: "Save and approve" }),
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => v("view"), children: "Cancel" })
      ] })
    ] }),
    u === "reject" && /* @__PURE__ */ n("div", { style: C, children: [
      /* @__PURE__ */ n("label", { children: [
        /* @__PURE__ */ t("span", { style: d, children: "Reason (required)" }),
        /* @__PURE__ */ t("textarea", { rows: 2, style: j, value: _, onChange: (h) => c(h.target.value), placeholder: "Why is this being rejected?" })
      ] }),
      /* @__PURE__ */ n("div", { style: { marginTop: 8, display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ t(m, { disabled: f || !_.trim(), onClick: () => s(() => r("post", `/proposals/${e}/reject`, { reason: _ }), "Rejected"), children: "Confirm reject" }),
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => v("view"), children: "Cancel" })
      ] })
    ] }),
    Y && u === "view" && /* @__PURE__ */ n("div", { style: { marginTop: 10, display: "flex", gap: 8 }, children: [
      /* @__PURE__ */ t(m, { disabled: f, onClick: () => s(() => r("post", `/proposals/${e}/approve`, {}), "Approved"), children: "Approve" }),
      /* @__PURE__ */ t(m, { disabled: f, onClick: () => {
        c(""), v("reject");
      }, children: "Reject…" }),
      /* @__PURE__ */ t(m, { disabled: f, onClick: w, children: "Edit" })
    ] })
  ] });
}
function re({ onChanged: e }) {
  const { call: a } = N(), [l, r] = g("pending"), [o, i] = g(null), p = A(async () => {
    const u = await a("get", `/proposals?status=${l}`);
    i(u.proposals.map((v) => v.id));
  }, [a, l]);
  return W(() => {
    p().catch(() => {
    });
  }, [p]), /* @__PURE__ */ n(L, { children: [
    /* @__PURE__ */ t(M, { tabs: [["pending", "Pending"], ["approved", "Approved"], ["rejected", "Rejected"], ["exported", "Exported"]], value: l, onChange: r }),
    o === null ? /* @__PURE__ */ t("div", { style: d, children: "Loading…" }) : o.length === 0 ? /* @__PURE__ */ t(X, { title: `No ${l} proposals`, description: "Run the scout, or check the Watch list tab." }) : o.map((u) => /* @__PURE__ */ t(ae, { id: u, status: l, onChanged: () => {
      p().catch(() => {
      }), e();
    } }, `${l}-${u}`))
  ] });
}
function le({ state: e, reload: a }) {
  const { call: l, notify: r } = N(), [o, i] = g(""), [p, u] = g(null), [v, _] = g(null), [c, y] = g(e.settings.eventweft_path), b = e.run_active, f = async () => {
    try {
      await l("post", "/watchlist", { url: o }), i(""), a();
    } catch {
    }
  }, E = async () => {
    try {
      await l("post", "/run", {}), r("Scout run requested");
    } catch {
    }
    a();
  }, k = async (s) => {
    _(s), u((await l("get", `/runs/${s}/log`)).log);
  };
  return /* @__PURE__ */ n(L, { children: [
    /* @__PURE__ */ n(T, { children: [
      /* @__PURE__ */ t($, { children: "Scout" }),
      /* @__PURE__ */ n("div", { style: { display: "flex", gap: 10, alignItems: "center" }, children: [
        /* @__PURE__ */ t(m, { disabled: !!b, onClick: E, children: b ? "Run in progress…" : "Run scout now" }),
        /* @__PURE__ */ t("span", { style: d, children: "Also runs daily at 06:00 local time." })
      ] })
    ] }),
    /* @__PURE__ */ n(T, { children: [
      /* @__PURE__ */ n($, { children: [
        "Watch list (",
        e.watchlist.length,
        ")"
      ] }),
      /* @__PURE__ */ n("div", { style: { display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ t("input", { style: j, placeholder: "https://… (http or https)", value: o, onChange: (s) => i(s.target.value), onKeyDown: (s) => s.key === "Enter" && f() }),
        /* @__PURE__ */ t(m, { onClick: f, disabled: !o.trim(), children: "Add URL" })
      ] }),
      e.watchlist.map((s) => /* @__PURE__ */ n("div", { style: C, children: [
        /* @__PURE__ */ t("a", { href: s.url, target: "_blank", rel: "noreferrer noopener", children: s.title || s.url }),
        /* @__PURE__ */ n("div", { style: d, children: [
          s.publisher ?? "",
          " ",
          s.source_type ? `· ${s.source_type}` : "",
          " · ",
          s.origin === "seed" ? "from evidence.yaml" : "added in the UI"
        ] }),
        /* @__PURE__ */ n("div", { style: d, children: [
          "last check: ",
          s.last_checked_at ?? "never",
          " · ",
          s.last_status ?? "-",
          s.last_error ? ` · ${s.last_error}` : ""
        ] }),
        /* @__PURE__ */ t(m, { onClick: async () => {
          await l("del", "/watchlist", { url: s.url }), a();
        }, children: "Remove" })
      ] }, s.url))
    ] }),
    /* @__PURE__ */ n(T, { children: [
      /* @__PURE__ */ t($, { children: "Runs" }),
      e.runs.length === 0 && /* @__PURE__ */ t("div", { style: d, children: "No runs yet." }),
      e.runs.map((s) => /* @__PURE__ */ n("div", { style: C, children: [
        /* @__PURE__ */ n("b", { children: [
          "#",
          s.id
        ] }),
        " ",
        s.trigger,
        " · ",
        s.status,
        " · ",
        s.started_at ?? s.requested_at,
        /* @__PURE__ */ t(Z, { r: s }),
        s.summary && /* @__PURE__ */ t("div", { style: s.status === "abandoned" ? { color: "var(--danger, #f87171)", ...R, whiteSpace: "pre-wrap", wordBreak: "break-word" } : void 0, children: s.summary }),
        /* @__PURE__ */ t(m, { onClick: () => k(s.id), children: "Show log" }),
        v === s.id && p && /* @__PURE__ */ t("div", { style: { marginTop: 6 }, children: p.length === 0 ? /* @__PURE__ */ t("span", { style: d, children: "empty" }) : p.map((w) => /* @__PURE__ */ n("div", { style: R, children: [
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
      ] }, s.id))
    ] }),
    /* @__PURE__ */ n(T, { children: [
      /* @__PURE__ */ t($, { children: "Setting" }),
      /* @__PURE__ */ n("label", { children: [
        /* @__PURE__ */ t("span", { style: d, children: "EVENTWEFT repository path (evidence.yaml and its MCP server are found from here)" }),
        /* @__PURE__ */ t("input", { style: j, value: c, onChange: (s) => y(s.target.value) })
      ] }),
      /* @__PURE__ */ t("div", { style: { marginTop: 6 }, children: /* @__PURE__ */ t(m, { onClick: async () => {
        await l("put", "/settings", { eventweft_path: c }), r("Saved"), a();
      }, children: "Save path" }) })
    ] })
  ] });
}
function se({ state: e, reload: a }) {
  var _;
  const { call: l, notify: r } = N(), [o, i] = g(null), p = ((_ = e.counts) == null ? void 0 : _.approved) ?? 0, u = async () => {
    try {
      const c = await l("post", "/export", {});
      i(c), r("Export written"), a();
    } catch {
    }
  }, v = (c) => {
    var y, b, f, E;
    return /* @__PURE__ */ n("div", { style: C, children: [
      /* @__PURE__ */ t("div", { style: R, children: c.folder }),
      /* @__PURE__ */ n("div", { children: [
        "Claims: ",
        Object.entries(c.claims ?? c.claim_map ?? {}).map(([k, s]) => `${k} ← ${s.proposal_id}`).join(", ")
      ] }),
      /* @__PURE__ */ n("div", { children: [
        "Validation through EVENTWEFT's read_seed: ",
        ((y = c.validation) == null ? void 0 : y.ok) === !0 ? "passed" : ((b = c.validation) == null ? void 0 : b.ok) === !1 ? "FAILED" : "not run",
        " ",
        /* @__PURE__ */ t("span", { style: d, children: (f = c.validation) == null ? void 0 : f.detail })
      ] }),
      ((E = c.files) == null ? void 0 : E.patch) && /* @__PURE__ */ n(L, { children: [
        /* @__PURE__ */ t("div", { style: d, children: "Apply it yourself, from your terminal (the Desk will not):" }),
        /* @__PURE__ */ t("pre", { style: { ...R, whiteSpace: "pre-wrap" }, children: `cd "${e.settings.eventweft_path}" && git apply --check "${c.files.patch}" && git apply "${c.files.patch}"` })
      ] })
    ] }, c.export_id ?? c.id);
  };
  return /* @__PURE__ */ n(L, { children: [
    /* @__PURE__ */ n(T, { children: [
      /* @__PURE__ */ t($, { children: "Export approved claims" }),
      /* @__PURE__ */ t("div", { style: d, children: "Writes a YAML block and a patch into the Desk's own storage. The Desk never writes to the EVENTWEFT repository: you apply the patch." }),
      /* @__PURE__ */ t("div", { style: { marginTop: 8 }, children: /* @__PURE__ */ n(m, { disabled: p === 0, onClick: u, children: [
        "Export ",
        p,
        " approved"
      ] }) }),
      o && v(o)
    ] }),
    /* @__PURE__ */ n(T, { children: [
      /* @__PURE__ */ t($, { children: "Previous exports" }),
      (e.exports ?? []).length === 0 ? /* @__PURE__ */ t("div", { style: d, children: "None yet." }) : e.exports.map((c) => v({ ...c, export_id: c.id }))
    ] })
  ] });
}
function he() {
  var _, c;
  const { call: e } = N(), [a, l] = g("review"), [r, o] = g(null), [i, p] = g(null), u = A(async () => {
    try {
      o(await e("get", "/state")), p(null);
    } catch (y) {
      p(J(y));
    }
  }, [e]);
  W(() => {
    u();
    const y = setInterval(u, 15e3);
    return () => clearInterval(y);
  }, [u]);
  const v = ((_ = r == null ? void 0 : r.counts) == null ? void 0 : _.pending) ?? 0;
  return /* @__PURE__ */ n(L, { children: [
    /* @__PURE__ */ t(Q, { title: "EVENTWEFT Evidence Desk", subtitle: "A scout drafts claims from watched sources. You approve every change." }),
    /* @__PURE__ */ n("div", { className: "px-6 pb-8 overflow-y-auto flex-1 min-h-0", style: { padding: "0 24px 32px", overflowY: "auto" }, children: [
      i && /* @__PURE__ */ n("div", { style: { ...C, borderColor: "#a33" }, children: [
        "Could not reach the Desk backend: ",
        i
      ] }),
      r ? /* @__PURE__ */ n(L, { children: [
        /* @__PURE__ */ t(
          M,
          {
            value: a,
            onChange: l,
            tabs: [["review", `Review queue (${v})`], ["watch", "Watch list and runs"], ["export", `Export (${((c = r.counts) == null ? void 0 : c.approved) ?? 0} approved)`]]
          }
        ),
        a === "review" && /* @__PURE__ */ t(re, { onChanged: u }),
        a === "watch" && /* @__PURE__ */ t(le, { state: r, reload: u }),
        a === "export" && /* @__PURE__ */ t(se, { state: r, reload: u })
      ] }) : /* @__PURE__ */ t("div", { style: d, children: "Loading…" })
    ] })
  ] });
}
export {
  he as default
};
