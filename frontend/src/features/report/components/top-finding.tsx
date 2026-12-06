import { CaretDownIcon as ChevronDown } from "@phosphor-icons/react/dist/ssr/CaretDown";
import { useLocale, useTimeZone, useTranslations } from "next-intl";
import { Quote } from "@/shared/components/quote";
import { isEngineKey, TIME_ZONE } from "@/shared/constants";
import { formatLongDate } from "@/shared/helpers/dates";
import { textIn, type Translations } from "@/shared/helpers/translations";
import { cn } from "@/shared/helpers/utils";
import { useCountWords } from "@/shared/hooks/use-count-words";
import type { Brand, WaveResponse } from "@/shared/types/api";
import { sectionNumber } from "../constants";
import { answerLabels, answerNumbers, excerptOf } from "../helpers/evidence";
import { slotsByAnswer } from "../hooks/use-slot-words";
import { AnswerCard } from "./evidence";
import { BlockTitle, ReportCard } from "./report-parts";

/** The businesses not tracked a top finding names when AI named no tracked one, the most named first. */
const OTHERS_NAMED = 3;

/**
 * The report's top finding (spec §4.1, §4.14, Phase 0 item 0.5), computed by the backend (`metrics.top_finding`):
 * one buyer question with who appeared in its answers and whether the client did, each answer by its assistant,
 * date and a passage word for word, and "Open evidence" with the whole answers and their cited pages. On paper it
 * can't open: it points to the answers in the questions section. With no tracked business named anywhere, the
 * businesses AI named instead, or the open shelf when it named none. The question reads in the reader's language with
 * its original under it, and the passages stand apart as quotes (6 Dec 2026).
 */
