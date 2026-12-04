import { useCallback, useEffect, useState } from 'react'
import { useAppApi, useNotify } from '@kirocrew/app-sdk'
import { Btn, Card, CardTitle, EmptyState, PageHeader } from '@kirocrew/app-sdk/ui'

const BASE = '/apps/evidence-desk/api'

type Json = any

const box: React.CSSProperties = { border: '1px solid var(--border, #3a3f4b)', borderRadius: 8, padding: 10, marginTop: 8 }
const mono: React.CSSProperties = { fontFamily: 'ui-monospace, Menlo, Consolas, monospace', fontSize: 12 }
const muted: React.CSSProperties = { opacity: 0.7, fontSize: 12 }
const chip = (bg: string): React.CSSProperties => ({ background: bg, borderRadius: 999, padding: '2px 8px', fontSize: 12, marginRight: 6, display: 'inline-block' })
const field: React.CSSProperties = { width: '100%', boxSizing: 'border-box', padding: 6, borderRadius: 6, border: '1px solid var(--border, #3a3f4b)', background: 'transparent', color: 'inherit', font: 'inherit' }

function errText(e: any): string {
  const body = e?.body ?? e?.response ?? e
  const msg = body?.message ?? e?.message ?? String(e)
  const v = (body?.violations ?? []).map((x: Json) => `${x.code}: ${x.message}`).join('; ')
  return v ? `${msg} (${v})` : msg
}

function useDesk() {
  const api = useAppApi()
  const notify = useNotify()
  const call = useCallback(async (method: 'get' | 'post' | 'put' | 'del', path: string, body?: unknown) => {
    try {
      const fn: any = (api as any)[method]
      return await (body === undefined ? fn.call(api, BASE + path) : fn.call(api, BASE + path, body))
    } catch (e) {
      notify(errText(e))
      throw e
    }
  }, [api, notify])
  return { call, notify }
}

// The Desk's own counts for a run (computed by finish_run, never by the agent). Runs from before the Desk kept
// them have NULL counters and show the older, coarser line.
function RunCounters({ r }: { r: Json }) {
  if (r.pages_read == null) {
    if (r.status !== 'finished') return null
    return <div style={muted}>URLs checked {r.urls_checked} (failed {r.urls_failed}) · queued {r.queued} · rejected by guardrails {r.rejected} · skipped {r.skipped} <i>(older run: no per-run counters)</i></div>
  }
  const failed: Json[] = r.pages_failed_detail ?? []
  return (
    <div style={muted}>
      {/* runs 6 to 8 predate the unchanged check: their unchanged counts are NULL, shown as "–" */}
      pages read {r.pages_read} · unchanged {r.pages_unchanged ?? '–'} · failed {r.pages_failed}
      {failed.length > 0 && ` (${failed.map(f => `${f.http_status ? `HTTP ${f.http_status}` : f.code}: ${hostOf(f.url)}`).join(', ')})`}
      {' · '}queued {r.queued} · refused as already proposed {r.refused_already_proposed} · refused as already in evidence {r.refused_already_in_evidence}
      {' · '}refused as page unchanged {r.refused_page_unchanged ?? '–'} · rejected by guardrails {r.rejected}
      {!!r.reread_all && <span style={{ ...chip('#5a4a2e'), marginLeft: 6 }}>re-read all pages</span>}
    </div>
  )
}

function hostOf(url: string): string {
  try { return new URL(url).host } catch { return url }
}

function Tabs({ tabs, value, onChange }: { tabs: [string, string][]; value: string; onChange: (v: string) => void }) {
  return (
    <div style={{ display: 'flex', gap: 6, margin: '0 0 12px' }}>
      {tabs.map(([k, label]) => (
        <button key={k} onClick={() => onChange(k)}
          style={{ padding: '6px 12px', borderRadius: 6, border: '1px solid var(--border, #3a3f4b)', cursor: 'pointer', color: 'inherit',
                   background: value === k ? 'var(--accent, #6d5efc)' : 'transparent', fontWeight: value === k ? 600 : 400 }}>
          {label}
        </button>
      ))}
    </div>
  )
}

function JsonView({ value }: { value: Json }) {
  return <pre style={{ ...mono, maxHeight: 280, overflow: 'auto', whiteSpace: 'pre-wrap', margin: 0 }}>{JSON.stringify(value, null, 2)}</pre>
}

// Collapsed by default (the output is several KB). The label says it was saved and how big it is, so a closed
// section does not read as empty.
function RawSection({ name, value }: { name: string; value: Json }) {
  const size = JSON.stringify(value).length
  return (
    <details style={{ marginTop: 6 }}>
      <summary style={{ cursor: 'pointer' }}>{name} <span style={muted}>saved, {size.toLocaleString()} characters · click to show</span></summary>
      <JsonView value={value} />
    </details>
  )
}

