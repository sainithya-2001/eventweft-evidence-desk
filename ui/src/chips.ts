// The chips on proposal cards and run rows. Each chip sets its own text colour and background, never inheriting the Crew
// theme's text colour (that gave dark text on dark pills in the light theme). Because both colours are fixed, the
// contrast is the same in the light and dark themes; test/chips.test.ts checks every pair against WCAG AA (4.5:1).
//
// Plain TypeScript (no JSX) so `node --test` can run the test without a bundler.
import { createElement, type CSSProperties, type ReactElement } from 'react'

export interface ChipColours { bg: string; fg: string }

// One hue per kind. Within a kind, a different value may use a different tone (the verdict says agree/contradict).
export const CHIP_COLOURS = {
  classification: { bg: '#DBEAFE', fg: '#1E3A8A' }, // blue
  confidence: { bg: '#E0E7FF', fg: '#312E81' }, // indigo
  sourceType: { bg: '#CCFBF1', fg: '#134E4A' }, // teal
  source: { bg: '#F3E8FF', fg: '#581C87' }, // purple
  duplicate: { bg: '#FEF3C7', fg: '#78350F' }, // amber: flagged as a duplicate
  noDuplicate: { bg: '#F5F5F4', fg: '#292524' }, // stone: checked, nothing found
  rereadAll: { bg: '#FFEDD5', fg: '#7C2D12' }, // orange
  verdictAgree: { bg: '#DCFCE7', fg: '#14532D' }, // green
  verdictContradict: { bg: '#FEE2E2', fg: '#7F1D1D' }, // red
  verdictAdd: { bg: '#E0F2FE', fg: '#0C4A6E' }, // sky
  verdictNone: { bg: '#E2E8F0', fg: '#1E293B' }, // slate
} as const satisfies Record<string, ChipColours>

export type ChipKind = keyof typeof CHIP_COLOURS

// WCAG 2.x relative luminance and contrast ratio, for #RRGGBB colours.
export function luminance(hex: string): number {
  const m = /^#([0-9a-f]{6})$/i.exec(hex)
  if (!m) throw new Error(`not a #RRGGBB colour: ${hex}`)
  const [r, g, b] = [0, 2, 4].map(i => parseInt(m[1]!.slice(i, i + 2), 16) / 255).map(c =>
    c <= 0.03928 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4)
  return 0.2126 * r! + 0.7152 * g! + 0.0722 * b!
}

export function contrastRatio(a: string, b: string): number {
  const [hi, lo] = [luminance(a), luminance(b)].sort((x, y) => y - x)
  return (hi! + 0.05) / (lo! + 0.05)
}

export function chipStyle(kind: ChipKind): CSSProperties {
  const { bg, fg } = CHIP_COLOURS[kind]
  return {
    background: bg, color: fg, border: `1px solid ${fg}33`, // a faint edge so the pill shows on a white page too
    borderRadius: 999, padding: '2px 8px', fontSize: 12, fontWeight: 500, lineHeight: 1.5,
    marginRight: 6, display: 'inline-block',
  }
}

export function Chip({ kind, children, title }: { kind: ChipKind; children: string; title?: string }): ReactElement {
  return createElement('span', { 'data-chip': kind, style: chipStyle(kind), title }, children)
}

// ---- what each chip says -----------------------------------------------------------------------------------------

const VERDICT_KIND = { agree: 'verdictAgree', contradict: 'verdictContradict', add: 'verdictAdd', none: 'verdictNone' } as const
const VERDICT_TEXT = {
  agree: 'verdict: agrees with a reading',
  contradict: 'verdict: contradicts a reading',
  add: 'verdict: adds a reading',
  none: 'verdict: none (not about the ground stop)',
} as const

// The Scout's ground-stop verdict. Always a visible label: "none" is a real answer (14 of the first 22 proposals), and a
// missing or unknown value says so rather than showing an empty pill.
export function verdictChip(assessment: unknown): { kind: ChipKind; text: string } {
  if (typeof assessment === 'string' && assessment in VERDICT_KIND) {
    const a = assessment as keyof typeof VERDICT_KIND
    return { kind: VERDICT_KIND[a], text: VERDICT_TEXT[a] }
  }
  return { kind: 'verdictNone', text: 'verdict: not recorded' }
}

export const orMissing = (value: unknown, missing: string): string =>
  typeof value === 'string' && value.trim() ? value : missing

// ---- the chip rows, as the page renders them ---------------------------------------------------------------------

interface ProposalLike {
  classification?: unknown
  confidence?: unknown
  source?: { source_type?: unknown; existing_source_id?: unknown } | null
  duplicate_flags?: { claim_id?: unknown; rule?: unknown }[] | null
}

// The row at the top of a proposal card: classification, confidence, source type, duplicate flags, source.
export function ProposalChips({ p }: { p: ProposalLike }): ReactElement {
  const dups = p.duplicate_flags ?? []
  const existing = orMissing(p.source?.existing_source_id, '')
  return createElement('div', { 'data-chips': 'proposal' },
    createElement(Chip, { key: 'cls', kind: 'classification', children: `classification: ${orMissing(p.classification, 'not given')}` }),
    createElement(Chip, { key: 'conf', kind: 'confidence', children: `confidence: ${orMissing(p.confidence, 'not given')}` }),
    createElement(Chip, { key: 'type', kind: 'sourceType', children: orMissing(p.source?.source_type, 'source type not given') }),
    ...(dups.length > 0
      ? dups.map((d, i) => createElement(Chip, {
          key: `dup-${i}`, kind: 'duplicate', title: orMissing(d.rule, ''),
          children: `duplicate of ${orMissing(d.claim_id, '?')} (${orMissing(d.rule, 'rule not given')})`,
        }))
      : [createElement(Chip, { key: 'nodup', kind: 'noDuplicate', children: 'no duplicate found' })]),
    createElement(Chip, { key: 'src', kind: 'source', children: existing ? `source ${existing}` : 'new source' }),
  )
}

export function VerdictChip({ assessment }: { assessment: unknown }): ReactElement {
  const v = verdictChip(assessment)
  return createElement(Chip, { kind: v.kind, children: v.text })
}
