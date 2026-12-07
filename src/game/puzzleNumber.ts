// Daily puzzle number: whole local calendar days since 10 December 2026 (that day is puzzle #1).
import { LAUNCH_DATE } from '../shared/types';
import type { PuzzleNumberFor } from '../shared/types';

const MS_PER_DAY = 24 * 60 * 60 * 1000;

/**
 * Uses the player's local year/month/day and does the day arithmetic in UTC, so daylight-saving
 * changes never shift the number. Returns 0 or less before launch day.
 */
export const puzzleNumberFor: PuzzleNumberFor = (date) => {
  const localDay = Date.UTC(date.getFullYear(), date.getMonth(), date.getDate());
  const launchDay = Date.UTC(LAUNCH_DATE.year, LAUNCH_DATE.month - 1, LAUNCH_DATE.day);
  return Math.round((localDay - launchDay) / MS_PER_DAY) + 1;
};
