import { jsxs as t, Fragment as A, jsx as e } from "react/jsx-runtime";
import { useState as v, useCallback as N, useEffect as W } from "react";
import { useAppApi as G, useNotify as K } from "@kirocrew/app-sdk";
import { PageHeader as Q, EmptyState as X, Card as T, CardTitle as $, Btn as f } from "@kirocrew/app-sdk/ui";
const M = "/apps/evidence-desk/api", C = { border: "1px solid var(--border, #3a3f4b)", borderRadius: 8, padding: 10, marginTop: 8 }, R = { fontFamily: "ui-monospace, Menlo, Consolas, monospace", fontSize: 12 }, o = { opacity: 0.7, fontSize: 12 }, x = (n) => ({ background: n, borderRadius: 999, padding: "2px 8px", fontSize: 12, marginRight: 6, display: "inline-block" }), j = { width: "100%", boxSizing: "border-box", padding: 6, borderRadius: 6, border: "1px solid var(--border, #3a3f4b)", background: "transparent", color: "inherit", font: "inherit" };
function H(n) {
  const l = (n == null ? void 0 : n.body) ?? (n == null ? void 0 : n.response) ?? n, s = (l == null ? void 0 : l.message) ?? (n == null ? void 0 : n.message) ?? String(n), r = ((l == null ? void 0 : l.violations) ?? []).map((d) => `${d.code}: ${d.message}`).join("; ");
  return r ? `${s} (${r})` : s;
}
function L() {
  const n = G(), l = K();
  return { call: N(async (r, d, i) => {
    try {
      const p = n[r];
      return await (i === void 0 ? p.call(n, M + d) : p.call(n, M + d, i));
    } catch (p) {
      throw l(H(p)), p;
    }
  }, [n, l]), notify: l };
}
function J({ tabs: n, value: l, onChange: s }) {
  return /* @__PURE__ */ e("div", { style: { display: "flex", gap: 6, margin: "0 0 12px" }, children: n.map(([r, d]) => /* @__PURE__ */ e(
    "button",
    {
      onClick: () => s(r),
      style: {
        padding: "6px 12px",
        borderRadius: 6,
        border: "1px solid var(--border, #3a3f4b)",
        cursor: "pointer",
        color: "inherit",
        background: l === r ? "var(--accent, #6d5efc)" : "transparent",
        fontWeight: l === r ? 600 : 400
      },
      children: d
    },
    r
  )) });
}
function Y({ value: n }) {
  return /* @__PURE__ */ e("pre", { style: { ...R, maxHeight: 280, overflow: "auto", whiteSpace: "pre-wrap", margin: 0 }, children: JSON.stringify(n, null, 2) });
}
function Z({ checks: n }) {
  var i, p;
  const l = (n == null ? void 0 : n.scout) ?? {}, s = l.ground_stop ?? {}, r = ((i = n == null ? void 0 : n.desk) == null ? void 0 : i.raw) ?? {}, d = s.assessment ?? "none";
  return /* @__PURE__ */ t("div", { style: { display: "grid", gridTemplateColumns: "repeat(auto-fit, minmax(280px, 1fr))", gap: 10, marginTop: 8 }, children: [
    /* @__PURE__ */ t("div", { style: C, children: [
      /* @__PURE__ */ e("b", { children: "Scout's assessment (agent judgment)" }),
      /* @__PURE__ */ t("div", { style: { marginTop: 6 }, children: [
        /* @__PURE__ */ e("span", { style: x(d === "contradict" ? "#7a2e2e" : d === "agree" ? "#2e5a3a" : d === "add" ? "#2e4a7a" : "#444"), children: d }),
        s.boundary && /* @__PURE__ */ t("span", { style: o, children: [
          "boundary: ",
          s.boundary
        ] })
      ] }),
      s.candidate && /* @__PURE__ */ t("div", { style: o, children: [
        "compared with: ",
        s.candidate
      ] }),
      s.reason && /* @__PURE__ */ e("div", { style: { marginTop: 4 }, children: s.reason }),
      /* @__PURE__ */ t("div", { style: { ...o, marginTop: 6 }, children: [
        "Not a fact. EVENTWEFT checked by the scout: ",
        l.eventweft_status ?? "unknown",
        "; tools: ",
        (l.tools_called ?? []).join(", ") || "none recorded",
        ". You decide."
      ] }),
      (l.duplicate_candidates ?? []).length > 0 && /* @__PURE__ */ t("div", { style: { ...o, marginTop: 4 }, children: [
        "Scout thinks it matches: ",
        l.duplicate_candidates.join(", ")
      ] })
    ] }),
    /* @__PURE__ */ t("div", { style: C, children: [
      /* @__PURE__ */ e("b", { children: "Raw EVENTWEFT output (fetched by the Desk, not the agent)" }),
      r.unavailable && /* @__PURE__ */ t("div", { style: o, children: [
        "Unavailable: ",
        r.unavailable
      ] }),
      r.skipped && /* @__PURE__ */ t("div", { style: o, children: [
        "Not fetched: ",
        r.skipped
      ] }),
      r.get_ground_stop_candidates && /* @__PURE__ */ t("details", { style: { marginTop: 6 }, children: [
        /* @__PURE__ */ e("summary", { children: "get_ground_stop_candidates" }),
        /* @__PURE__ */ e(Y, { value: r.get_ground_stop_candidates })
      ] }),
      r.find_conflicts && /* @__PURE__ */ t("details", { style: { marginTop: 6 }, children: [
        /* @__PURE__ */ e("summary", { children: "find_conflicts" }),
        /* @__PURE__ */ e(Y, { value: r.find_conflicts })
      ] }),
      ((p = n == null ? void 0 : n.desk) == null ? void 0 : p.raw_fetched_at) && /* @__PURE__ */ t("div", { style: { ...o, marginTop: 4 }, children: [
        "fetched ",
        n.desk.raw_fetched_at
      ] })
    ] })
  ] });
}
function ee({ p: n }) {
  var s, r, d;
  const l = ((s = n.checks) == null ? void 0 : s.snapshot) ?? {};
  return /* @__PURE__ */ t("details", { style: { marginTop: 8 }, children: [
    /* @__PURE__ */ e("summary", { children: "Audit trail" }),
    /* @__PURE__ */ t("div", { style: { ...o, margin: "6px 0" }, children: [
      "Page fetched ",
      l.fetched_at ?? ((r = n.snapshot) == null ? void 0 : r.fetched_at),
      "; SHA-256 ",
      /* @__PURE__ */ e("span", { style: R, children: l.content_hash ?? ((d = n.snapshot) == null ? void 0 : d.content_hash) }),
      "; run ",
      n.run_id ?? "-",
      "; created ",
      n.created_at
    ] }),
    (n.events ?? []).map((i) => /* @__PURE__ */ t("div", { style: { ...R, padding: "2px 0" }, children: [
      i.at,
      " ",
      i.kind,
      " ",
      i.kind !== "created" ? JSON.stringify(i.detail) : ""
    ] }, i.id)),
    n.decision_reason && /* @__PURE__ */ t("div", { style: { marginTop: 4 }, children: [
      "Reviewer reason: ",
      n.decision_reason
    ] })
  ] });
}
function te({ id: n, status: l, onChanged: s }) {
  var P, V, q, I, B, U, z;
  const { call: r, notify: d } = L(), [i, p] = v(null), [u, g] = v("view"), [b, c] = v(""), [y, _] = v({}), [m, E] = v(!1), k = N(async () => {
    p(await r("get", `/proposals/${n}`));
  }, [r, n]);
  if (W(() => {
    k().catch(() => {
    });
  }, [k]), !i) return /* @__PURE__ */ e(T, { children: /* @__PURE__ */ t("div", { style: o, children: [
    "Loading ",
    n,
    "…"
  ] }) });
  const a = async (h, S) => {
    E(!0);
    try {
      await h(), d(S), g("view"), await k(), s();
    } catch {
    } finally {
      E(!1);
    }
  }, w = () => {
    _({ text: i.text, excerpt: i.excerpt, locator: i.locator, valid_time: i.valid_time ?? "", uncertainty_note: i.uncertainty_note ?? "", confidence: i.confidence }), g("edit");
  }, D = () => r("post", `/proposals/${n}/edit`, { ...y, valid_time: y.valid_time || null, uncertainty_note: y.uncertainty_note || null }), O = i.status === "pending", F = i.duplicate_flags ?? [];
  return /* @__PURE__ */ t(T, { children: [
    /* @__PURE__ */ t($, { children: [
      i.id,
      " ",
      /* @__PURE__ */ t("span", { style: { ...o, marginLeft: 8 }, children: [
        i.status,
        i.exported_claim_id ? ` as ${i.exported_claim_id}` : ""
      ] })
    ] }),
    /* @__PURE__ */ t("div", { children: [
      /* @__PURE__ */ t("span", { style: x("#3a3f4b"), children: [
        "classification: ",
        i.classification
      ] }),
      /* @__PURE__ */ t("span", { style: x("#3a3f4b"), children: [
        "confidence: ",
        i.confidence
      ] }),
      /* @__PURE__ */ e("span", { style: x("#3a3f4b"), children: (P = i.source) == null ? void 0 : P.source_type }),
      F.length > 0 ? F.map((h, S) => /* @__PURE__ */ t("span", { style: x("#8a6d1f"), title: h.rule, children: [
        "duplicate of ",
        h.claim_id,
        " (",
        h.rule,
        ")"
      ] }, S)) : /* @__PURE__ */ e("span", { style: x("#2e5a3a"), children: "no duplicate found" }),
      (V = i.source) != null && V.existing_source_id ? /* @__PURE__ */ t("span", { style: x("#3a3f4b"), children: [
        "source ",
        i.source.existing_source_id
      ] }) : /* @__PURE__ */ e("span", { style: x("#2e4a7a"), children: "new source" })
    ] }),
    /* @__PURE__ */ t("blockquote", { style: { margin: "10px 0", paddingLeft: 12, borderLeft: "3px solid var(--accent, #6d5efc)" }, children: [
      "“",
      i.excerpt,
      "”"
    ] }),
    /* @__PURE__ */ t("div", { children: [
      /* @__PURE__ */ e("a", { href: (q = i.source) == null ? void 0 : q.url, target: "_blank", rel: "noreferrer noopener", children: ((I = i.source) == null ? void 0 : I.title) || ((B = i.source) == null ? void 0 : B.url) }),
      /* @__PURE__ */ t("span", { style: o, children: [
        " · ",
        (U = i.source) == null ? void 0 : U.publisher,
        (z = i.source) != null && z.published_on ? ` · ${i.source.published_on}` : ""
      ] })
    ] }),
    /* @__PURE__ */ t("div", { style: { marginTop: 4 }, children: [
      /* @__PURE__ */ e("b", { children: "Locator:" }),
      " ",
      i.locator
    ] }),
    /* @__PURE__ */ t("div", { style: { marginTop: 4 }, children: [
      /* @__PURE__ */ e("b", { children: "Statement:" }),
      " ",
      i.text
    ] }),
    /* @__PURE__ */ t("div", { style: { marginTop: 4 }, children: [
      /* @__PURE__ */ e("b", { children: "Valid time:" }),
      " ",
      i.valid_time ?? /* @__PURE__ */ e("span", { style: o, children: "none stated" }),
      i.uncertainty_note && /* @__PURE__ */ t("span", { style: o, children: [
        " · ",
        i.uncertainty_note
      ] })
    ] }),
    /* @__PURE__ */ e(Z, { checks: i.checks }),
    /* @__PURE__ */ e(ee, { p: i }),
    u === "edit" && /* @__PURE__ */ t("div", { style: C, children: [
      ["text", "excerpt", "locator", "valid_time", "uncertainty_note"].map((h) => /* @__PURE__ */ t("label", { style: { display: "block", marginBottom: 6 }, children: [
        /* @__PURE__ */ t("span", { style: o, children: [
          h,
          h === "excerpt" ? " (must stay verbatim in the page, max 300)" : ""
        ] }),
        h === "text" || h === "excerpt" || h === "uncertainty_note" ? /* @__PURE__ */ e("textarea", { rows: 2, style: j, value: y[h] ?? "", onChange: (S) => _({ ...y, [h]: S.target.value }) }) : /* @__PURE__ */ e("input", { style: j, value: y[h] ?? "", onChange: (S) => _({ ...y, [h]: S.target.value }) })
      ] }, h)),
      /* @__PURE__ */ t("label", { children: [
        /* @__PURE__ */ e("span", { style: o, children: "confidence " }),
        /* @__PURE__ */ e("select", { value: y.confidence, onChange: (h) => _({ ...y, confidence: h.target.value }), style: j, children: ["high", "medium", "low"].map((h) => /* @__PURE__ */ e("option", { children: h }, h)) })
      ] }),
      /* @__PURE__ */ t("div", { style: { marginTop: 8, display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ e(f, { disabled: m, onClick: () => a(D, "Edit saved"), children: "Save edit" }),
        /* @__PURE__ */ e(f, { disabled: m, onClick: () => a(async () => {
          await D(), await r("post", `/proposals/${n}/approve`, {});
        }, "Saved and approved"), children: "Save and approve" }),
        /* @__PURE__ */ e(f, { disabled: m, onClick: () => g("view"), children: "Cancel" })
      ] })
    ] }),
    u === "reject" && /* @__PURE__ */ t("div", { style: C, children: [
      /* @__PURE__ */ t("label", { children: [
        /* @__PURE__ */ e("span", { style: o, children: "Reason (required)" }),
        /* @__PURE__ */ e("textarea", { rows: 2, style: j, value: b, onChange: (h) => c(h.target.value), placeholder: "Why is this being rejected?" })
      ] }),
      /* @__PURE__ */ t("div", { style: { marginTop: 8, display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ e(f, { disabled: m || !b.trim(), onClick: () => a(() => r("post", `/proposals/${n}/reject`, { reason: b }), "Rejected"), children: "Confirm reject" }),
        /* @__PURE__ */ e(f, { disabled: m, onClick: () => g("view"), children: "Cancel" })
      ] })
    ] }),
    O && u === "view" && /* @__PURE__ */ t("div", { style: { marginTop: 10, display: "flex", gap: 8 }, children: [
      /* @__PURE__ */ e(f, { disabled: m, onClick: () => a(() => r("post", `/proposals/${n}/approve`, {}), "Approved"), children: "Approve" }),
      /* @__PURE__ */ e(f, { disabled: m, onClick: () => {
        c(""), g("reject");
      }, children: "Reject…" }),
      /* @__PURE__ */ e(f, { disabled: m, onClick: w, children: "Edit" })
    ] })
  ] });
}
function ne({ onChanged: n }) {
  const { call: l } = L(), [s, r] = v("pending"), [d, i] = v(null), p = N(async () => {
    const u = await l("get", `/proposals?status=${s}`);
    i(u.proposals.map((g) => g.id));
  }, [l, s]);
  return W(() => {
    p().catch(() => {
    });
  }, [p]), /* @__PURE__ */ t(A, { children: [
    /* @__PURE__ */ e(J, { tabs: [["pending", "Pending"], ["approved", "Approved"], ["rejected", "Rejected"], ["exported", "Exported"]], value: s, onChange: r }),
    d === null ? /* @__PURE__ */ e("div", { style: o, children: "Loading…" }) : d.length === 0 ? /* @__PURE__ */ e(X, { title: `No ${s} proposals`, description: "Run the scout, or check the Watch list tab." }) : d.map((u) => /* @__PURE__ */ e(te, { id: u, status: s, onChanged: () => {
      p().catch(() => {
      }), n();
    } }, `${s}-${u}`))
  ] });
}
function ie({ state: n, reload: l }) {
  const { call: s, notify: r } = L(), [d, i] = v(""), [p, u] = v(null), [g, b] = v(null), [c, y] = v(n.settings.eventweft_path), _ = n.run_active, m = async () => {
    try {
      await s("post", "/watchlist", { url: d }), i(""), l();
    } catch {
    }
  }, E = async () => {
    try {
      await s("post", "/run", {}), r("Scout run requested");
    } catch {
    }
    l();
  }, k = async (a) => {
    b(a), u((await s("get", `/runs/${a}/log`)).log);
  };
  return /* @__PURE__ */ t(A, { children: [
    /* @__PURE__ */ t(T, { children: [
      /* @__PURE__ */ e($, { children: "Scout" }),
      /* @__PURE__ */ t("div", { style: { display: "flex", gap: 10, alignItems: "center" }, children: [
        /* @__PURE__ */ e(f, { disabled: !!_, onClick: E, children: _ ? "Run in progress…" : "Run scout now" }),
        /* @__PURE__ */ e("span", { style: o, children: "Also runs daily at 06:00 local time." })
      ] })
    ] }),
    /* @__PURE__ */ t(T, { children: [
      /* @__PURE__ */ t($, { children: [
        "Watch list (",
        n.watchlist.length,
        ")"
      ] }),
      /* @__PURE__ */ t("div", { style: { display: "flex", gap: 8 }, children: [
        /* @__PURE__ */ e("input", { style: j, placeholder: "https://… (http or https)", value: d, onChange: (a) => i(a.target.value), onKeyDown: (a) => a.key === "Enter" && m() }),
        /* @__PURE__ */ e(f, { onClick: m, disabled: !d.trim(), children: "Add URL" })
      ] }),
      n.watchlist.map((a) => /* @__PURE__ */ t("div", { style: C, children: [
        /* @__PURE__ */ e("a", { href: a.url, target: "_blank", rel: "noreferrer noopener", children: a.title || a.url }),
        /* @__PURE__ */ t("div", { style: o, children: [
          a.publisher ?? "",
          " ",
          a.source_type ? `· ${a.source_type}` : "",
          " · ",
          a.origin === "seed" ? "from evidence.yaml" : "added in the UI"
        ] }),
        /* @__PURE__ */ t("div", { style: o, children: [
          "last check: ",
          a.last_checked_at ?? "never",
          " · ",
          a.last_status ?? "-",
          a.last_error ? ` · ${a.last_error}` : ""
        ] }),
        /* @__PURE__ */ e(f, { onClick: async () => {
          await s("del", "/watchlist", { url: a.url }), l();
        }, children: "Remove" })
      ] }, a.url))
    ] }),
    /* @__PURE__ */ t(T, { children: [
      /* @__PURE__ */ e($, { children: "Runs" }),
      n.runs.length === 0 && /* @__PURE__ */ e("div", { style: o, children: "No runs yet." }),
      n.runs.map((a) => /* @__PURE__ */ t("div", { style: C, children: [
        /* @__PURE__ */ t("b", { children: [
          "#",
          a.id
        ] }),
        " ",
        a.trigger,
        " · ",
        a.status,
        " · ",
        a.started_at ?? a.requested_at,
        /* @__PURE__ */ t("div", { style: o, children: [
          "URLs checked ",
          a.urls_checked,
          " (failed ",
          a.urls_failed,
          ") · queued ",
          a.queued,
          " · rejected by guardrails ",
          a.rejected,
          " · skipped ",
          a.skipped
        ] }),
        a.summary && /* @__PURE__ */ e("div", { style: a.status === "abandoned" ? { color: "var(--danger, #f87171)", ...R, whiteSpace: "pre-wrap", wordBreak: "break-word" } : void 0, children: a.summary }),
        /* @__PURE__ */ e(f, { onClick: () => k(a.id), children: "Show log" }),
        g === a.id && p && /* @__PURE__ */ e("div", { style: { marginTop: 6 }, children: p.length === 0 ? /* @__PURE__ */ e("span", { style: o, children: "empty" }) : p.map((w) => /* @__PURE__ */ t("div", { style: R, children: [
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
      ] }, a.id))
    ] }),
    /* @__PURE__ */ t(T, { children: [
      /* @__PURE__ */ e($, { children: "Setting" }),
      /* @__PURE__ */ t("label", { children: [
        /* @__PURE__ */ e("span", { style: o, children: "EVENTWEFT repository path (evidence.yaml and its MCP server are found from here)" }),
        /* @__PURE__ */ e("input", { style: j, value: c, onChange: (a) => y(a.target.value) })
      ] }),
      /* @__PURE__ */ e("div", { style: { marginTop: 6 }, children: /* @__PURE__ */ e(f, { onClick: async () => {
        await s("put", "/settings", { eventweft_path: c }), r("Saved"), l();
      }, children: "Save path" }) })
    ] })
  ] });
}
function ae({ state: n, reload: l }) {
  var b;
  const { call: s, notify: r } = L(), [d, i] = v(null), p = ((b = n.counts) == null ? void 0 : b.approved) ?? 0, u = async () => {
    try {
      const c = await s("post", "/export", {});
      i(c), r("Export written"), l();
    } catch {
    }
  }, g = (c) => {
    var y, _, m, E;
    return /* @__PURE__ */ t("div", { style: C, children: [
      /* @__PURE__ */ e("div", { style: R, children: c.folder }),
      /* @__PURE__ */ t("div", { children: [
        "Claims: ",
        Object.entries(c.claims ?? c.claim_map ?? {}).map(([k, a]) => `${k} ← ${a.proposal_id}`).join(", ")
      ] }),
      /* @__PURE__ */ t("div", { children: [
        "Validation through EVENTWEFT's read_seed: ",
        ((y = c.validation) == null ? void 0 : y.ok) === !0 ? "passed" : ((_ = c.validation) == null ? void 0 : _.ok) === !1 ? "FAILED" : "not run",
        " ",
        /* @__PURE__ */ e("span", { style: o, children: (m = c.validation) == null ? void 0 : m.detail })
      ] }),
      ((E = c.files) == null ? void 0 : E.patch) && /* @__PURE__ */ t(A, { children: [
        /* @__PURE__ */ e("div", { style: o, children: "Apply it yourself, from your terminal (the Desk will not):" }),
        /* @__PURE__ */ e("pre", { style: { ...R, whiteSpace: "pre-wrap" }, children: `cd "${n.settings.eventweft_path}" && git apply --check "${c.files.patch}" && git apply "${c.files.patch}"` })
      ] })
    ] }, c.export_id ?? c.id);
  };
  return /* @__PURE__ */ t(A, { children: [
    /* @__PURE__ */ t(T, { children: [
      /* @__PURE__ */ e($, { children: "Export approved claims" }),
      /* @__PURE__ */ e("div", { style: o, children: "Writes a YAML block and a patch into the Desk's own storage. The Desk never writes to the EVENTWEFT repository: you apply the patch." }),
      /* @__PURE__ */ e("div", { style: { marginTop: 8 }, children: /* @__PURE__ */ t(f, { disabled: p === 0, onClick: u, children: [
        "Export ",
        p,
        " approved"
      ] }) }),
      d && g(d)
    ] }),
    /* @__PURE__ */ t(T, { children: [
      /* @__PURE__ */ e($, { children: "Previous exports" }),
      (n.exports ?? []).length === 0 ? /* @__PURE__ */ e("div", { style: o, children: "None yet." }) : n.exports.map((c) => g({ ...c, export_id: c.id }))
    ] })
  ] });
}
function oe() {
  var b, c;
  const { call: n } = L(), [l, s] = v("review"), [r, d] = v(null), [i, p] = v(null), u = N(async () => {
    try {
      d(await n("get", "/state")), p(null);
    } catch (y) {
      p(H(y));
    }
  }, [n]);
  W(() => {
    u();
    const y = setInterval(u, 15e3);
    return () => clearInterval(y);
  }, [u]);
  const g = ((b = r == null ? void 0 : r.counts) == null ? void 0 : b.pending) ?? 0;
  return /* @__PURE__ */ t(A, { children: [
    /* @__PURE__ */ e(Q, { title: "EVENTWEFT Evidence Desk", subtitle: "A scout drafts claims from watched sources. You approve every change." }),
    /* @__PURE__ */ t("div", { className: "px-6 pb-8 overflow-y-auto flex-1 min-h-0", style: { padding: "0 24px 32px", overflowY: "auto" }, children: [
      i && /* @__PURE__ */ t("div", { style: { ...C, borderColor: "#a33" }, children: [
        "Could not reach the Desk backend: ",
        i
      ] }),
      r ? /* @__PURE__ */ t(A, { children: [
        /* @__PURE__ */ e(
          J,
          {
            value: l,
            onChange: s,
            tabs: [["review", `Review queue (${g})`], ["watch", "Watch list and runs"], ["export", `Export (${((c = r.counts) == null ? void 0 : c.approved) ?? 0} approved)`]]
          }
        ),
        l === "review" && /* @__PURE__ */ e(ne, { onChanged: u }),
        l === "watch" && /* @__PURE__ */ e(ie, { state: r, reload: u }),
        l === "export" && /* @__PURE__ */ e(ae, { state: r, reload: u })
      ] }) : /* @__PURE__ */ e("div", { style: o, children: "Loading…" })
    ] })
  ] });
}
export {
  oe as default
};