function GroundStopPanel({ checks }: { checks: Json }) {
  const scout = checks?.scout ?? {}
  const gs = scout.ground_stop ?? {}
  const raw = checks?.desk?.raw ?? {}
  const assessment: string = gs.assessment ?? 'none'
  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(280px, 1fr))', gap: 10, marginTop: 8 }}>
      <div style={box}>
        <b>Scout's assessment (agent judgment)</b>
        <div style={{ marginTop: 6 }}>
          <span style={chip(assessment === 'contradict' ? '#7a2e2e' : assessment === 'agree' ? '#2e5a3a' : assessment === 'add' ? '#2e4a7a' : '#444')}>{assessment}</span>
          {gs.boundary && <span style={muted}>boundary: {gs.boundary}</span>}
        </div>
        {gs.candidate && <div style={muted}>compared with: {gs.candidate}</div>}
        {gs.reason && <div style={{ marginTop: 4 }}>{gs.reason}</div>}
        <div style={{ ...muted, marginTop: 6 }}>
          Not a fact. EVENTWEFT checked by the scout: {scout.eventweft_status ?? 'unknown'}; tools: {(scout.tools_called ?? []).join(', ') || 'none recorded'}.
          You decide.
        </div>
        {(scout.duplicate_candidates ?? []).length > 0 && <div style={{ ...muted, marginTop: 4 }}>Scout thinks it matches: {scout.duplicate_candidates.join(', ')}</div>}
      </div>
      <div style={box}>
        <b>Raw EVENTWEFT output (fetched by the Desk, not the agent)</b>
        {raw.unavailable && <div style={muted}>Unavailable: {raw.unavailable}</div>}
        {raw.skipped && <div style={muted}>Not fetched: {raw.skipped}</div>}
        {raw.get_ground_stop_candidates && <RawSection name="get_ground_stop_candidates" value={raw.get_ground_stop_candidates} />}
        {raw.find_conflicts && <RawSection name="find_conflicts" value={raw.find_conflicts} />}
        {checks?.desk?.raw_fetched_at && <div style={{ ...muted, marginTop: 4 }}>fetched {checks.desk.raw_fetched_at}</div>}
      </div>
    </div>
  )
}

function Audit({ p }: { p: Json }) {
  const snap = p.checks?.snapshot ?? {}
  return (
    <details style={{ marginTop: 8 }}>
      <summary>Audit trail</summary>
      <div style={{ ...muted, margin: '6px 0' }}>
        Page fetched {snap.fetched_at ?? p.snapshot?.fetched_at}; SHA-256 <span style={mono}>{snap.content_hash ?? p.snapshot?.content_hash}</span>; run {p.run_id ?? '-'}; created {p.created_at}
      </div>
      {(p.events ?? []).map((e: Json) => (
        <div key={e.id} style={{ ...mono, padding: '2px 0' }}>{e.at} {e.kind} {e.kind !== 'created' ? JSON.stringify(e.detail) : ''}</div>
      ))}
      {p.decision_reason && <div style={{ marginTop: 4 }}>Reviewer reason: {p.decision_reason}</div>}
    </details>
  )
}

