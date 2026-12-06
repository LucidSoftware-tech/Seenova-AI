/**
 * Whether the report shows the text in other languages than its reader's: what the assistants and the pages said word
 * for word, a question's original, the copy suggested for the client's pages. Left out by default and included when the
 * reader says so (6 Dec 2026, the user: "only language must be fixed in report, and if user asks or clicks include uzbek
 * and russian too we must include"); the choice kept on this device, a convenience: the report reads either way.
 * `QuotesRoot` reads it for the report, and every left-out quote's own "Include" button sets it.
 */
const KEY = "seenova:report-quotes";
/** Told when the choice changes on this page; another tab's change comes as a `storage` event. */
const CHANGED = "seenova:report-quotes";
/** The choice when the browser won't keep it (storage blocked): it lasts this visit. */
let unkept: boolean | null = null;

export function subscribeQuotes(onChange: () => void) {
  window.addEventListener("storage", onChange);
  window.addEventListener(CHANGED, onChange);
  return () => {
    window.removeEventListener("storage", onChange);
    window.removeEventListener(CHANGED, onChange);
  };
}

/** True while the text in other languages is left out: until the reader includes it. */
export function quotesHidden(): boolean {
  if (unkept !== null) return unkept;
  try {
    return window.localStorage.getItem(KEY) !== "show";
  } catch {
    return true;
  }
}

export function chooseQuotes(hide: boolean) {
  try {
    window.localStorage.setItem(KEY, hide ? "hide" : "show");
    unkept = null;
  } catch {
    unkept = hide;
  }
  window.dispatchEvent(new Event(CHANGED));
}
