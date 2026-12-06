import { CheckIcon as Check } from "@phosphor-icons/react/dist/ssr/Check";
import { XIcon as X } from "@phosphor-icons/react/dist/ssr/X";
import { useLocale, useMessages, useTranslations } from "next-intl";
import { AnswersMayDiffer } from "@/shared/components/answers/answers-may-differ";
import { Quote } from "@/shared/components/quote";
import { NamedBrandChips } from "@/shared/components/scores/named-brand-chips";
import { ToneIcon } from "@/shared/components/scores/tone-icon";
import { isEngineKey } from "@/shared/constants";
import { namedBrands } from "@/shared/helpers/scores";
import { textIn, topicIn } from "@/shared/helpers/translations";
import { cn } from "@/shared/helpers/utils";
import type { Brand, Report, Tone, Wave, WaveShelf } from "@/shared/types/api";
import { answerLabels, orderedAnswers, type WaveAnswer } from "../helpers/evidence";
import { slotsByAnswer } from "../hooks/use-slot-words";
import { AnswerCard } from "./evidence";
import { AnswersCsv } from "./answers-csv";
import { QuestionList, type QuestionItem } from "./question-list";

const ENGINE_ORDER = ["chatgpt", "gemini", "google_aio", "google_ai_mode"];
const TONES: Tone[] = ["positive", "neutral", "negative"];

/**
 * Every buyer question and its answers in one place (6 Dec 2026, the user: "all questions and answers under one"; asked,
 * "One section, a card each"): what "All questions and answers" and "Evidence" showed apart, each question once. A
 * card: the question in the reader's language with its original set apart under it, its topic, whether each assistant
 * named the client in its answer, who the answers named; then its answers word for word, one tab per assistant, each
 * with its number (A1…, which the findings link to), where and when it was asked, and the pages it cites. On paper
 * every answer prints in full under its question (with several runs, only the questions where a tracked business is
 * named; the others by their beginning, Phase 0 item 0.6), and the answers download as a CSV.
 */