function ProposalCard({ id, status, onChanged }: { id: string; status: string; onChanged: () => void }) {
  const { call, notify } = useDesk()
  const [p, setP] = useState<Json>(null)
  const [mode, setMode] = useState<'view' | 'reject' | 'edit'>('view')
  const [reason, setReason] = useState('')
  const [draft, setDraft] = useState<Json>({})
  const [busy, setBusy] = useState(false)

  const load = useCallback(async () => { setP(await call('get', `/proposals/${id}`)) }, [call, id])
  useEffect(() => { load().catch(() => {}) }, [load])
  if (!p) return <Card><div style={muted}>Loading {id}…</div></Card>

  const act = async (fn: () => Promise<unknown>, ok: string) => {
    setBusy(true)
    try { await fn(); notify(ok); setMode('view'); await load(); onChanged() } catch { /* shown by call() */ } finally { setBusy(false) }
  }
  const startEdit = () => {
    setDraft({ text: p.text, excerpt: p.excerpt, locator: p.locator, valid_time: p.valid_time ?? '', uncertainty_note: p.uncertainty_note ?? '', confidence: p.confidence })
    setMode('edit')
  }
  const save = () => call('post', `/proposals/${id}/edit`, { ...draft, valid_time: draft.valid_time || null, uncertainty_note: draft.uncertainty_note || null })
  const pending = p.status === 'pending'
  const dups: Json[] = p.duplicate_flags ?? []

  return (
    <Card>
      <CardTitle>{p.id} <span style={{ ...muted, marginLeft: 8 }}>{p.status}{p.exported_claim_id ? ` as ${p.exported_claim_id}` : ''}</span></CardTitle>
      <div>
        <span style={chip('#3a3f4b')}>classification: {p.classification}</span>
        <span style={chip('#3a3f4b')}>confidence: {p.confidence}</span>
        <span style={chip('#3a3f4b')}>{p.source?.source_type}</span>
        {dups.length > 0
          ? dups.map((d, i) => <span key={i} style={chip('#8a6d1f')} title={d.rule}>duplicate of {d.claim_id} ({d.rule})</span>)
          : <span style={chip('#2e5a3a')}>no duplicate found</span>}
        {p.source?.existing_source_id ? <span style={chip('#3a3f4b')}>source {p.source.existing_source_id}</span> : <span style={chip('#2e4a7a')}>new source</span>}
      </div>

      <blockquote style={{ margin: '10px 0', paddingLeft: 12, borderLeft: '3px solid var(--accent, #6d5efc)' }}>
        “{p.excerpt}”
      </blockquote>
      <div>
        <a href={p.source?.url} target="_blank" rel="noreferrer noopener">{p.source?.title || p.source?.url}</a>
        <span style={muted}> · {p.source?.publisher}{p.source?.published_on ? ` · ${p.source.published_on}` : ''}</span>
      </div>
      <div style={{ marginTop: 4 }}><b>Locator:</b> {p.locator}</div>
      <div style={{ marginTop: 4 }}><b>Statement:</b> {p.text}</div>
      <div style={{ marginTop: 4 }}><b>Valid time:</b> {p.valid_time ?? <span style={muted}>none stated</span>}
        {p.uncertainty_note && <span style={muted}> · {p.uncertainty_note}</span>}</div>

      <GroundStopPanel checks={p.checks} />
      <Audit p={p} />

      {mode === 'edit' && (
        <div style={box}>
          {(['text', 'excerpt', 'locator', 'valid_time', 'uncertainty_note'] as const).map(k => (
            <label key={k} style={{ display: 'block', marginBottom: 6 }}>
              <span style={muted}>{k}{k === 'excerpt' ? ' (must stay verbatim in the page, max 300)' : ''}</span>
              {k === 'text' || k === 'excerpt' || k === 'uncertainty_note'
                ? <textarea rows={2} style={field} value={draft[k] ?? ''} onChange={e => setDraft({ ...draft, [k]: e.target.value })} />
                : <input style={field} value={draft[k] ?? ''} onChange={e => setDraft({ ...draft, [k]: e.target.value })} />}
            </label>
          ))}
          <label><span style={muted}>confidence </span>
            <select value={draft.confidence} onChange={e => setDraft({ ...draft, confidence: e.target.value })} style={field}>
              {['high', 'medium', 'low'].map(c => <option key={c}>{c}</option>)}
            </select>
          </label>
          <div style={{ marginTop: 8, display: 'flex', gap: 8 }}>
            <Btn disabled={busy} onClick={() => act(save, 'Edit saved')}>Save edit</Btn>
            <Btn disabled={busy} onClick={() => act(async () => { await save(); await call('post', `/proposals/${id}/approve`, {}) }, 'Saved and approved')}>Save and approve</Btn>
            <Btn disabled={busy} onClick={() => setMode('view')}>Cancel</Btn>
          </div>
        </div>
      )}

      {mode === 'reject' && (
        <div style={box}>
          <label><span style={muted}>Reason (required)</span>
            <textarea rows={2} style={field} value={reason} onChange={e => setReason(e.target.value)} placeholder="Why is this being rejected?" />
          </label>
          <div style={{ marginTop: 8, display: 'flex', gap: 8 }}>
            <Btn disabled={busy || !reason.trim()} onClick={() => act(() => call('post', `/proposals/${id}/reject`, { reason }), 'Rejected')}>Confirm reject</Btn>
            <Btn disabled={busy} onClick={() => setMode('view')}>Cancel</Btn>
          </div>
        </div>
      )}

      {pending && mode === 'view' && (
        <div style={{ marginTop: 10, display: 'flex', gap: 8 }}>
          <Btn disabled={busy} onClick={() => act(() => call('post', `/proposals/${id}/approve`, {}), 'Approved')}>Approve</Btn>
          <Btn disabled={busy} onClick={() => { setReason(''); setMode('reject') }}>Reject…</Btn>
          <Btn disabled={busy} onClick={startEdit}>Edit</Btn>
        </div>
      )}
    </Card>
  )
}

