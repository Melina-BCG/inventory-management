// Translation checks: English and Japanese stay in sync, and every key the UI asks for exists.
// Run with: node --test tests/frontend/
import { test } from 'node:test'
import assert from 'node:assert/strict'
import { readFileSync, readdirSync } from 'node:fs'
import { fileURLToPath } from 'node:url'
import { dirname, join } from 'node:path'

import en from '../../client/src/locales/en.js'
import ja from '../../client/src/locales/ja.js'

const SRC = join(dirname(fileURLToPath(import.meta.url)), '../../client/src')

// Flattens { a: { b: 'x' } } into ['a.b']
const keysOf = (obj, prefix = '') =>
  Object.entries(obj).flatMap(([k, v]) =>
    v && typeof v === 'object' ? keysOf(v, `${prefix}${k}.`) : [`${prefix}${k}`])

const get = (obj, key) => key.split('.').reduce((node, k) => node?.[k], obj)
const placeholders = (s) => (String(s).match(/\{\w+\}/g) || []).sort()

// Intentional differences between the two files:
// - `...One` keys are English singular forms ("1 item"). Japanese has no singular, and t() falls back
//   to the plural key when a `...One` key is missing, so ja.js doesn't need them.
const englishOnly = (key) => key.endsWith('One')
// - productNames / customerNames translate data values. English shows the raw names, so only ja.js has them.
const japaneseOnly = (key) => key.startsWith('productNames.') || key.startsWith('customerNames.')

const enKeys = keysOf(en)
const jaKeys = keysOf(ja)

test('every English key has a Japanese translation', () => {
  const ja = new Set(jaKeys)
  assert.deepEqual(enKeys.filter((k) => !englishOnly(k) && !ja.has(k)), [])
})

test('Japanese has no keys missing from English', () => {
  const en = new Set(enKeys)
  assert.deepEqual(jaKeys.filter((k) => !japaneseOnly(k) && !en.has(k)), [])
})

test('placeholders match between languages', () => {
  const mismatched = enKeys.filter((k) => {
    const translated = get(ja, k)
    return translated !== undefined && placeholders(get(en, k)).join() !== placeholders(translated).join()
  })
  assert.deepEqual(mismatched, [])
})

test('no translation is empty', () => {
  const empty = [
    ...enKeys.filter((k) => String(get(en, k)).trim() === '').map((k) => `en: ${k}`),
    ...jaKeys.filter((k) => String(get(ja, k)).trim() === '').map((k) => `ja: ${k}`)
  ]
  assert.deepEqual(empty, [])
})

test('every fixed key used in the UI exists in both languages', () => {
  const files = [
    'App.vue',
    ...readdirSync(join(SRC, 'views')).filter((f) => f.endsWith('.vue')).map((f) => `views/${f}`),
    ...readdirSync(join(SRC, 'components')).filter((f) => f.endsWith('.vue')).map((f) => `components/${f}`)
  ]

  const used = new Set()
  for (const file of files) {
    const source = readFileSync(join(SRC, file), 'utf8')
    // Matches t('a.b') and t("a.b"); keys built at runtime (template literals) are covered by the next test
    for (const match of source.matchAll(/\bt\(\s*['"]([\w.]+)['"]/g)) used.add(match[1])
  }

  assert.ok(used.size > 100, `expected to find the UI's translation keys, found ${used.size}`)
  const missing = [...used].flatMap((k) => [
    ...(typeof get(en, k) === 'string' ? [] : [`en: ${k}`]),
    ...(typeof get(ja, k) === 'string' ? [] : [`ja: ${k}`])
  ])
  assert.deepEqual(missing, [])
})

test('keys built from data values exist in both languages', () => {
  // Views build these keys at runtime, e.g. t(`status.${order.status.toLowerCase()}`),
  // so the scan above can't see them. List the values the data can take instead.
  const dynamic = [
    ...['delivered', 'shipped', 'processing', 'backordered'].map((s) => `status.${s}`),
    ...['increasing', 'stable', 'decreasing'].map((s) => `trends.${s}`),
    ...['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'].map((m) => `months.${m}`)
  ]
  const missing = dynamic.flatMap((k) => [
    ...(typeof get(en, k) === 'string' ? [] : [`en: ${k}`]),
    ...(typeof get(ja, k) === 'string' ? [] : [`ja: ${k}`])
  ])
  assert.deepEqual(missing, [])
})
