"use client";

import { useTranslations } from "next-intl";
import { useSyncExternalStore } from "react";
import { Hint } from "@/shared/components/hint";
import { chooseQuotes, quotesHidden, subscribeQuotes } from "@/shared/helpers/quotes-choice";
import { useCountWords } from "@/shared/hooks/use-count-words";

/**
 * The report's choice of its text in other languages than the reader's (6 Dec 2026, the user: "either ask to include or
 * not, if yes just make it somehow separate from main language", then "only language must be fixed in report, and if
 * user asks or clicks include uzbek and russian too we must include"): "Include text in Russian and Uzbek" over the
 * paper, off until the reader ticks it (or presses a left-out quote's own "Include"). Each `Quote` inside hides by CSS
 * when the root says so, so the server draws the report once, every word in it. On paper the choice made prints.
 */
export function QuotesRoot({ languages, children }: { /** The quotes' languages other than the reader's; none: no switch. */ languages: string[]; children: React.ReactNode }) {
  const t = useTranslations("Quotes");
  const words = useCountWords();
  // Left out on the server and at first paint, as the default is; the reader's kept choice right after
  const hidden = useSyncExternalStore(subscribeQuotes, quotesHidden, () => true);
  const named = words.names(languages.map((language) => (language === "uz" || language === "ru" || language === "en" ? t(`languages.${language}`) : language.toUpperCase())));
  const label = t("label", { languages: named });

  return (
    <div className="group/quotes flex flex-col gap-2" data-quotes={hidden ? "hide" : "show"}>
      {languages.length > 0 && (
        <div className="flex flex-wrap items-center justify-end gap-x-3 gap-y-1.5 text-sm print:hidden">
          <label className="inline-flex cursor-pointer items-center gap-2 rounded-md bg-muted px-2.5 py-1.5 font-medium">
            <input type="checkbox" checked={!hidden} onChange={(event) => chooseQuotes(!event.target.checked)} className="size-4 cursor-pointer accent-foreground" />
            {/* Uzbek starts with the languages' names, in lower case */}
            {label.charAt(0).toUpperCase() + label.slice(1)}
          </label>
          <Hint text={t("hint")}>
            <span className="text-xs text-muted-foreground underline decoration-dotted underline-offset-2">{t("what")}</span>
          </Hint>
        </div>
      )}
      {children}
    </div>
  );
}
