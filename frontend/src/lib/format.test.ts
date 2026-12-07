import { describe, expect, it } from 'vitest';
import {
  formatCompactCurrency,
  formatCurrency,
  formatDate,
  formatDecimal,
  formatInteger,
  formatPercent,
  formatSeconds,
  formatTimestamp,
} from './format';

describe('number formatting', () => {
  it('formats integers with thousands separators', () => {
    expect(formatInteger(4338)).toBe('4,338');
    expect(formatInteger(0)).toBe('0');
    expect(formatInteger(null)).toBe('—');
  });

  it('formats sterling without decimals by default', () => {
    expect(formatCurrency(8887208.89)).toBe('£8,887,209');
    expect(formatCurrency(39.5, true)).toBe('£39.50');
    expect(formatCurrency(undefined)).toBe('—');
  });

  it('formats compact currency for axes', () => {
    expect(formatCompactCurrency(8887208.89)).toBe('£8.89M');
    expect(formatCompactCurrency(7249492.37)).toBe('£7.25M');
    expect(formatCompactCurrency(520)).toBe('£520');
  });

  it('formats percentages that are already on a 0–100 scale', () => {
    expect(formatPercent(81.57)).toBe('81.6%');
    expect(formatPercent(0, 2)).toBe('0.00%');
  });

  it('formats decimals with the requested precision', () => {
    expect(formatDecimal(0.978678, 4)).toBe('0.9787');
    expect(formatDecimal(null)).toBe('—');
  });

  it('formats durations in milliseconds or seconds', () => {
    expect(formatSeconds(0.42)).toBe('420 ms');
    expect(formatSeconds(9.33)).toBe('9.33 s');
  });
});

describe('date formatting', () => {
  it('renders the reference date in UTC', () => {
    expect(formatDate('2011-12-10')).toBe('10 Dec 2011');
  });

  it('renders timestamps in UTC with an explicit label', () => {
    expect(formatTimestamp('2026-12-06T20:50:11.123456+00:00')).toBe('2026-12-06 20:50 UTC');
  });

  it('returns a dash for missing dates', () => {
    expect(formatDate(null)).toBe('—');
    expect(formatTimestamp(undefined)).toBe('—');
  });
});