export function TopFinding({
  wave,
  brands,
  youId,
  paperNote,
  translations,
}: {
  wave: WaveResponse;
  brands: Brand[];
  youId: string;
  /** What the paper says of the whole answers; the report's own questions section when not given. */
  paperNote?: string;
  /** The project's questions in the three languages (`Report.translations`). */
  translations?: Translations | null;
}) {
  const t = useTranslations("Report.topFinding");
  const engines = useTranslations("Engines");
  const words = useCountWords();
  const locale = useLocale();
  const timeZone = useTimeZone() ?? TIME_ZONE;
  const found = wave.metrics.top_finding;
  if (!found) return null;
  const client = brands.find((brand) => brand.id === youId);

  if (found.kind === "open" || !found.prompt_id) {
    // No tracked business named: the open shelf only when AI named no business at all, else the ones it named instead
    // (6 Dec 2026, the audit: "the shelf is open to whoever gets there first" stood where AI named others in every answer)
    const { providers } = wave.metrics;
    const others = providers.rows.filter((row) => !row.tracked && row.answers > 0).slice(0, OTHERS_NAMED);
    return (
      <div data-block="top-finding" className="flex flex-col gap-2 print:break-inside-avoid">
        <BlockTitle>{t("title")}</BlockTitle>
        <ReportCard className="p-4 text-sm text-pretty">
          {others.length > 0 ? t("openOthers", { names: words.names(others.map((row) => `${row.name} (${row.answers})`)), answers: providers.answers, count: others.length }) : t("open")}
        </ReportCard>
      </div>
    );
  }

  const prompt = wave.wave.prompts.find((candidate) => candidate.id === found.prompt_id);
  const byId = new Map(wave.wave.answers.map((answer) => [answer.id, answer]));
  const answers = found.answers.flatMap((id) => (byId.has(id) ? [byId.get(id) as (typeof wave.wave.answers)[number]] : []));
  const numbers = answerNumbers(wave.wave);
  const slots = slotsByAnswer(wave.wave);
  const named = found.named.flatMap((id) => brands.filter((brand) => brand.id === id));
  const spellings = [...named, ...(client ? [client] : [])].flatMap((brand) => [brand.name, ...brand.aliases]);
  const engineName = (engine: string) => (isEngineKey(engine) ? engines(engine) : engine);
  const brand = client?.name ?? "";
  // The question in the reader's language; as asked when it has no translation (a free check's snapshot has none)
  const shown = prompt ? textIn(prompt.text, locale, translations) : "";
  const who =
    found.kind === "competitor"
      ? t("competitor", { names: words.names(named.map((rival) => rival.name)), brand })
      : found.kind === "shared"
        ? t("shared", { names: words.names(named.map((rival) => rival.name)), brand, named: found.client_named, answers: found.of })
        : t("client", { brand, named: found.client_named, answers: found.of });

  // On paper the whole block, title and card, stays on one page: with only its answers kept whole, Chrome moved them to
  // the next page and left the card's empty frame under its title at the foot of the page before (29 Nov 2026). A card
  // taller than a page (many runs) is still split, as Chrome splits anything that can't fit.
  return (
    <div data-block="top-finding" className="flex flex-col gap-2 print:break-inside-avoid">
      <BlockTitle>{t("title")}</BlockTitle>
      <ReportCard className="flex flex-col gap-3 p-4">
        <div className="flex flex-col gap-1">
          <p className="text-base font-semibold text-pretty">
            {shown}{" "}
            <span className="text-xs font-normal text-muted-foreground">
              {t("meta", { lang: (prompt?.lang ?? "").toUpperCase(), answers: found.of })}
            </span>
          </p>
          {prompt && shown !== prompt.text && (
            <Quote lang={prompt.lang} line placeholder={false}>
              {prompt.text}
            </Quote>
          )}
          {/* Lost in red, won in green (2 Dec 2026, the user: "numbers are not colored and not visible") */}
          <p className={cn("text-sm font-semibold text-pretty", found.kind === "competitor" ? "text-worse" : found.kind === "client" ? "text-better" : "text-foreground")}>{who}</p>
        </div>
        <ul className="flex flex-col gap-2">
          {answers.map((answer) => (
            <li key={answer.id} className="flex flex-col gap-0.5 border-l-2 border-foreground/20 pl-3 text-sm print:break-inside-avoid">
              <span className="text-xs text-muted-foreground">
                <span className="font-semibold text-foreground tabular-nums">A{numbers.get(answer.id)}</span> · {engineName(answer.engine)}
                {wave.wave.wave.runs_per_prompt > 1 && ` · ${t("runOf", { run: answer.run_index, runs: wave.wave.wave.runs_per_prompt })}`} ·{" "}
                {formatLongDate(answer.collected_at, locale, timeZone)} ·{" "}
                {t("cited", { count: answer.citations.length })}
              </span>
              <Quote lang={answer.lang}>
                <span data-verbatim className="text-pretty print:line-clamp-2">
                  {excerptOf(answer.text, spellings)}
                </span>
              </Quote>
            </li>
          ))}
        </ul>
        {/* The whole answers: opened on the screen; on paper the evidence section holds them */}
        <details className="group print:hidden">
          <summary className="inline-flex cursor-pointer list-none items-center gap-1.5 text-sm font-medium underline-offset-4 hover:underline [&::-webkit-details-marker]:hidden">
            {t("openEvidence")}
            <ChevronDown aria-hidden className="size-3.5 transition-transform group-open:rotate-180" />
          </summary>
          <div className="mt-3 flex flex-col gap-4">
            {answers.map((answer) => (
              <AnswerCard key={answer.id} answer={answer} number={numbers.get(answer.id) ?? 0} slot={slots.get(answer.id)} brands={brands} youId={youId} anchor={false} runs={wave.wave.wave.runs_per_prompt} lang={answer.lang} />
            ))}
          </div>
        </details>
        <p className="hidden text-xs text-pretty text-muted-foreground print:block">
          {paperNote ?? t("printNote", { answers: answerLabels(found.answers, numbers), section: sectionNumber("appendix") })}
        </p>
      </ReportCard>
    </div>
  );
}
