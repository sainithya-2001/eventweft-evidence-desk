// Run with `npm test` (node --test; Node strips the TypeScript types itself, so no bundler or extra dependency).
import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'

import { CHIP_COLOURS, Chip, ProposalChips, VerdictChip, contrastRatio, type ChipKind } from '../src/chips.ts'

const AA = 4.5

interface Rendered { kind: string; style: string; text: string }

function chipsIn(html: string): Rendered[] {
  const out: Rendered[] = []
  for (const m of html.matchAll(/<span data-chip="([^"]+)" style="([^"]*)"[^>]*>([^<]*)<\/span>/g)) {
    out.push({ kind: m[1]!, style: m[2]!, text: m[3]!.replace(/&quot;/g, '"').replace(/&#x27;/g, "'").replace(/&amp;/g, '&') })
  }
  return out
}

const render = (el: Parameters<typeof renderToStaticMarkup>[0]) => chipsIn(renderToStaticMarkup(el))

// P-0019 as stored: the card that showed an empty verdict pill.
const P0019 = {
  classification: 'reported', confidence: 'medium', duplicate_flags: [],
  source: { source_type: 'primary', existing_source_id: 'faa-nolen-testimony-2023-02-15' },
}

test('every chip colour pair passes WCAG AA (4.5:1)', () => {
  for (const [kind, { fg, bg }] of Object.entries(CHIP_COLOURS)) {
    const ratio = contrastRatio(fg, bg)
    assert.ok(ratio >= AA, `${kind}: ${fg} on ${bg} is ${ratio.toFixed(2)}:1`)
  }
})

test('the contrast formula matches WCAG reference values', () => {
  assert.equal(contrastRatio('#000000', '#FFFFFF').toFixed(2), '21.00')
  assert.equal(contrastRatio('#777777', '#FFFFFF').toFixed(2), '4.48') // the usual "just fails AA" grey
})

// Crew's theme text colours (--text in its stylesheet). The old chips set only a background and inherited these.
const CREW_TEXT = { light: '#3f3f46', dark: '#e4e4e7' }
const OLD_PILLS = ['#3a3f4b', '#444444', '#7a2e2e', '#2e5a3a', '#2e4a7a', '#8a6d1f', '#5a4a2e']

test('the old pills failed AA in the light theme (and the duplicate pill in the dark theme too)', () => {
  for (const bg of OLD_PILLS) assert.ok(contrastRatio(CREW_TEXT.light, bg) < AA, `light text on ${bg}`)
  assert.ok(contrastRatio(CREW_TEXT.dark, '#8a6d1f') < AA, 'dark-theme text on the old duplicate pill')
})

test('every chip sets its own text colour and background, so the Crew theme cannot change its contrast', () => {
  for (const kind of Object.keys(CHIP_COLOURS) as ChipKind[]) {
    const [chip] = render(createElement(Chip, { kind, children: 'x' }))
    const { fg, bg } = CHIP_COLOURS[kind]
    assert.ok(chip, kind)
    assert.match(chip.style, new RegExp(`background:${bg}`, 'i'), `${kind} background`)
    assert.match(chip.style, new RegExp(`(^|;)color:${fg}`, 'i'), `${kind} text colour`)
  }
})

test("P-0019's card chips each render their text", () => {
  const chips = render(createElement(ProposalChips, { p: P0019 }))
  assert.deepEqual(chips.map(c => [c.kind, c.text]), [
    ['classification', 'classification: reported'],
    ['confidence', 'confidence: medium'],
    ['sourceType', 'primary'],
    ['noDuplicate', 'no duplicate found'],
    ['source', 'source faa-nolen-testimony-2023-02-15'],
  ])
})

test('duplicate flags and a new source render their text', () => {
  const chips = render(createElement(ProposalChips, { p: {
    ...P0019, source: { source_type: 'secondary', existing_source_id: null },
    duplicate_flags: [{ claim_id: 'C01', rule: 'excerpt_overlap' }, { claim_id: 'C01', rule: 'source_locator_equal' }],
  } }))
  assert.deepEqual(chips.map(c => [c.kind, c.text]), [
    ['classification', 'classification: reported'],
    ['confidence', 'confidence: medium'],
    ['sourceType', 'secondary'],
    ['duplicate', 'duplicate of C01 (excerpt_overlap)'],
    ['duplicate', 'duplicate of C01 (source_locator_equal)'],
    ['source', 'new source'],
  ])
})

test('the verdict chip has a visible label for every value, "none" and a missing value included', () => {
  const verdict = (a: unknown) => render(createElement(VerdictChip, { assessment: a }))[0]!
  assert.deepEqual(verdict('agree'), { ...verdict('agree'), kind: 'verdictAgree', text: 'verdict: agrees with a reading' })
  assert.deepEqual([verdict('contradict').kind, verdict('contradict').text], ['verdictContradict', 'verdict: contradicts a reading'])
  assert.deepEqual([verdict('add').kind, verdict('add').text], ['verdictAdd', 'verdict: adds a reading'])
  assert.deepEqual([verdict('none').kind, verdict('none').text], ['verdictNone', 'verdict: none (not about the ground stop)']) // P-0019
  for (const missing of [undefined, null, '', 'maybe']) {
    assert.equal(verdict(missing).text, 'verdict: not recorded', String(missing))
  }
})

test('no chip is ever empty, even when every field is missing', () => {
  const chips = [...render(createElement(ProposalChips, { p: {} })), ...render(createElement(VerdictChip, { assessment: undefined }))]
  assert.ok(chips.length >= 6)
  for (const c of chips) assert.ok(c.text.trim().length > 0, `${c.kind} is empty`)
})
