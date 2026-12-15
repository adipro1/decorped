// Content rules checked before every build: returns a list of problems (empty list = content is OK).
import { INDUSTRIES, MEANING_OPTION_COUNT } from '../src/shared/types';
import type { Company, Puzzle } from '../src/shared/types';
import { PLACEHOLDER_PREFIX, releasedPuzzles } from '../src/game/release';

export { PLACEHOLDER_PREFIX };

export interface ValidateOptions {
  /**
   * Production build: unverified puzzles are allowed but held back (see releasedPuzzles); it is an
   * error if nothing can be released, or if a puzzle marked verified still has a placeholder quote.
   */
  production: boolean;
}

/** Lowercase, accent-free, punctuation turned into spaces: used to find names inside quotes. */
function plain(text: string): string {
  return ` ${text
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
    .replace(/[^\p{Letter}\p{Number}]+/gu, ' ')
    .trim()} `;
}

/** True when `name` appears in `text` as whole word(s), ignoring case, accents and punctuation. */
export function mentions(text: string, name: string): boolean {
  const n = plain(name).trim();
  return n !== '' && plain(text).includes(` ${n} `);
}

const isPlaceholder = (text: string): boolean => text.trimStart().startsWith(PLACEHOLDER_PREFIX);

export function validateCompanies(companies: readonly Company[]): string[] {
  const errors: string[] = [];
  const seen = new Set<string>();
  for (const c of companies) {
    const where = `Company "${c.id}"`;
    if (!/^[a-z0-9]+(-[a-z0-9]+)*$/.test(c.id))
      errors.push(`${where}: id must be a lowercase slug like "my-company".`);
    if (seen.has(c.id)) errors.push(`${where}: duplicate id.`);
    seen.add(c.id);
    if (!c.name?.trim()) errors.push(`${where}: name is missing.`);
    if (!Array.isArray(c.aliases))
      errors.push(`${where}: aliases must be a list (it can be empty).`);
    if (!(INDUSTRIES as readonly string[]).includes(c.industry)) {
      errors.push(`${where}: industry "${c.industry}" is not one of: ${INDUSTRIES.join(', ')}.`);
    }
    if (!/^[A-Z]{2}$/.test(c.country))
      errors.push(`${where}: country must be a 2-letter ISO code like "US".`);
    if (!Number.isInteger(c.founded) || c.founded < 1600 || c.founded > new Date().getFullYear()) {
      errors.push(`${where}: founded must be a year.`);
    }
    if (![1, 2, 3, 4, 5, 6].includes(c.employeesBand))
      errors.push(`${where}: employeesBand must be 1 to 6.`);
  }
  return errors;
}

export function validatePuzzles(
  puzzles: readonly Puzzle[],
  companies: readonly Company[],
  options: ValidateOptions,
): string[] {
  const errors: string[] = [];
  const byId = new Map(companies.map((c) => [c.id, c]));
  const quotes = new Map<string, number>();

  if (puzzles.length === 0) errors.push('puzzles.json has no puzzles.');
  else if (options.production && releasedPuzzles(puzzles).length === 0)
    errors.push(
      'Nothing to release: puzzle #1 is not verified yet. A human must check it against its source first.',
    );

  puzzles.forEach((p, index) => {
    const where = `Puzzle #${p.number ?? '?'} (position ${index + 1})`;

    if (p.number !== index + 1) {
      errors.push(
        `${where}: number must be ${index + 1}. Add new puzzles at the end of the list only.`,
      );
    }

    if (options.production && p.verified && isPlaceholder(p.quote))
      errors.push(`${where}: marked verified but the quote is still a placeholder.`);

    if (typeof p.quote !== 'string' || p.quote.trim() === '')
      errors.push(`${where}: quote is missing.`);

    if (typeof p.sourceUrl !== 'string' || !p.sourceUrl.startsWith('https://')) {
      errors.push(`${where}: sourceUrl is missing or not https.`);
    } else {
      try {
        new URL(p.sourceUrl);
      } catch {
        errors.push(`${where}: sourceUrl is not a valid URL.`);
      }
    }
    if (!p.sourceTitle?.trim()) errors.push(`${where}: sourceTitle is missing.`);
    if (!/^\d{4}-\d{2}-\d{2}$/.test(p.date ?? '') || Number.isNaN(Date.parse(p.date))) {
      errors.push(`${where}: date must be YYYY-MM-DD.`);
    }
    if (!p.meaningExplained?.trim()) errors.push(`${where}: meaningExplained is missing.`);

    if (!Array.isArray(p.meaningOptions) || p.meaningOptions.length !== MEANING_OPTION_COUNT) {
      errors.push(`${where}: needs exactly ${MEANING_OPTION_COUNT} meaning options.`);
    } else if (
      new Set(p.meaningOptions.map((o) => o.trim().toLowerCase())).size !== MEANING_OPTION_COUNT
    ) {
      errors.push(`${where}: meaning options must all be different.`);
    }
    if (
      !Number.isInteger(p.correctMeaning) ||
      p.correctMeaning < 0 ||
      p.correctMeaning >= MEANING_OPTION_COUNT
    ) {
      errors.push(`${where}: correctMeaning must be 0, 1, 2 or 3.`);
    }

    if (!Array.isArray(p.revealSteps) || p.revealSteps.length === 0) {
      errors.push(`${where}: needs at least one reveal step.`);
    }

    const company = byId.get(p.companyId);
    if (!company) {
      errors.push(`${where}: companyId "${p.companyId}" is not in the company list.`);
    } else {
      const texts = [
        { label: 'quote', text: p.quote },
        ...(p.revealSteps ?? []).map((text, i) => ({ label: `reveal step ${i + 1}`, text })),
      ];
      for (const name of [company.name, ...company.aliases]) {
        for (const { label, text } of texts) {
          if (mentions(text, name))
            errors.push(`${where}: ${label} gives away the company ("${name}"). Use [COMPANY].`);
        }
      }
    }

    if (!isPlaceholder(p.quote ?? '')) {
      const key = plain(p.quote ?? '');
      const first = quotes.get(key);
      if (first !== undefined) errors.push(`${where}: same quote as puzzle #${first}.`);
      else quotes.set(key, p.number);
    }
  });

  return errors;
}
