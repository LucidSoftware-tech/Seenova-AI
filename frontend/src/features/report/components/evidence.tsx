import { useLocale, useTimeZone, useTranslations } from "next-intl";
import { Quote } from "@/shared/components/quote";
import { AnswerMarkdown } from "@/shared/components/scores/answer-viewer";
import { ToneIcon } from "@/shared/components/scores/tone-icon";
import { isEngineKey, TIME_ZONE } from "@/shared/constants";
import { formatLongDate } from "@/shared/helpers/dates";
import { cn } from "@/shared/helpers/utils";
import type { Brand, Tone, WaveSlot } from "@/shared/types/api";
import { answerAnchor, answerLabels, excerptOf, type WaveAnswer } from "../helpers/evidence";
import { useSlotWords } from "../hooks/use-slot-words";

/**
 * One buyer answer as evidence (report spec rule 3, §4.13, Phase 0 item 0.5): its number, the assistant and
 * model, where its answer comes from and what it was told of the customer's place (its slot's surface and location),
 * the date and whether it searched the web; the question word for word with its language; the whole
 * answer with the tracked brands highlighted (the client's in its own color); every page it cites, as links.
 * `anchor` gives it the place a finding links to: only the evidence section's copy has it. With several runs
 * (Phase 0 item 0.6) it says which run it is; `paperBeginning` prints only its beginning on paper (the whole of
 * it stays on the screen and in the CSV). Its words stand apart as a quote in its own language (`lang`, 6 Dec 2026).
 */
export function AnswerCard({
  answer,
  number,
  question,
  brands,
  youId,
  slot,
  anchor = true,
  runs = 1,
  paperBeginning = false,
  lang,
}: {
  answer: WaveAnswer;
  number: number;
  /** Its slot in the check's slot log: the surface and the location it was asked with. */
  slot?: WaveSlot;
  /** The question it answers, when the card stands away from it. */
  question?: { text: string; lang: string };
  brands: Brand[];
  youId: string;
  anchor?: boolean;
  /** The check's runs of each question: above one, the card says which run it is. */
  runs?: number;
  paperBeginning?: boolean;
  /** The answer's language: its question's. */
  lang: string;
}) {
  const t = useTranslations("Report.evidence");
  const engines = useTranslations("Engines");
  const slotWords = useSlotWords();
  const locale = useLocale();
  const timeZone = useTimeZone() ?? TIME_ZONE;
  const surface = slotWords.surface(slot?.surface);
  const engine = isEngineKey(answer.engine) ? engines(answer.engine) : answer.engine;

  return (
    <article
      id={anchor ? answerAnchor(answer.id) : undefined}
      data-answer={answer.id}
      data-engine={answer.engine}
      data-date={answer.collected_at}
      className="flex scroll-mt-4 flex-col gap-2"
    >
      <p className="flex flex-wrap items-baseline gap-x-2 gap-y-0.5 text-xs text-muted-foreground print:break-after-avoid">
        <span className="font-semibold text-foreground tabular-nums">A{number}</span>
        <span aria-hidden>·</span>
        <span>{answer.model ? t("engineModel", { engine, model: answer.model }) : engine}</span>
        {surface && (
          <>
            <span aria-hidden>·</span>
            <span data-field="surface">{surface}</span>
          </>
        )}
        <span aria-hidden>·</span>
        <span data-field="location">{slotWords.located(slot?.location)}</span>
        {runs > 1 && (
          <>
            <span aria-hidden>·</span>
            <span>{t("runOf", { run: answer.run_index, runs })}</span>
          </>
        )}
        <span aria-hidden>·</span>
        <span>{formatLongDate(answer.collected_at, locale, timeZone)}</span>
        <span aria-hidden>·</span>
        <span>{t(answer.searched ? "searched" : "notSearched")}</span>
      </p>
      {question && (
        <p className="text-sm font-medium text-pretty">
          “{question.text}” <span className="text-xs font-normal text-muted-foreground uppercase">{question.lang}</span>
        </p>
      )}
      <NamedInAnswer mentions={answer.mentions} youId={youId} />
      {/* Word for word: the assistant's own words and numbers, none of them the report's, set apart as a quote in their
          language. On paper in a smaller type and two columns, so every answer prints in full without the PDF running
          to dozens of pages */}
      <Quote lang={lang}>
        {paperBeginning && (
          <p data-verbatim className="hidden text-[9.5px] leading-snug text-pretty print:block">
            {excerptOf(answer.text, [], 420)} <span className="text-muted-foreground">{t("beginningNote")}</span>
          </p>
        )}
        <div
          data-verbatim
          className={cn(paperBeginning && "print:hidden", "print:columns-2 print:gap-6 print:[&_.prose]:text-[9.5px] print:[&_.prose]:leading-snug print:[&_.prose_:is(h1,h2,h3,h4)]:my-[0.6em] print:[&_.prose_:is(h1,h2,h3,h4)]:text-[10.5px] print:[&_.prose_hr]:my-[0.8em]")}
        >
          <AnswerMarkdown answer={answer} brands={brands} youId={youId} />
        </div>
      </Quote>
      <div className={cn("flex flex-col gap-1 text-xs print:text-[9px]", paperBeginning && "print:hidden")}>
        <span className="font-medium">{t("cited", { count: answer.citations.length })}</span>
        {answer.citations.length === 0 ? (
          <span className="text-muted-foreground">{t("noCitations")}</span>
        ) : (
          <ol className="flex list-decimal flex-col gap-0.5 pl-4 text-muted-foreground print:block print:columns-2 print:gap-6">
            {answer.citations.map((citation, index) => (
              <li key={`${citation.url}-${index}`} className="wrap-anywhere">
                <a href={citation.url} target="_blank" rel="noopener noreferrer nofollow" className="underline-offset-2 hover:text-foreground hover:underline">
                  {citation.title || citation.url}
                </a>
                {citation.title && <span className="hidden print:inline"> ({citation.url})</span>}
              </li>
            ))}
          </ol>
        )}
      </div>
    </article>
  );
}

