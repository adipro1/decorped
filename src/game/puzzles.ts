// Chooses the puzzle for a puzzle number, in order from puzzles.json, looping when they run out.
import type { Puzzle, PuzzleFor } from '../shared/types';
import { PUZZLES } from './content';

/** Pure version: picks from any list. Numbers below 1 are treated as 1. */
export function puzzleFromList(list: readonly Puzzle[], puzzleNumber: number): Puzzle {
  if (list.length === 0) throw new Error('No puzzles available');
  const index = (Math.max(1, Math.floor(puzzleNumber)) - 1) % list.length;
  const puzzle = list[index];
  if (!puzzle) throw new Error(`No puzzle at index ${index}`);
  return puzzle;
}

export const puzzleFor: PuzzleFor = (puzzleNumber) => puzzleFromList(PUZZLES, puzzleNumber);
