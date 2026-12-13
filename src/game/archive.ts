// Archive: which puzzles fall in each week, what happened on each day, and which past puzzles can be practised.
import { LAUNCH_DATE } from '../shared/types';
import type { GameResult } from '../shared/types';

export const DAYS_PER_WEEK = 7;
const MS_PER_DAY = 24 * 60 * 60 * 1000;

/** found / missed: finished; unplayed: not finished yet; future: not out yet. */
export type DayStatus = 'found' | 'missed' | 'unplayed' | 'future';

export interface ArchiveDay {
  puzzleNumber: number;
  /** Calendar date of the puzzle, e.g. { year: 2026, month: 12, day: 12 } (month is 1–12). */
  date: { year: number; month: number; day: number };
  /** 0 = Sunday … 6 = Saturday. */
  weekday: number;
  isToday: boolean;
  status: DayStatus;
  /** Guesses used when found. */
  guesses: number | null;
}

/** The calendar date of a puzzle number (puzzle #1 is launch day). */
export function puzzleDate(puzzleNumber: number): ArchiveDay['date'] & { weekday: number } {
  const launch = Date.UTC(LAUNCH_DATE.year, LAUNCH_DATE.month - 1, LAUNCH_DATE.day);
  const d = new Date(launch + (puzzleNumber - 1) * MS_PER_DAY);
  return {
    year: d.getUTCFullYear(),
    month: d.getUTCMonth() + 1,
    day: d.getUTCDate(),
    weekday: d.getUTCDay(),
  };
}

/** Weeks count from launch day: week 0 holds puzzles 1–7, week 1 holds 8–14, and so on. */
export function weekOf(puzzleNumber: number): number {
  return Math.floor((Math.max(1, puzzleNumber) - 1) / DAYS_PER_WEEK);
}

/**
 * The seven days of a week, with what the player did on each. Results are looked up by puzzle number.
 * `count` is how many puzzles exist: days past the last one are 'future' too, even once their date has come.
 */
export function archiveWeek(
  week: number,
  today: number,
  resultOf: (puzzleNumber: number) => GameResult | undefined,
  count = Infinity,
): ArchiveDay[] {
  const lastOut = Math.min(today, count);
  return Array.from({ length: DAYS_PER_WEEK }, (_v, i) => {
    const puzzleNumber = week * DAYS_PER_WEEK + i + 1;
    const { weekday, ...date } = puzzleDate(puzzleNumber);
    const result = puzzleNumber <= lastOut ? resultOf(puzzleNumber) : undefined;
    const status: DayStatus =
      puzzleNumber > lastOut
        ? 'future'
        : !result
          ? 'unplayed'
          : result.companySolved
            ? 'found'
            : 'missed';
    return {
      puzzleNumber,
      date,
      weekday,
      isToday: puzzleNumber === today,
      status,
      guesses: result?.companySolved ? result.guessesUsed : null,
    };
  });
}

/** True when the week has at least one puzzle that is out (so the arrows can stop there). */
export function weekHasStarted(week: number, today: number): boolean {
  return week >= 0 && week * DAYS_PER_WEEK + 1 <= today;
}

/**
 * Reads a `?puzzle=3` link. Returns the puzzle to practise, or null for today's game:
 * missing, not a whole number, not out yet, past the last puzzle (`count`), or today's own number.
 */
export function practiceFromQuery(search: string, today: number, count = Infinity): number | null {
  const raw = new URLSearchParams(search).get('puzzle');
  if (raw === null || !/^\d+$/.test(raw)) return null;
  const n = Number(raw);
  return n >= 1 && n < today && n <= count ? n : null;
}
