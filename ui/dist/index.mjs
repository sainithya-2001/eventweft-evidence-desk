import { jsxs as n, Fragment as L, jsx as t } from "react/jsx-runtime";
import { useState as g, useCallback as W, useEffect as q } from "react";
import { useAppApi as G, useNotify as K } from "@kirocrew/app-sdk";
import { PageHeader as Q, EmptyState as X, Card as E, CardTitle as $, Btn as m } from "@kirocrew/app-sdk/ui";
const O = "/apps/evidence-desk/api", S = { border: "1px solid var(--border, #3a3f4b)", borderRadius: 8, padding: 10, marginTop: 8 }, j = { fontFamily: "ui-monospace, Menlo, Consolas, monospace", fontSize: 12 }, d = { opacity: 0.7, fontSize: 12 }, x = (e) => ({ background: e, borderRadius: 999, padding: "2px 8px", fontSize: 12, marginRight: 6, display: "inline-block" }), A = { width: "100%", boxSizing: "border-box", padding: 6, borderRadius: 6, border: "1px solid var(--border, #3a3f4b)", background: "transparent", color: "inherit", font: "inherit" };
function M(e) {
  const i = (e == null ? void 0 : e.body) ?? (e == null ? void 0 : e.response) ?? e, l = (i == null ? void 0 : i.message) ?? (e == null ? void 0 : e.message) ?? String(e), r = ((i == null ? void 0 : i.violations) ?? []).map((o) => `${o.code}: ${o.message}`).join("; ");
  return r ? `${l} (${r})` : l;
}
function N() {
  const e = G(), i = K();
  return { call: W(async (r, o, a) => {
    try {
      const p = e[r];
      return await (a === void 0 ? p.call(e, O + o) : p.call(e, O + o, a));
    } catch (p) {
      throw i(M(p)), p;
    }
  }, [e, i]), notify: i };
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
  const i = e.pages_failed_detail ?? [];
  return /* @__PURE__ */ n("div", { style: d, children: [
    "pages read ",
    e.pages_read,
    " · unchanged ",
    e.pages_unchanged ?? "–",
    " · failed ",
    e.pages_failed,
    i.length > 0 && ` (${i.map((l) => `${l.http_status ? `HTTP ${l.http_status}` : l.code}: ${ee(l.url)}`).join(", ")})`,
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
    !!e.reread_all && /* @__PURE__ */ t("span", { style: { ...x("#5a4a2e"), marginLeft: 6 }, children: "re-read all pages" })
  ] });
}
function ee(e) {
  try {
    return new URL(e).host;
  } catch {
    return e;
  }
}
function Y({ tabs: e, value: i, onChange: l }) {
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
        background: i === r ? "var(--accent, #6d5efc)" : "transparent",
        fontWeight: i === r ? 600 : 400
      },
      children: o
    },
    r
  )) });
}
function te({ value: e }) {
  return /* @__PURE__ */ t("pre", { style: { ...j, maxHeight: 280, overflow: "auto", whiteSpace: "pre-wrap", margin: 0 }, children: JSON.stringify(e, null, 2) });
}
function J({ name: e, value: i }) {
  const l = JSON.stringify(i).length;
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
    /* @__PURE__ */ t(te, { value: i })
  ] });
}
function ne({ checks: e }) {
  var a, p;
  const i = (e == null ? void 0 : e.scout) ?? {}, l = i.ground_stop ?? {}, r = ((a = e == null ? void 0 : e.desk) == null ? void 0 : a.raw) ?? {}, o = l.assessment ?? "none";
  return /* @__PURE__ */ n("div", { style: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 10, marginTop: 8 }, children: [
    /* @__PURE__ */ n("div", { style: S, children: [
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
        i.eventweft_status ?? "unknown",
        "; tools: ",
        (i.tools_called ?? []).join(", ") || "none recorded",
        ". You decide."
      ] }),
      (i.duplicate_candidates ?? []).length > 0 && /* @__PURE__ */ n("div", { style: { ...d, marginTop: 4 }, children: [
        "Scout thinks it matches: ",
        i.duplicate_candidates.join(", ")
      ] })
    ] }),
    /* @__PURE__ */ n("div", { style: S, children: [
      /* @__PURE__ */ t("b", { children: "Raw EVENTWEFT output (fetched by the Desk, not the agent)" }),
      r.unavailable && /* @__PURE__ */ n("div", { style: d, children: [
        "Unavailable: ",
        r.unavailable
      ] }),
      r.skipped && /* @__PURE__ */ n("div", { style: d, children: [
        "Not fetched: ",
        r.skipped
      ] }),
      r.get_ground_stop_candidates && /* @__PURE__ */ t(J, { name: "get_ground_stop_candidates", value: r.get_ground_stop_candidates }),
      r.find_conflicts && /* @__PURE__ */ t(J, { name: "find_conflicts", value: r.find_conflicts }),
      ((p = e == null ? void 0 : e.desk) == null ? void 0 : p.raw_fetched_at) && /* @__PURE__ */ n("div", { style: { ...d, marginTop: 4 }, children: [
        "fetched ",
        e.desk.raw_fetched_at
      ] })
    ] })
  ] });
}
function ae({ p: e }) {
  var l, r, o;
  const i = ((l = e.checks) == null ? void 0 : l.snapshot) ?? {};
  return /* @__PURE__ */ n("details", { style: { marginTop: 8 }, children: [
    /* @__PURE__ */ t("summary", { children: "Audit trail" }),
    /* @__PURE__ */ n("div", { style: { ...d, margin: "6px 0" }, children: [
      "Page fetched ",
      i.fetched_at ?? ((r = e.snapshot) == null ? void 0 : r.fetched_at),
      "; SHA-256 ",
      /* @__PURE__ */ t("span", { style: j, children: i.content_hash ?? ((o = e.snapshot) == null ? void 0 : o.content_hash) }),
      "; run ",
      e.run_id ?? "-",
      "; created ",
      e.created_at
    ] }),
    (e.events ?? []).map((a) => /* @__PURE__ */ n("div", { style: { ...j, padding: "2px 0" }, children: [
      a.at,
      " ",
      a.kind,
      " ",
      a.kind !== "created" ? JSON.stringify(a.detail) : ""
    ] }, a.id)),
    e.decision_reason && /* @__PURE__ */ n("div", { style: { marginTop: 4 }, children: [
      "Reviewer reason: ",
      e.decision_reason
    ] })
  ] });
}
function ie({ id: e, status: i, onChanged: l }) {
  var F, V, I, U, z, B, H;
  const { call: r, notify: o } = N(), [a, p] = g(null), [u, v] = g("view"), [_, c] = g(""), [y, b] = g({}), [f, w] = g(!1), k = W(async () => {
    p(await r("get", `/proposals/${e}`));
  }, [r, e]);
  if (q(() => {
    k().catch(() => {
    });
  }, [k]), !a) return /* @__PURE__ */ t(E, { children: /* @__PURE__ */ n("div", { style: d, children: [
    "Loading ",
    e,
    "…"
  ] }) });
  const T = async (h, R) => {
    w(!0);
    try {
      await h(), o(R), v("view"), await k(), l();
    } catch {
    } finally {
      w(!1);
    }
  }, D = () => {
    b({ text: a.text, excerpt: a.excerpt, locator: a.locator, valid_time: a.valid_time ?? "", uncertainty_note: a.uncertainty_note ?? "", confidence: a.confidence }), v("edit");
  }, s = () => r("post", `/proposals/${e}/edit`, { ...y, valid_time: y.valid_time || null, uncertainty_note: y.uncertainty_note || null }), C = a.status === "pending", P = a.duplicate_flags ?? [];
  return /* @__PURE__ */ n(E, { children: [
    /* @__PURE__ */ n($, { children: [
      a.id,
      " ",
      /* @__PURE__ */ n("span", { style: { ...d, marginLeft: 8 }, children: [
        a.status,
        a.exported_claim_id ? ` as ${a.exported_claim_id}` : ""
      ] })
    ] }),
    /* @__PURE__ */ n("div", { children: [
      /* @__PURE__ */ n("span", { style: x("#3a3f4b"), children: [
        "classification: ",
        a.classification
      ] }),
      /* @__PURE__ */ n("span", { style: x("#3a3f4b"), children: [
        "confidence: ",
        a.confidence
      ] }),
      /* @__PURE__ */ t("span", { style: x("#3a3f4b"), children: (F = a.source) == null ? void 0 : F.source_type }),
      P.length > 0 ? P.map((h, R) => /* @__PURE__ */ n("span", { style: x("#8a6d1f"), title: h.rule, children: [
        "duplicate of ",
        h.claim_id,
        " (",
        h.rule,
        ")"
      ] }, R)) : /* @__PURE__ */ t("span", { style: x("#2e5a3a"), children: "no duplicate found" }),
      (V = a.source) != null && V.existing_source_id ? /* @__PURE__ */ n("span", { style: x("#3a3f4b"), children: [
        "source ",
        a.source.existing_source_id
      ] }) : /* @__PURE__ */ t("span", { style: x("#2e4a7a"), children: "new source" })
    ] }),
    /* @__PURE__ */ n("blockquote", { style: { margin: "10px 0", paddingLeft: 12, borderLeft: "3px solid var(--accent, #6d5efc)" }, children: [
      "“",
      a.excerpt,
      "”"
    ] }),
    /* @__PURE__ */ n("div", { children: [
      /* @__PURE__ */ t("a", { href: (I = a.source) == null ? void 0 : I.url, target: "_blank", rel: "noreferrer noopener", children: ((U = a.source) == null ? void 0 : U.title) || ((z = a.source) == null ? void 0 : z.url) }),
      /* @__PURE__ */ n("span", { style: d, children: [
        " · ",
        (B = a.source) == null ? void 0 : B.publisher,
        (H = a.source) != null && H.published_on ? ` · ${a.source.published_on}` : ""
      ] })
    ] }),
    /* @__PURE__ */ n("div", { style: { marginTop: 4 }, children: [
      /* @__PURE__ */ t("b", { children: "Locator:" }),
      " ",
      a.locator
    ] }),
    /* @__PURE__ */ n("div", { style: { marginTop: 4 }, children: [
      /* @__PURE__ */ t("b", { children: "Statement:" }),
      " ",
      a.text
    ] }),
    /* @__PURE__ */ n("div", { style: { marginTop: 4 }, children: [
      /* @__PURE__ */ t("b", { children: "Valid time:" }),
      " ",
      a.valid_time ?? /* @__PURE__ */ t("span", { style: d, children: "none stated" }),
      a.uncertainty_note && /* @__PURE__ */ n("span", { style: d, children: [
        " · ",
        a.uncertainty_note
      ] })
    ] }),
    /* @__PURE__ */ t(ne, { checks: a.checks }),
    /* @__PURE__ */ t(ae, { p: a }),
    u === "edit" && /* @__PURE__ */ n("div", { style: S, children: [
      ["text", "excerpt", "locator", "valid_time", "uncertainty_note"].map((h) => /* @__PURE__ */ n("label", { style: { display: "block", marginBottom: 6 }, children: [
        /* @__PURE__ */ n("span", { style: d, children: [
          h,
          h === "excerpt" ? " (must stay verbatim in the page, max 300)" : ""
        ] }),
        h === "text" || h === "excerpt" || h === "uncertainty_note" ? /* @__PURE__ */ t("textarea", { rows: 2, style: A, value: y[h] ?? "", onChange: (R) => b({ ...y, [h]: R.target.value }) }) : /* @__PURE__ */ t("input", { style: A, value: y[h] ?? "", onChange: (R) => b({ ...y, [h]: R.target.value }) })
      ] }, h)),
      /* @__PURE__ */ n("label", { children: [
        /* @__PURE__ */ t("span", { style: d, children: "confidence " }),
        /* @__PURE__ */ t("select", { value: y.confidence, onChange: (h) => b({ ...y, confidence: h.target.value }), style: A, children: ["high", "medium", "low"].map((h) => /* @__PURE__ */ t("option", { children: h }, h)) })
      ] }),
      /* @__PURE__ */ n("div", { style: { marginTop: 8, display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => T(s, "Edit saved"), children: "Save edit" }),
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => T(async () => {
          await s(), await r("post", `/proposals/${e}/approve`, {});
        }, "Saved and approved"), children: "Save and approve" }),
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => v("view"), children: "Cancel" })
      ] })
    ] }),
    u === "reject" && /* @__PURE__ */ n("div", { style: S, children: [
      /* @__PURE__ */ n("label", { children: [
        /* @__PURE__ */ t("span", { style: d, children: "Reason (required)" }),
        /* @__PURE__ */ t("textarea", { rows: 2, style: A, value: _, onChange: (h) => c(h.target.value), placeholder: "Why is this being rejected?" })
      ] }),
      /* @__PURE__ */ n("div", { style: { marginTop: 8, display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ t(m, { disabled: f || !_.trim(), onClick: () => T(() => r("post", `/proposals/${e}/reject`, { reason: _ }), "Rejected"), children: "Confirm reject" }),
        /* @__PURE__ */ t(m, { disabled: f, onClick: () => v("view"), children: "Cancel" })
      ] })
    ] }),
    C && u === "view" && /* @__PURE__ */ n("div", { style: { marginTop: 10, display: "flex", gap: 8 }, children: [
      /* @__PURE__ */ t(m, { disabled: f, onClick: () => T(() => r("post", `/proposals/${e}/approve`, {}), "Approved"), children: "Approve" }),
      /* @__PURE__ */ t(m, { disabled: f, onClick: () => {
        c(""), v("reject");
      }, children: "Reject…" }),
      /* @__PURE__ */ t(m, { disabled: f, onClick: D, children: "Edit" })
    ] })
  ] });
}
function re({ onChanged: e }) {
  const { call: i } = N(), [l, r] = g("pending"), [o, a] = g(null), p = W(async () => {
    const u = await i("get", `/proposals?status=${l}`);
    a(u.proposals.map((v) => v.id));
  }, [i, l]);
  return q(() => {
    p().catch(() => {
    });
  }, [p]), /* @__PURE__ */ n(L, { children: [
    /* @__PURE__ */ t(Y, { tabs: [["pending", "Pending"], ["approved", "Approved"], ["rejected", "Rejected"], ["exported", "Exported"]], value: l, onChange: r }),
    o === null ? /* @__PURE__ */ t("div", { style: d, children: "Loading…" }) : o.length === 0 ? /* @__PURE__ */ t(X, { title: `No ${l} proposals`, description: "Run the scout, or check the Watch list tab." }) : o.map((u) => /* @__PURE__ */ t(ie, { id: u, status: l, onChanged: () => {
      p().catch(() => {
      }), e();
    } }, `${l}-${u}`))
  ] });
}
function le({ state: e, reload: i }) {
  const { call: l, notify: r } = N(), [o, a] = g(""), [p, u] = g(null), [v, _] = g(null), [c, y] = g(e.settings.eventweft_path), b = e.run_active, f = async () => {
    try {
      await l("post", "/watchlist", { url: o }), a(""), i();
    } catch {
    }
  }, [w, k] = g(!1), T = async () => {
    try {
      await l("post", "/run", { reread_all: w }), r(w ? "Scout run requested (re-reading all pages)" : "Scout run requested"), k(!1);
    } catch {
    }
    i();
  }, D = async (s) => {
    _(s), u((await l("get", `/runs/${s}/log`)).log);
  };
  return /* @__PURE__ */ n(L, { children: [
    /* @__PURE__ */ n(E, { children: [
      /* @__PURE__ */ t($, { children: "Scout" }),
      /* @__PURE__ */ n("div", { style: { display: "flex", gap: 10, alignItems: "center" }, children: [
        /* @__PURE__ */ t(m, { disabled: !!b, onClick: T, children: b ? "Run in progress…" : "Run scout now" }),
        /* @__PURE__ */ n("label", { style: { display: "inline-flex", alignItems: "center", gap: 4 }, title: "Normally a page with the same SHA-256 as the last finished run is skipped. Tick to read every page in full for this one run.", children: [
          /* @__PURE__ */ t("input", { type: "checkbox", checked: w, disabled: !!b, onChange: (s) => k(s.target.checked) }),
          "Re-read all pages"
        ] }),
        /* @__PURE__ */ t("span", { style: d, children: "Also runs daily at 06:00 local time. Unchanged pages are skipped unless you tick Re-read." })
      ] })
    ] }),
    /* @__PURE__ */ n(E, { children: [
      /* @__PURE__ */ n($, { children: [
        "Watch list (",
        e.watchlist.length,
        ")"
      ] }),
      /* @__PURE__ */ n("div", { style: { display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ t("input", { style: A, placeholder: "https://… (http or https)", value: o, onChange: (s) => a(s.target.value), onKeyDown: (s) => s.key === "Enter" && f() }),
        /* @__PURE__ */ t(m, { onClick: f, disabled: !o.trim(), children: "Add URL" })
      ] }),
      e.watchlist.map((s) => /* @__PURE__ */ n("div", { style: S, children: [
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
          await l("del", "/watchlist", { url: s.url }), i();
        }, children: "Remove" })
      ] }, s.url))
    ] }),
    /* @__PURE__ */ n(E, { children: [
      /* @__PURE__ */ t($, { children: "Runs" }),
      e.runs.length === 0 && /* @__PURE__ */ t("div", { style: d, children: "No runs yet." }),
      e.runs.map((s) => /* @__PURE__ */ n("div", { style: S, children: [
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
        s.summary && /* @__PURE__ */ t("div", { style: s.status === "abandoned" ? { color: "var(--danger, #f87171)", ...j, whiteSpace: "pre-wrap", wordBreak: "break-word" } : void 0, children: s.summary }),
        /* @__PURE__ */ t(m, { onClick: () => D(s.id), children: "Show log" }),
        v === s.id && p && /* @__PURE__ */ t("div", { style: { marginTop: 6 }, children: p.length === 0 ? /* @__PURE__ */ t("span", { style: d, children: "empty" }) : p.map((C) => /* @__PURE__ */ n("div", { style: j, children: [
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
      ] }, s.id))
    ] }),
    /* @__PURE__ */ n(E, { children: [
      /* @__PURE__ */ t($, { children: "Setting" }),
      /* @__PURE__ */ n("label", { children: [
        /* @__PURE__ */ t("span", { style: d, children: "EVENTWEFT repository path (evidence.yaml and its MCP server are found from here)" }),
        /* @__PURE__ */ t("input", { style: A, value: c, onChange: (s) => y(s.target.value) })
      ] }),
      /* @__PURE__ */ t("div", { style: { marginTop: 6 }, children: /* @__PURE__ */ t(m, { onClick: async () => {
        await l("put", "/settings", { eventweft_path: c }), r("Saved"), i();
      }, children: "Save path" }) })
    ] })
  ] });
}
function se({ state: e, reload: i }) {
  var _;
  const { call: l, notify: r } = N(), [o, a] = g(null), p = ((_ = e.counts) == null ? void 0 : _.approved) ?? 0, u = async () => {
    try {
      const c = await l("post", "/export", {});
      a(c), r("Export written"), i();
    } catch {
    }
  }, v = (c) => {
    var y, b, f, w;
    return /* @__PURE__ */ n("div", { style: S, children: [
      /* @__PURE__ */ t("div", { style: j, children: c.folder }),
      /* @__PURE__ */ n("div", { children: [
        "Claims: ",
        Object.entries(c.claims ?? c.claim_map ?? {}).map(([k, T]) => `${k} ← ${T.proposal_id}`).join(", ")
      ] }),
      /* @__PURE__ */ n("div", { children: [
        "Validation through EVENTWEFT's read_seed: ",
        ((y = c.validation) == null ? void 0 : y.ok) === !0 ? "passed" : ((b = c.validation) == null ? void 0 : b.ok) === !1 ? "FAILED" : "not run",
        " ",
        /* @__PURE__ */ t("span", { style: d, children: (f = c.validation) == null ? void 0 : f.detail })
      ] }),
      ((w = c.files) == null ? void 0 : w.patch) && /* @__PURE__ */ n(L, { children: [
        /* @__PURE__ */ t("div", { style: d, children: "Apply it yourself, from your terminal (the Desk will not):" }),
        /* @__PURE__ */ t("pre", { style: { ...j, whiteSpace: "pre-wrap" }, children: `cd "${e.settings.eventweft_path}" && git apply --check "${c.files.patch}" && git apply "${c.files.patch}"` })
      ] })
    ] }, c.export_id ?? c.id);
  };
  return /* @__PURE__ */ n(L, { children: [
    /* @__PURE__ */ n(E, { children: [
      /* @__PURE__ */ t($, { children: "Export approved claims" }),
      /* @__PURE__ */ t("div", { style: d, children: "Writes a YAML block and a patch into the Desk's own storage. The Desk never writes to the EVENTWEFT repository: you apply the patch." }),
      /* @__PURE__ */ t("div", { style: { marginTop: 8 }, children: /* @__PURE__ */ n(m, { disabled: p === 0, onClick: u, children: [
        "Export ",
        p,
        " approved"
      ] }) }),
      o && v(o)
    ] }),
    /* @__PURE__ */ n(E, { children: [
      /* @__PURE__ */ t($, { children: "Previous exports" }),
      (e.exports ?? []).length === 0 ? /* @__PURE__ */ t("div", { style: d, children: "None yet." }) : e.exports.map((c) => v({ ...c, export_id: c.id }))
    ] })
  ] });
}
function he() {
  var _, c;
  const { call: e } = N(), [i, l] = g("review"), [r, o] = g(null), [a, p] = g(null), u = W(async () => {
    try {
      o(await e("get", "/state")), p(null);
    } catch (y) {
      p(M(y));
    }
  }, [e]);
  q(() => {
    u();
    const y = setInterval(u, 15e3);
    return () => clearInterval(y);
  }, [u]);
  const v = ((_ = r == null ? void 0 : r.counts) == null ? void 0 : _.pending) ?? 0;
  return /* @__PURE__ */ n(L, { children: [
    /* @__PURE__ */ t(Q, { title: "EVENTWEFT Evidence Desk", subtitle: "A scout drafts claims from watched sources. You approve every change." }),
    /* @__PURE__ */ n("div", { className: "px-6 pb-8 overflow-y-auto flex-1 min-h-0", style: { padding: "0 24px 32px", overflowY: "auto" }, children: [
      a && /* @__PURE__ */ n("div", { style: { ...S, borderColor: "#a33" }, children: [
        "Could not reach the Desk backend: ",
        a
      ] }),
      r ? /* @__PURE__ */ n(L, { children: [
        /* @__PURE__ */ t(
          Y,
          {
            value: i,
            onChange: l,
            tabs: [["review", `Review queue (${v})`], ["watch", "Watch list and runs"], ["export", `Export (${((c = r.counts) == null ? void 0 : c.approved) ?? 0} approved)`]]
          }
        ),
        i === "review" && /* @__PURE__ */ t(re, { onChanged: u }),
        i === "watch" && /* @__PURE__ */ t(le, { state: r, reload: u }),
        i === "export" && /* @__PURE__ */ t(se, { state: r, reload: u })
      ] }) : /* @__PURE__ */ t("div", { style: d, children: "Loading…" })
    ] })
  ] });
}
export {
  he as default
};
