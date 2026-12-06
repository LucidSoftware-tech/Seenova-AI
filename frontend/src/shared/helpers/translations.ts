import type { ThreeLanguages } from "@/shared/types/api";

/** A project's questions and topic names in the three languages, by the text as written (`Report.translations`). */
export type Translations = Record<string, ThreeLanguages>;

const LANGUAGES = ["uz", "ru", "en"] as const;
type Language = (typeof LANGUAGES)[number];

const isLanguage = (value: string): value is Language => (LANGUAGES as readonly string[]).includes(value);

/**
 * A question's or a topic's words in the reader's language (6 Dec 2026, the user: "English, Russian, and Uzbek is
 * mixed up in the report"), as the backend translated them once (`backend/app/translate.py`); as written when there
 * is no translation yet, or the reader's language is the text's own.
 */
export function textIn(text: string, locale: string, translations?: Translations | null): string {
  if (!isLanguage(locale)) return text;
  const found = (translations?.[text] ?? translations?.[text.trim()])?.[locale];
  return found && found.trim() ? found : text;
}

/** A topic's name: the sample data's own label when it has one, else its translation, else as written. */
export function topicIn(topic: string, locale: string, labels: Record<string, string> | undefined, translations?: Translations | null): string {
  return labels?.[topic] ?? textIn(topic, locale, translations);
}

const CYRILLIC = /[Ѐ-ӿ]/;
// Uzbek in Latin script: its oʻ and gʻ (as typed on a phone too: o', g'), or a word only Uzbek has among ours
const UZBEK = /[oOgG][ʻʼ'‘’`][a-zʻ]|\b(?:va|uchun|bilan|qanday|qaysi|haqida|yaxshi|kerak|emas|yoki|boʻyicha|hamda|bormi|nima|qayerda|mumkin|orqali|bepul|sizning|bizning|javob\w*|savol\w*|natija\w*|narx\w*|xizmat\w*)\b/i;
// Uzbek writes q before a vowel or l, where English writes it before u ("aloqa", "saqlanadi", "qilish"; 6 Dec 2026: "Aloqa
// uzilsa javoblar saqlanadi" was tagged English and shown in the English report as the reader's own language)
const UZBEK_Q = /\b[a-z]*q[aeiloy]/;
// Endings only Uzbek words have among ours ("tayyorgarlik", "javoblarni", "saytdagi")
const UZBEK_ENDINGS = /\b[a-z]{3,}(?:larni|larga|larda|lardan|dagi|ladi|lik|moqda|ingiz|imiz)\b/;

/**
 * The language a passage is written in, for its tag (`Quote`): Russian when it is in Cyrillic (the markets we serve
 * write Russian in it), Uzbek by its letters and words, English otherwise. For a page's words, whose language nothing
 * records; an answer's is its question's.
 */
export function languageOf(text: string): Language {
  if (CYRILLIC.test(text)) return "ru";
  return UZBEK.test(text) || UZBEK_Q.test(text) || UZBEK_ENDINGS.test(text) ? "uz" : "en";
}