/** "Evidence: A3, A7": the answers behind a finding, each a link to it in the evidence section. */
export function EvidenceLinks({ ids, numbers }: { ids: string[]; numbers: Map<string, number> }) {
  const t = useTranslations("Report.evidence");
  const known = ids.filter((id) => numbers.has(id)).sort((a, b) => (numbers.get(a) ?? 0) - (numbers.get(b) ?? 0));
  if (known.length === 0) return null;
  return (
    <span className="inline-flex flex-wrap items-baseline gap-x-1 text-muted-foreground">
      {t("evidence")}
      {known.map((id, index) => (
        <span key={id}>
          <a href={`#${answerAnchor(id)}`} className="font-medium tabular-nums underline-offset-4 hover:text-foreground hover:underline">
            {answerLabels([id], numbers)}
          </a>
          {index < known.length - 1 && ","}
        </span>
      ))}
    </span>
  );
}

/**
 * The businesses an answer named, in its order, the tracked ones with their tone (6 Dec 2026: the questions section of
 * that day left out what its opened answers had shown, and the user wanted nothing cut). The client in its color; a
 * business not tracked in a dashed frame, as the report marks them, as the answer wrote it. No number before a name:
 * an answer gives a place only in a numbered list (report spec §6.3), and "#8" read as one (the page tests, the same
 * day); the answer's own words are under it.
 */
function NamedInAnswer({ mentions, youId }: { mentions: WaveAnswer["mentions"]; youId: string }) {
  const t = useTranslations("Answer");
  const named = [...mentions].filter((mention) => mention.name.trim()).sort((a, b) => a.position - b.position);
  if (named.length === 0) return <p className="text-xs text-muted-foreground">{t("none")}</p>;
  return (
    <div className="flex flex-wrap items-center gap-1.5 text-xs">
      <span className="text-muted-foreground">{t("named")}:</span>
      {named.map((mention) =>
        mention.tracked && mention.brand_id !== null ? (
          <span
            key={`${mention.brand_id}-${mention.position}`}
            className={cn("inline-flex items-center gap-1 rounded-md px-1.5 py-0.5", mention.brand_id === youId ? "bg-you-soft ring-1 ring-you/40" : "bg-muted")}
          >
            {mention.name}
            <ToneIcon tone={mention.tone as Tone} />
          </span>
        ) : (
          <span key={`${mention.name}-${mention.position}`} className="rounded-md border border-dashed border-foreground/30 px-1.5 py-0.5 text-muted-foreground">
            {mention.name}
          </span>
        ),
      )}
    </div>
  );
}