function Review({ onChanged }: { onChanged: () => void }) {
  const { call } = useDesk()
  const [status, setStatus] = useState('pending')
  const [ids, setIds] = useState<string[] | null>(null)
  const refresh = useCallback(async () => {
    const r = await call('get', `/proposals?status=${status}`)
    setIds(r.proposals.map((p: Json) => p.id))
  }, [call, status])
  useEffect(() => { refresh().catch(() => {}) }, [refresh])
  return (
    <>
      <Tabs tabs={[['pending', 'Pending'], ['approved', 'Approved'], ['rejected', 'Rejected'], ['exported', 'Exported']]} value={status} onChange={setStatus} />
      {ids === null ? <div style={muted}>Loading…</div>
        : ids.length === 0 ? <EmptyState title={`No ${status} proposals`} description="Run the scout, or check the Watch list tab." />
        : ids.map(id => <ProposalCard key={`${status}-${id}`} id={id} status={status} onChanged={() => { refresh().catch(() => {}); onChanged() }} />)}
    </>
  )
}

function Watch({ state, reload }: { state: Json; reload: () => void }) {
  const { call, notify } = useDesk()
  const [url, setUrl] = useState('')
  const [log, setLog] = useState<Json[] | null>(null)
  const [logRun, setLogRun] = useState<number | null>(null)
  const [path, setPath] = useState<string>(state.settings.eventweft_path)
  const active = state.run_active
  const add = async () => { try { await call('post', '/watchlist', { url }); setUrl(''); reload() } catch { /* shown */ } }
  // Off by default, and reset after each request: it applies to one run only.
  const [rereadAll, setRereadAll] = useState(false)
  const run = async () => {
    try {
      await call('post', '/run', { reread_all: rereadAll })
      notify(rereadAll ? 'Scout run requested (re-reading all pages)' : 'Scout run requested')
      setRereadAll(false)
    } catch { /* message shown by call() */ }
    reload()
  }
  const openLog = async (id: number) => { setLogRun(id); setLog((await call('get', `/runs/${id}/log`)).log) }
  return (
    <>
      <Card>
        <CardTitle>Scout</CardTitle>
        <div style={{ display: 'flex', gap: 10, alignItems: 'center' }}>
          <Btn disabled={!!active} onClick={run}>{active ? 'Run in progress…' : 'Run scout now'}</Btn>
          <label style={{ display: 'inline-flex', alignItems: 'center', gap: 4 }} title="Normally a page with the same SHA-256 as the last finished run is skipped. Tick to read every page in full for this one run.">
            <input type="checkbox" checked={rereadAll} disabled={!!active} onChange={e => setRereadAll(e.target.checked)} />
            Re-read all pages
          </label>
          <span style={muted}>Also runs daily at 06:00 local time. Unchanged pages are skipped unless you tick Re-read.</span>
        </div>
      </Card>
      <Card>
        <CardTitle>Watch list ({state.watchlist.length})</CardTitle>
        <div style={{ display: 'flex', gap: 8 }}>
          <input style={field} placeholder="https://… (http or https)" value={url} onChange={e => setUrl(e.target.value)} onKeyDown={e => e.key === 'Enter' && add()} />
          <Btn onClick={add} disabled={!url.trim()}>Add URL</Btn>
        </div>
        {state.watchlist.map((w: Json) => (
          <div key={w.url} style={box}>
            <a href={w.url} target="_blank" rel="noreferrer noopener">{w.title || w.url}</a>
            <div style={muted}>{w.publisher ?? ''} {w.source_type ? `· ${w.source_type}` : ''} · {w.origin === 'seed' ? 'from evidence.yaml' : 'added in the UI'}</div>
            <div style={muted}>last check: {w.last_checked_at ?? 'never'} · {w.last_status ?? '-'}{w.last_error ? ` · ${w.last_error}` : ''}</div>
            <Btn onClick={async () => { await call('del', '/watchlist', { url: w.url }); reload() }}>Remove</Btn>
          </div>
        ))}
      </Card>
      <Card>
        <CardTitle>Runs</CardTitle>
        {state.runs.length === 0 && <div style={muted}>No runs yet.</div>}
        {state.runs.map((r: Json) => (
          <div key={r.id} style={box}>
            <b>#{r.id}</b> {r.trigger} · {r.status} · {r.started_at ?? r.requested_at}
            <RunCounters r={r} />
            {r.summary && <div style={r.status === 'abandoned' ? { color: 'var(--danger, #f87171)', ...mono, whiteSpace: 'pre-wrap', wordBreak: 'break-word' } : undefined}>{r.summary}</div>}
            <Btn onClick={() => openLog(r.id)}>Show log</Btn>
            {logRun === r.id && log && <div style={{ marginTop: 6 }}>{log.length === 0 ? <span style={muted}>empty</span> : log.map(l => <div key={l.id} style={mono}>{l.at} {l.event} {l.code ?? ''} {l.url ?? ''} {l.detail ?? ''}</div>)}</div>}
          </div>
        ))}
      </Card>
      <Card>
        <CardTitle>Setting</CardTitle>
        <label><span style={muted}>EVENTWEFT repository path (evidence.yaml and its MCP server are found from here)</span>
          <input style={field} value={path} onChange={e => setPath(e.target.value)} />
        </label>
        <div style={{ marginTop: 6 }}><Btn onClick={async () => { await call('put', '/settings', { eventweft_path: path }); notify('Saved'); reload() }}>Save path</Btn></div>
      </Card>
    </>
  )
}

