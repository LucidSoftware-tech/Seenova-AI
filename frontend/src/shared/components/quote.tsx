import { useLocale, useTranslations } from "next-intl";
import { IncludeQuotes } from "@/shared/components/include-quotes";
import { cn } from "@/shared/helpers/utils";

/**
 * Words quoted as they were written: an assistant's answer, a page's text, a question as it was asked; and the copy we
 * suggest for the client's own page, in its site's language (`className` dashed). Set apart from
 * the page's own sentences (6 Dec 2026, the user: "English, Russian, and Uzbek is mixed up in the report … make it
 * somehow separate from main language"): on a tinted ground with its language's tag, never inside a sentence of ours.
 *
 * In the report, a quote in another language than the reader's is left out until the reader includes that text
 * (`QuotesRoot`, its `group/quotes`; `quotes-choice`); elsewhere it always shows. Left out, a line says a quote is there
 * with its own "Include" (`placeholder`), or nothing does: a question's original, under its translation. `line`: one line
 * under a heading, its tag before it.
 */
export function Quote({
  lang,
  children,
  placeholder = true,
  line = false,
  className,
}: {
  /** The quote's language: "uz", "ru", "en" (or another code, shown as its tag). */
  lang: string;
  children: React.ReactNode;
  placeholder?: boolean;
  line?: boolean;
  className?: string;
}) {
  const locale = useLocale();
  const t = useTranslations("Quotes");
  const foreign = lang !== locale;
  const known = lang === "uz" || lang === "ru" || lang === "en";
  const language = known ? t(`languages.${lang}`) : lang.toUpperCase();
  const tag = (
    <span aria-hidden className="shrink-0 font-mono text-[0.625rem] leading-[1.6] font-semibold tracking-wider text-muted-foreground uppercase">
      {lang}
    </span>
  );

  return (
    <div
      data-quote={lang}
      className={cn(
        "rounded-[3px] border-l-2 border-foreground/25 bg-muted/60 text-pretty",
        line ? "px-2 py-1 text-xs" : "px-3 py-2",
        foreign && !placeholder && "group-data-[quotes=hide]/quotes:hidden",
        className,
      )}
    >
      <div lang={lang} className={cn(line ? "flex items-baseline gap-2" : "flex flex-col gap-1", foreign && placeholder && "group-data-[quotes=hide]/quotes:hidden")}>
        {tag}
        <span className="sr-only">{t("in", { language })}</span>
        <div className="min-w-0">{children}</div>
      </div>
      {foreign && placeholder && (
        <p className="hidden flex-wrap items-baseline gap-x-2 text-xs text-muted-foreground italic group-data-[quotes=hide]/quotes:flex">
          <span>{capitalized(t("hidden", { language }))}</span>
          <IncludeQuotes />
        </p>
      )}
    </div>
  );
}

/** Uzbek's sentences start with the language's name, in lower case. */
const capitalized = (text: string) => text.charAt(0).toUpperCase() + text.slice(1);
