// The contract between the game engine and the UI: shared types, constants and function signatures.
// Changing anything here affects both people: say so in the pull request title as "[contract]".

/** Puzzle #1 is played on this local calendar date (month is 1-based here). */
export const LAUNCH_DATE = { year: 2026, month: 12, day: 10 } as const;

/** Round 2 allows this many company guesses. */
export const MAX_COMPANY_GUESSES = 6;

/** Round 1 always offers exactly this many meanings. */
export const MEANING_OPTION_COUNT = 4;

/** Every company belongs to exactly one of these industries. */
export const INDUSTRIES = [
  'tech',
  'social-media',
  'gaming',
  'entertainment',
  'retail',
  'food-drink',
  'fashion',
  'automotive',
  'telecom',
  'finance',
  'travel',
  'health',
] as const;
export type Industry = (typeof INDUSTRIES)[number];

/** Company size by number of employees, from smallest (1) to largest (6). */
export type EmployeesBand = 1 | 2 | 3 | 4 | 5 | 6;
export const EMPLOYEES_BANDS: Record<EmployeesBand, string> = {
  1: 'under 1,000',
  2: '1,000–9,999',
  3: '10,000–49,999',
  4: '50,000–99,999',
  5: '100,000–500,000',
  6: 'over 500,000',
};

export interface Company {
  /** Lowercase slug, e.g. "example-corp-a". Never changes once used by a puzzle. */
  id: string;
  /** Display name, e.g. "Facebook". */
  name: string;
  /** Other names players might type, e.g. ["Meta"]. Used by autocomplete. */
  aliases: string[];
  industry: Industry;
  /** ISO 3166-1 alpha-2 country code of the headquarters, uppercase, e.g. "US". */
  country: string;
  /** Year founded, e.g. 2004. */
  founded: number;
  employeesBand: EmployeesBand;
}

export interface Puzzle {
  /** 1-based puzzle number. Puzzles are listed in order, with no gaps. */
  number: number;
  /** The euphemism sentence, copied word for word from the source. */
  quote: string;
  /**
   * Progressively longer exact excerpts of the original announcement, with the company's name
   * replaced by "[COMPANY]" and product names by "[PRODUCT]". One more is shown after each miss.
   */
  revealSteps: string[];
  /** Exactly 4 plain-English meanings: one correct, three plausible but wrong. */
  meaningOptions: string[];
  /** Index into meaningOptions of the correct meaning. */
  correctMeaning: number;
  /** One plain sentence: what the announcement actually meant. */
  meaningExplained: string;
  /** Company.id of the company that made the announcement. */
  companyId: string;
  /** Date of the announcement, YYYY-MM-DD. */
  date: string;
  /** https link to where the quote can be read. */
  sourceUrl: string;
  sourceTitle: string;
  /** True only after a human checked the quote word for word against the source. */
  verified: boolean;
}

/**
 * How a wrong company guess compares to the answer. All directions describe the ANSWER relative
 * to the guess: founded 'earlier' means the answer was founded earlier than the guessed company;
 * size 'bigger' means the answer has more employees than the guessed company.
 */
export interface Comparison {
  industry: 'match' | 'miss';
  country: 'match' | 'miss';
  founded: 'earlier' | 'later' | 'match';
  size: 'bigger' | 'smaller' | 'match';
  correct: boolean;
}

/** Where the player is in today's game. */
export type GamePhase = 'meaning' | 'company' | 'done';

/** Everything needed to restore a game in progress. Plain data, safe to JSON.stringify. */
export interface GameState {
  puzzleNumber: number;
  phase: GamePhase;
  /** Index the player chose in round 1, or null before they answer. */
  meaningGuess: number | null;
  /** Company ids guessed in round 2, in order. */
  companyGuesses: string[];
}

/** The outcome of a finished (or in-progress) game, used by the end screen, share text and stats. */
export interface GameResult {
  puzzleNumber: number;
  meaningCorrect: boolean;
  companySolved: boolean;
  /** Number of company guesses used (1–6). */
  guessesUsed: number;
}

// ---- Function signatures. Implementations live in src/game/ and are re-exported from src/game/index.ts.

/** Puzzle number for a moment in time, using the player's local calendar date. #1 = 10 Dec 2026. */
export type PuzzleNumberFor = (date: Date) => number;
/** The puzzle for a number, taken from puzzles.json in order and looping when they run out. */
export type PuzzleFor = (puzzleNumber: number) => Puzzle;
/** Compares a guessed company with the answer. */
export type CompareCompanies = (guess: Company, answer: Company) => Comparison;
/** Companies whose name or alias matches the query, case- and accent-insensitive, best first. */
export type SearchCompanies = (query: string) => Company[];
