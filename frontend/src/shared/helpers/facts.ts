type Language = "uz" | "ru" | "en";

/** A wrong fact as stored: its sentences in the project's report language, and in the interface's three languages when
 * the check kept them (a brand answer's statement). */
interface FactWords {
  claim: string;
  correct: string;
  texts?: { claim: Record<Language, string>; correct: Record<Language, string> };
}

/** A wrong fact's claim and correction in the reader's language, else as stored (5 Dec 2026: an English report quoted
 * a wrong fact in Uzbek, the project's report language). */
export function factIn(fact: FactWords, locale: string): { claim: string; correct: string } {
  const language = locale as Language;
  return { claim: fact.texts?.claim[language] || fact.claim, correct: fact.texts?.correct[language] || fact.correct };
}
