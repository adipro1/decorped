// Public API of the game engine: the UI imports from here, never from individual files.
export { puzzleNumberFor } from './puzzleNumber';
export { puzzleFor, puzzleFromList } from './puzzles';
export { compareCompanies } from './compare';
export {
  searchCompanies,
  searchCompanyList,
  normalize,
  matchedAlias,
  isExactMatch,
} from './search';
export {
  newGame,
  answerMeaning,
  guessCompany,
  missCount,
  restoreGame,
  meaningAnswerUnseen,
} from './state';
export { visibleRevealSteps, extraHints } from './reveal';
export type { ExtraHint } from './reveal';
export { resultFor } from './score';
export { releasedPuzzles } from './release';
export { PUZZLES, COMPANIES, ADMIN_TOOLS, IS_DEMO_CONTENT, companyById } from './content';
export { anyPuzzleFromQuery, randomPuzzleNumber, skipMeaningRound } from './admin';
export {
  DAYS_PER_WEEK,
  archiveWeek,
  practiceFromQuery,
  puzzleDate,
  weekHasStarted,
  weekOf,
} from './archive';
export type { ArchiveDay, DayStatus } from './archive';