export function Questions({ report, wave, shelf, brands, youId }: { report: Report; wave: Wave; shelf?: WaveShelf; brands: Brand[]; youId: string }) {
  const t = useTranslations("Report.questions");
  const evidence = useTranslations("Report.evidence");
  const engineNames = useTranslations("Engines");
  const locale = useLocale();
  const messages = useMessages();
  const answers = orderedAnswers(wave);
  const numbers = new Map(answers.map((answer, index) => [answer.id, index + 1]));
  const slots = slotsByAnswer(wave);
  const results = new Map(report.prompts.map((result) => [result.prompt.id, result]));
  const questions = wave.prompts.filter((prompt) => prompt.group === "discovery" && answers.some((answer) => answer.prompt_id === prompt.id));
  const runs = wave.wave.runs_per_prompt;
  const tracked = new Set(brands.map((brand) => brand.id));
  // With several runs, the questions printed in full: a tracked business is named in an answer
  const key = new Set(answers.filter((answer) => answer.mentions.some((mention) => mention.brand_id !== null && tracked.has(mention.brand_id))).map((answer) => answer.prompt_id));
  const engines = ENGINE_ORDER.filter((engine) => answers.some((answer) => answer.engine === engine));
  const engineName = (engine: string) => (isEngineKey(engine) ? engineNames(engine) : engine);
  const namesYou = (answer: WaveAnswer) => answer.mentions.some((mention) => mention.brand_id === youId);
  // Each question's businesses not tracked, counted over its answers in the data object (6 Dec 2026: a card read "no
  // tracked business named" where its answers named other businesses in every answer)
  const othersOf = new Map((shelf?.questions ?? []).map((row) => [row.prompt_id, (row.names ?? []).filter((entry) => !entry.tracked)]));

  const items: QuestionItem[] = questions.map((prompt, index) => {
    const theirs = answers.filter((answer) => answer.prompt_id === prompt.id);
    const named = theirs.filter(namesYou).length;
    const result = results.get(prompt.id);
    // Everyone the answers named, the client among them in its own color; the badge reads red when only others were
    const everyone = result ? namedBrands(result, brands, youId) : [];
    const others = othersOf.get(prompt.id) ?? [];
    const rivals = everyone.filter((entry) => entry.brand.id !== youId).length + others.length;
    const shown = textIn(prompt.text, locale, report.translations);
    const pages = new Set(theirs.flatMap((answer) => answer.citations.map((citation) => citation.url))).size;
    const topic = prompt.topic ? topicIn(prompt.topic, locale, messages.Topics as Record<string, string>, report.translations) : null;

    const badge = (
      <span
        className={cn(
          "mt-0.5 h-fit shrink-0 rounded-md px-1.5 py-0.5 text-xs font-semibold tabular-nums",
          named > 0 ? "bg-you-soft text-you ring-1 ring-you/40" : rivals > 0 ? "bg-worse/10 text-worse ring-1 ring-worse/30" : "bg-muted text-muted-foreground",
        )}
      >
        {named}/{theirs.length}
        <span className="sr-only"> {t("namedYou", { count: named, total: theirs.length })}</span>
      </span>
    );
    const head = (
      <div className="flex min-w-0 flex-col gap-1.5">
        <h3 className="text-[0.9375rem] font-semibold text-pretty print:break-after-avoid">
          <span className="mr-1.5 text-muted-foreground tabular-nums">{index + 1}.</span>
          {shown}
        </h3>
        {/* The question as it was asked, set apart, where it reads translated above */}
        {shown !== prompt.text && (
          <Quote lang={prompt.lang} line placeholder={false}>
            {prompt.text}
          </Quote>
        )}
        <p className="text-xs text-pretty text-muted-foreground">
          {[
            topic,
            prompt.lang.toUpperCase(),
            answerLabels(
              theirs.map((answer) => answer.id),
              numbers,
            ),
          ]
            .filter(Boolean)
            .join(" · ")}
        </p>
        {/* Whether each assistant named the client: ✓ in every answer, ✗ in none, a count when its runs differ, — no answer */}
        <ul className="flex flex-wrap gap-x-3.5 gap-y-1 text-sm">
          {engines.map((engine) => {
            const own = theirs.filter((answer) => answer.engine === engine);
            const k = own.filter(namesYou).length;
            return (
              <li key={engine} className="inline-flex items-center gap-1">
                <span className="text-muted-foreground">{engineName(engine)}</span>
                {own.length === 0 ? (
                  <span className="text-muted-foreground">
                    —<span className="sr-only"> {t("marks.none")}</span>
                  </span>
                ) : own.length > 1 && k > 0 && k < own.length ? (
                  <span className="font-semibold text-you tabular-nums">
                    {k}/{own.length}
                  </span>
                ) : k > 0 ? (
                  <Check aria-label={t("marks.named")} weight="bold" className="size-3.5 text-better" />
                ) : (
                  <X aria-label={t("marks.notNamed")} weight="bold" className="size-3.5 text-worse" />
                )}
              </li>
            );
          })}
        </ul>
        {everyone.length > 0 ? (
          <div className="flex flex-wrap items-center gap-1.5 text-xs">
            <span className="text-muted-foreground">{t("named")}</span>
            <NamedBrandChips named={everyone} youId={youId} />
          </div>
        ) : (
          others.length === 0 && <p className="text-xs text-muted-foreground">{t("nobody")}</p>
        )}
        {/* The businesses not tracked its answers named, as they wrote them (unverified), each with its answers */}
        {others.length > 0 && (
          <p className="text-xs text-pretty">
            <span className="text-muted-foreground">{t(everyone.length > 0 ? "alsoNamed" : "namedOthers")} </span>
            {others.map((entry, at) => (
              <span key={entry.name}>
                {at > 0 && ", "}
                <span className="font-medium">{entry.name}</span> <span className="text-muted-foreground tabular-nums">{entry.answers}/{theirs.length}</span>
              </span>
            ))}
          </p>
        )}
      </div>
    );

    return {
      id: prompt.id,
      lang: prompt.lang,
      missing: named === 0,
      badge,
      head,
      summary: t("summary", { count: theirs.length, pages }),
      answers: theirs.map((answer) => ({
        id: answer.id,
        label: `A${numbers.get(answer.id) ?? 0} · ${engineName(answer.engine)}${runs > 1 ? ` · ${evidence("runOf", { run: answer.run_index, runs })}` : ""}`,
        node: (
          <AnswerCard
            answer={answer}
            number={numbers.get(answer.id) ?? 0}
            slot={slots.get(answer.id)}
            brands={brands}
            youId={youId}
            runs={runs}
            lang={prompt.lang}
            paperBeginning={runs > 1 && !key.has(prompt.id)}
          />
        ),
      })),
    };
  });

  return (
    <div className="flex flex-col gap-3">
      <AnswersMayDiffer collectedAt={report.method.collectedAt} paper />
      <div className="flex flex-wrap items-center justify-between gap-x-4 gap-y-2">
        <p className="text-sm text-pretty text-muted-foreground">
          {evidence("count", {
            answers: answers.length,
            questions: questions.length,
          })}
          {runs > 1 && <span className="hidden print:inline"> {evidence("paperKey")}</span>}
        </p>
        <AnswersCsv wave={wave} brands={brands} youId={youId} />
      </div>
      <p className="flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground">
        <span>{t("toneLegend")}:</span>
        {TONES.map((tone) => (
          <ToneLegend key={tone} tone={tone} />
        ))}
      </p>
      <QuestionList items={items} />
    </div>
  );
}

function ToneLegend({ tone }: { tone: Tone }) {
  const t = useTranslations("Tone");
  return (
    <span className="inline-flex items-center gap-1">
      <ToneIcon tone={tone} />
      <span aria-hidden>{t(tone)}</span>
    </span>
  );
}
