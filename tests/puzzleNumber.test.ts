import { afterEach, describe, expect, it } from 'vitest';
import { puzzleNumberFor } from '../src/game/puzzleNumber';

const originalTz = process.env.TZ;
afterEach(() => {
  process.env.TZ = originalTz;
});

describe('puzzleNumberFor', () => {
  it('is 1 on launch day, 10 December 2026', () => {
    expect(puzzleNumberFor(new Date(2026, 11, 10, 12, 0))).toBe(1);
  });

  it('changes exactly at local midnight', () => {
    expect(puzzleNumberFor(new Date(2026, 11, 10, 0, 0, 0))).toBe(1);
    expect(puzzleNumberFor(new Date(2026, 11, 10, 23, 59, 59, 999))).toBe(1);
    expect(puzzleNumberFor(new Date(2026, 11, 11, 0, 0, 0))).toBe(2);
  });

  it('counts across months and years', () => {
    expect(puzzleNumberFor(new Date(2026, 11, 16))).toBe(7);
    expect(puzzleNumberFor(new Date(2027, 0, 1))).toBe(23);
  });

  it('is 0 or less before launch', () => {
    expect(puzzleNumberFor(new Date(2026, 11, 9, 23, 59))).toBe(0);
    expect(puzzleNumberFor(new Date(2026, 11, 7))).toBe(-2);
  });

  it("uses the player's local date, not UTC", () => {
    const instant = new Date('2026-12-10T23:30:00Z');
    process.env.TZ = 'America/Los_Angeles'; // 15:30 on 10 Dec
    expect(puzzleNumberFor(instant)).toBe(1);
    process.env.TZ = 'Asia/Tokyo'; // 08:30 on 11 Dec
    expect(puzzleNumberFor(instant)).toBe(2);
    process.env.TZ = 'Pacific/Kiritimati'; // UTC+14: 13:30 on 11 Dec
    expect(puzzleNumberFor(instant)).toBe(2);
    process.env.TZ = 'Pacific/Pago_Pago'; // UTC-11: 12:30 on 10 Dec
    expect(puzzleNumberFor(instant)).toBe(1);
  });

  it('is not shifted by daylight saving time changes', () => {
    process.env.TZ = 'America/New_York';
    // DST starts 14 March 2027; 23-hour day must still count as one day.
    expect(puzzleNumberFor(new Date(2027, 2, 14, 0, 30))).toBe(95);
    expect(puzzleNumberFor(new Date(2027, 2, 15, 0, 30))).toBe(96);
    process.env.TZ = 'Europe/Berlin';
    expect(puzzleNumberFor(new Date(2027, 2, 28, 23, 30))).toBe(109);
    expect(puzzleNumberFor(new Date(2027, 2, 29, 0, 30))).toBe(110);
  });
});
