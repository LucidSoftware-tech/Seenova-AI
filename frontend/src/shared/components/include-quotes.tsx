"use client";

import { useTranslations } from "next-intl";
import { chooseQuotes } from "@/shared/helpers/quotes-choice";

/** A left-out quote's "Include": the text in other languages comes back everywhere in the report (`quotes-choice`). */
export function IncludeQuotes() {
  const t = useTranslations("Quotes");
  return (
    <button type="button" onClick={() => chooseQuotes(false)} className="shrink-0 font-medium text-foreground not-italic underline underline-offset-2 hover:no-underline print:hidden">
      {t("include")}
    </button>
  );
}