function ExportTab({ state, reload }: { state: Json; reload: () => void }) {
  const { call, notify } = useDesk()
  const [last, setLast] = useState<Json>(null)
  const n = state.counts?.approved ?? 0
  const doExport = async () => { try { const r = await call('post', '/export', {}); setLast(r); notify('Export written'); reload() } catch { /* shown */ } }
  const show = (ex: Json): React.ReactNode => (
    <div style={box} key={ex.export_id ?? ex.id}>
      <div style={mono}>{ex.folder}</div>
      <div>Claims: {Object.entries(ex.claims ?? ex.claim_map ?? {}).map(([c, v]: [string, Json]) => `${c} ← ${v.proposal_id}`).join(', ')}</div>
      <div>Validation through EVENTWEFT's read_seed: {ex.validation?.ok === true ? 'passed' : ex.validation?.ok === false ? 'FAILED' : 'not run'} <span style={muted}>{ex.validation?.detail}</span></div>
      {ex.files?.patch && <><div style={muted}>Apply it yourself, from your terminal (the Desk will not):</div><pre style={{ ...mono, whiteSpace: 'pre-wrap' }}>{`cd "${state.settings.eventweft_path}" && git apply --check "${ex.files.patch}" && git apply "${ex.files.patch}"`}</pre></>}
    </div>
  )
  return (
    <>
      <Card>
        <CardTitle>Export approved claims</CardTitle>
        <div style={muted}>Writes a YAML block and a patch into the Desk's own storage. The Desk never writes to the EVENTWEFT repository: you apply the patch.</div>
        <div style={{ marginTop: 8 }}><Btn disabled={n === 0} onClick={doExport}>Export {n} approved</Btn></div>
        {last && show(last)}
      </Card>
      <Card>
        <CardTitle>Previous exports</CardTitle>
        {(state.exports ?? []).length === 0 ? <div style={muted}>None yet.</div> : state.exports.map((e: Json) => show({ ...e, export_id: e.id }))}
      </Card>
    </>
  )
}

export default function EvidenceDesk() {
  const { call } = useDesk()
  const [tab, setTab] = useState('review')
  const [state, setState] = useState<Json>(null)
  const [err, setErr] = useState<string | null>(null)
  const reload = useCallback(async () => {
    try { setState(await call('get', '/state')); setErr(null) } catch (e) { setErr(errText(e)) }
  }, [call])
  useEffect(() => { reload(); const t = setInterval(reload, 15000); return () => clearInterval(t) }, [reload])
  const pending = state?.counts?.pending ?? 0
  return (
    <>
      <PageHeader title="EVENTWEFT Evidence Desk" subtitle="A scout drafts claims from watched sources. You approve every change." />
      <div className="px-6 pb-8 overflow-y-auto flex-1 min-h-0" style={{ padding: '0 24px 32px', overflowY: 'auto' }}>
        {err && <div style={{ ...box, borderColor: '#a33' }}>Could not reach the Desk backend: {err}</div>}
        {!state ? <div style={muted}>Loading…</div> : (
          <>
            <Tabs value={tab} onChange={setTab}
              tabs={[['review', `Review queue (${pending})`], ['watch', 'Watch list and runs'], ['export', `Export (${state.counts?.approved ?? 0} approved)`]]} />
            {tab === 'review' && <Review onChanged={reload} />}
            {tab === 'watch' && <Watch state={state} reload={reload} />}
            {tab === 'export' && <ExportTab state={state} reload={reload} />}
          </>
        )}
      </div>
    </>
  )
}
