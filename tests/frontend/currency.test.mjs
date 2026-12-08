// Currency formatting checks for client/src/utils/currency.js.
// Run with: node --test tests/frontend/
import { test } from 'node:test'
import assert from 'node:assert/strict'

import { formatCurrency, formatCurrencyWithDecimals, convertAmount } from '../../client/src/utils/currency.js'

test('USD rounds to whole dollars by default', () => {
  assert.equal(formatCurrency(1234.4, 'USD'), '$1,234')
  assert.equal(formatCurrency(1234.6, 'USD'), '$1,235')
})

test('USD with decimals rounds instead of cutting off', () => {
  // The old Reports formatter cut this to .92
  assert.equal(formatCurrencyWithDecimals(2668438.9299999997, 'USD', 2), '$2,668,438.93')
  assert.equal(formatCurrencyWithDecimals(5, 'USD', 2), '$5.00')
})

test('USD is the default currency', () => {
  assert.equal(formatCurrency(10), '$10')
})

test('JPY converts at 150 and rounds to whole yen', () => {
  assert.equal(formatCurrency(8653365, 'JPY'), '¥1,298,004,750')
  // Yen have no decimals, even when decimals are asked for
  assert.equal(formatCurrencyWithDecimals(1.234, 'JPY', 2), '¥185')
})

test('convertAmount passes USD through and converts JPY', () => {
  assert.equal(convertAmount(19.99, 'USD'), 19.99)
  assert.equal(convertAmount(10.5, 'JPY'), 1575)
  assert.equal(convertAmount(1.234, 'JPY'), 185)
})
