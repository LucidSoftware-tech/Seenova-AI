"use client";

import { useTranslations } from "next-intl";
import { useSyncExternalStore } from "react";
import { Hint } from "@/shared/components/hint";
import { cn } from "@/shared/helpers/utils";
import { useCountWords } from "@/shared/hooks/use-count-words";

/** The reader's choice, kept on this device: a convenience, the report reads either way. */
const KEY = "seenova:report-quotes";
/** Told when the choice changes on this page; another tab's change comes as a `storage` event. */
const CHANGED = "seenova:report-quotes";
/** The choice when the browser won't keep it (storage blocked): it lasts this visit. */
let unkept: boolean | null = null;

function subscribe(onChange: () => void) {
  window.addEventListener("storage", onChange);
  window.addEventListener(CHANGED, onChange);
  return () => {
    window.removeEventListener("storage", onChange);
    window.removeEventListener(CHANGED, onChange);
  };
}

function hiddenNow(): boolean {
  if (unkept !== null) return unkept;
  try {
    return window.localStorage.getItem(KEY) === "hide";
  } catch {
    return false;
  }
}

function choose(hide: boolean) {
  try {
    window.localStorage.setItem(KEY, hide ? "hide" : "show");
    unkept = null;
  } catch {
    unkept = hide;
  }
  window.dispatchEvent(new Event(CHANGED));
}

/**
 * The report's switch for its quotes in other languages than the reader's (6 Dec 2026, the user: "either ask to include
 * or not, if yes just make it somehow separate from main language"; asked, they chose "Switch + set apart"): "Quotes in
 * Russian and Uzbek: Show / Hide" over the paper. Each `Quote` inside hides by CSS when the root says so, so the server
 * draws the report once. Shown by default: the quotes are the findings' evidence. On paper the choice made prints.
 */
export function QuotesRoot({ languages, children }: { /** The quotes' languages other than the reader's; none: no switch. */ languages: string[]; children: React.ReactNode }) {
  const t = useTranslations("Quotes");
  const words = useCountWords();
  // Shown on the server and at first paint; the reader's kept choice right after
  const hidden = useSyncExternalStore(subscribe, hiddenNow, () => false);

  const label = t("label", { languages: words.names(languages.map((language) => (language === "uz" || language === "ru" || language === "en" ? t(`languages.${language}`) : language.toUpperCase()))) });

  return (
    <div className="group/quotes flex flex-col gap-2" data-quotes={hidden ? "hide" : "show"}>
      {languages.length > 0 && (
        <div className="flex flex-wrap items-center justify-end gap-x-3 gap-y-1.5 text-sm print:hidden">
          <Hint text={t("hint")}>
            <span className="text-muted-foreground">{label}</span>
          </Hint>
          <div role="group" aria-label={label} className="inline-flex rounded-md bg-muted p-0.5">
            {[false, true].map((hide) => (
              <button
                key={String(hide)}
                type="button"
                aria-pressed={hidden === hide}
                onClick={() => choose(hide)}
                className={cn("rounded-[5px] px-2.5 py-1 font-medium transition-colors", hidden === hide ? "bg-background text-foreground shadow-xs" : "text-muted-foreground hover:text-foreground")}
              >
                {t(hide ? "hide" : "show")}
              </button>
            ))}
          </div>
        </div>
      )}
      {children}
    </div>
  );
}
