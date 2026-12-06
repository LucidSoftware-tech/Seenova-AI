import { CheckIcon as Check } from "@phosphor-icons/react/dist/ssr/Check";
import { MinusIcon as Minus } from "@phosphor-icons/react/dist/ssr/Minus";
import { XIcon as X } from "@phosphor-icons/react/dist/ssr/X";
import { useLocale, useTranslations } from "next-intl";
import { Quote } from "@/shared/components/quote";
import { AnswerMarkdown } from "@/shared/components/scores/answer-viewer";
import { byTopic, statementsOf, type Statement } from "@/shared/helpers/statements";
import { textIn } from "@/shared/helpers/translations";
import { cn } from "@/shared/helpers/utils";
import { shareOf, useCountWords } from "@/shared/hooks/use-count-words";
import type { BrandView, Report, WaveMetrics } from "@/shared/types/api";
import { Fold } from "@/shared/components/fold";
import { BlockTitle, PercentBar, ReportCard, ReportTable, Share } from "./report-parts";
import { VERSUS_TEXT, versusOf } from "./versus";
import { isEngineKey } from "@/shared/constants";
import { mostNamed } from "../helpers/untracked";

type Locale = "uz" | "ru" | "en";

const CHECK_MARK = {
  confirmed: { icon: Check, color: "text-positive" },
  contradicted: { icon: X, color: "text-negative" },
  unverified: { icon: Minus, color: "text-muted-foreground" },
} as const;

const KNOWN_TONE: Record<BrandView["known"], string> = { knows: "text-positive", confuses: "text-progress", unknown: "text-negative" };

/** The assistants in the order the report names them everywhere. */
const ENGINE_ORDER = ["chatgpt", "gemini", "google_aio", "google_ai_mode"];

/** The brand answers by assistant, in the report's order. */
const byEngine = (views: BrandView[]) =>
  [...new Set(views.map((view) => view.engine))]
    .sort((a, b) => (ENGINE_ORDER.indexOf(a) + 1 || 99) - (ENGINE_ORDER.indexOf(b) + 1 || 99))
    .map((engine) => ({ engine, views: views.filter((view) => view.engine === engine) }));

/** The brand questions asked, once each, in the project's order (each is put to every assistant). */
function brandQuestions(report: Report, views: BrandView[]): { text: string; language: string }[] {
  const asked = new Map(views.map((view) => [view.question, view.language as string]));
  const ordered = (report.project.brandQuestions ?? []).filter((question) => asked.has(question.text)).map((question) => ({ text: question.text, language: question.language as string }));
  return [...ordered, ...[...asked].filter(([text]) => !ordered.some((question) => question.text === text)).map(([text, language]) => ({ text, language }))];
}

/**
 * Each assistant apart (the user, 17 Nov 2026: "AI overview, Gemini, ChatGPT – facts about our brand, what AI
 * knows" and "separate … shares of knowing the brand"). A: how often each names the client, beside whom it
 * names most (every brand that ties), counted over its own answers, from the check's data object (Phase 0
 * item 0.3). B: what each says when asked about the business by name, a separate check apart from every count
 * of the buyers' answers. Since 6 Dec 2026 (the user: "two Gemini knows you … make it under section Gemini info about
 * you … and all questions and answers under one"; asked, "One block per assistant") the brand questions are listed
 * once, each in the reader's language with its original beside it, then a block per assistant: whether it knows the
 * business over its answers, everything it said once (with the answers that said it), each against the website (the
 * same, different with what the website says, or not on it), and its answers in full, folded.
 */
export function Assistants({ report, metrics }: { report: Report; metrics: WaveMetrics }) {
  const t = useTranslations("Report.assistants");
  const headline = useTranslations("Report.headline");
  const engineNames = useTranslations("Engines");
  const locale = useLocale() as Locale;
  const words = useCountWords();
  const { brand, competitors } = report.project;
  const nameOf = (id: string) => [brand, ...competitors].find((item) => item.id === id)?.name ?? id;
  const views = report.brandView ?? [];

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-col gap-2 print:break-inside-avoid">
        <BlockTitle>{t("sharesTitle")}</BlockTitle>
        <ReportCard className="overflow-x-auto">
          <ReportTable
            head={
              <>
                <th>{t("columns.assistant")}</th>
                <th className="text-right">{t("columns.answers")}</th>
                <th className="w-[38%]">{t("columns.you")}</th>
                <th>{t("columns.leader")}</th>
              </>
            }
          >
            {metrics.assistants.map((row) => {
              // Who it names most, the businesses not tracked among them (6 Dec 2026: "names nobody" stood where an
              // assistant named only businesses that aren't tracked)
              const most = mostNamed(row.top, row.others);
              const tracked = most.tracked.includes(brand.id)
                ? [`${nameOf(brand.id)} (${t("youLead")})`, ...most.tracked.filter((id) => id !== brand.id).map(nameOf)]
                : most.tracked.map(nameOf);
              const names = [...tracked, ...most.untracked.map((name) => `${name} (${headline("notTracked")})`)];
              // The client's count against the most named of the others, as before among the tracked brands (itself
              // when it is at the top), the businesses not tracked beside them
              const rival = Math.max(row.others?.value ?? 0, row.top.ids.includes(brand.id) ? row.named : row.top.value);
              return (
                <tr key={row.engine}>
                  <th scope="row" className="text-left font-semibold">
                    {isEngineKey(row.engine) ? engineNames(row.engine) : row.engine}
                  </th>
                  <td className="text-right tabular-nums">{row.answers}</td>
                  <td>
                    <span className="flex items-center gap-3">
                      <PercentBar value={shareOf(row.named, row.answers) ?? 0} className="min-w-16 flex-1" />
                      <Share k={row.named} n={row.answers} className={cn("shrink-0 font-bold whitespace-nowrap", VERSUS_TEXT[versusOf(row.named, rival)])} />
                    </span>
                  </td>
                  <td className="text-pretty">
                    {most.value > 0 ? (
                      <>
                        {/* "(you)" right after the client's name, the client first when tied: after the list it read
                            "Client and Rival (you)", as if both were the client (the live test of 5 Dec 2026) */}
                        {words.names(names)}
                        {most.more > 0 && ` ${t("more", { count: most.more })}`}
                        <span className={cn("tabular-nums", !most.tracked.includes(brand.id) && most.value > row.named ? "font-semibold text-worse" : "text-muted-foreground")}>
                          {" "}
                          · {t("leaderNamed", { count: most.value, total: row.answers })}
                          {names.length + most.more > 1 && ` · ${t("tied")}`}
                        </span>
                        {most.trackedBelow && (
                          <span className="mt-0.5 block text-xs text-muted-foreground">
                            {t("trackedMost", {
                              names: words.names(most.trackedBelow.ids.map((id) => (id === brand.id ? `${nameOf(id)} (${t("youLead")})` : nameOf(id)))),
                              count: most.trackedBelow.value,
                              total: row.answers,
                            })}
                          </span>
                        )}
                      </>
                    ) : (
                      <span className="text-muted-foreground">{t("nobody")}</span>
                    )}
                  </td>
                </tr>
              );
            })}
          </ReportTable>
        </ReportCard>
        {/* Only for a check Google's AI Overview didn't answer (asked since 3 Dec 2026) */}
        {!metrics.assistants.some((row) => row.engine === "google_aio") && <p className="text-xs text-pretty text-muted-foreground">{t("notYet")}</p>}
      </div>

      <div className="flex flex-col gap-3">
        <BlockTitle>{t("knowsTitle", { brand: report.project.brand.name })}</BlockTitle>
        <p className="text-xs text-pretty text-muted-foreground">{t("separate")}</p>
        {views.length === 0 ? (
          <p className="text-sm text-pretty">{t("notAsked")}</p>
        ) : (
          <>
            <CheckCounts statements={byEngine(views).flatMap(({ views: theirs }) => statementsOf(theirs, locale))} overall />
            <BrandQuestions report={report} views={views} />
            {byEngine(views).map(({ engine, views: theirs }) => (
              <AssistantKnows key={engine} views={theirs} report={report} />
            ))}
          </>
        )}
      </div>
    </div>
  );
}

/** The brand questions, once, each in the reader's language with its original set apart under it. */
function BrandQuestions({ report, views }: { report: Report; views: BrandView[] }) {
  const t = useTranslations("Report.assistants");
  const locale = useLocale();
  const questions = brandQuestions(report, views);
  return (
    <div data-block="brand-questions" className="flex flex-col gap-1.5 print:break-inside-avoid">
      <p className="text-xs font-semibold tracking-wide text-muted-foreground uppercase">{t("askedTitle", { count: questions.length })}</p>
      <ol className="flex flex-col gap-1.5">
        {questions.map((question, index) => {
          const shown = textIn(question.text, locale, report.translations);
          return (
            <li key={question.text} className="flex gap-2 text-sm">
              <span className="w-4 shrink-0 font-semibold text-muted-foreground tabular-nums">{index + 1}.</span>
              <span className="flex min-w-0 flex-1 flex-col gap-1">
                <span className="text-pretty">
                  <span className="font-medium">{shown}</span>{" "}
                  {/* Its language, as section 10's questions say theirs: two questions asked in two languages can read
                      the same once translated (6 Dec 2026) */}
                  <span className="text-xs font-medium text-muted-foreground uppercase">{question.language}</span>
                </span>
                {/* The original where the question reads translated; a question in the reader's language is its own */}
                {shown !== question.text && (
                  <Quote lang={question.language} line placeholder={false}>
                    {question.text}
                  </Quote>
                )}
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}

/** The order a statement needs acting on: a different fact first, then one the website doesn't state. */
const ACT_ORDER: Statement["check"][] = ["contradicted", "unverified"];

/**
 * One assistant's block (6 Dec 2026, the user's "fix section 4": it listed 129 statements on the user's own platform, 119
 * of them matching the website, the 10 to act on among them): whether it knows the business, how its statements stand
 * against the website, then only what differs from the website or isn't on it, the matching ones folded behind a line
 * (on the screen only: on paper their count says it), and its answers word for word, folded.
 */
function AssistantKnows({ views, report }: { views: BrandView[]; report: Report }) {
  const t = useTranslations("Report.assistants");
  const engineNames = useTranslations("Engines");
  const locale = useLocale() as Locale;
  const engine = views[0]?.engine ?? "";
  const name = isEngineKey(engine) ? engineNames(engine) : (views[0]?.name ?? engine);
  const count = (known: BrandView["known"]) => views.filter((view) => view.known === known).length;
  // The worst case first: an answer that takes it for another business is the one to act on (as the wrong facts page)
  const known: BrandView["known"] = count("confuses") > 0 ? "confuses" : count("knows") > 0 ? "knows" : "unknown";
  const cases = (["confuses", "unknown", "knows"] as const).filter((each) => count(each) > 0);
  const statements = byTopic(statementsOf(views, locale)).flatMap((group) => group.statements);
  const toAct = ACT_ORDER.flatMap((check) => statements.filter((statement) => statement.check === check));
  const matching = statements.filter((statement) => statement.check === "confirmed");
  // Numbered as the list at the section's top: an assistant that left a question unanswered keeps the same numbers
  const questions = brandQuestions(report, report.brandView ?? views);
  const numberOf = (question: string) => questions.findIndex((asked) => asked.text === question) + 1;
  const answered = views.filter((view) => view.text?.trim());
  const { brand, competitors } = report.project;

  return (
    <div data-assistant={engine} className="flex flex-col gap-2.5 rounded-[3px] border border-foreground/15 p-3.5 sm:p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-x-4 gap-y-1 print:break-after-avoid">
        <p className="flex flex-wrap items-baseline gap-x-3 gap-y-0.5">
          <span className="text-[0.9375rem] font-semibold">{name}</span>
          {cases.length > 1 ? (
            // Its answers differ: every case counted, the worst first (6 Dec 2026: the worst alone hid the rest)
            <span className="text-sm">
              <span className="text-muted-foreground">{t("statusOf", { total: views.length })} </span>
              {cases.map((each, index) => (
                <span key={each} className={cn("font-semibold", KNOWN_TONE[each])}>
                  {index > 0 && <span className="font-normal text-muted-foreground"> · </span>}
                  {t(`statusPart.${each}`, { count: count(each) })}
                </span>
              ))}
            </span>
          ) : (
            <span className={cn("text-sm font-semibold", KNOWN_TONE[known])}>{t(`status.${known}`, { count: count(known), total: views.length })}</span>
          )}
        </p>
        {statements.length > 0 && <CheckCounts statements={statements} />}
      </div>
      {statements.length === 0 ? (
        <p className="text-sm text-pretty text-muted-foreground">{t("saidNothing")}</p>
      ) : toAct.length === 0 ? (
        <p className="text-sm font-medium text-pretty text-positive">{t("allMatch")}</p>
      ) : (
        <StatementTable statements={toAct} numberOf={numberOf} />
      )}
      {/* What matches the website, folded: no action, and on paper its count says it */}
      {matching.length > 0 && (
        <Fold label={t("matchesShow", { count: matching.length })} hideLabel={t("matchesHide")} buttonClassName="px-0">
          <div className="hidden pb-2 group-data-[open=true]/fold:block print:block">
            <p className="hidden pb-1.5 text-xs font-semibold print:block">{t("matchesPaper", { count: matching.length })}</p>
            <StatementTable statements={matching} numberOf={numberOf} />
          </div>
        </Fold>
      )}
      {/* Its answers word for word, on the screen only: the statements above are what the report reads from them */}
      {answered.length > 0 && (
        <Fold label={t("answersShow", { count: answered.length })} hideLabel={t("answersHide")} buttonClassName="px-0">
          <div className="hidden flex-col gap-3 pt-1 pb-2 group-data-[open=true]/fold:flex print:hidden">
            {answered.map((view, index) => {
              const number = numberOf(view.question);
              return (
                <div key={`${view.question}-${index}`} className="flex flex-col gap-1.5">
                  <p className="text-sm font-medium text-pretty">
                    {number > 0 && <span className="mr-1.5 text-muted-foreground tabular-nums">{number}.</span>}
                    {textIn(view.question, locale, report.translations)}
                  </p>
                  <Quote lang={view.language}>
                    <AnswerMarkdown answer={{ text: view.text ?? "" }} brands={[brand, ...competitors]} youId={brand.id} />
                  </Quote>
                </div>
              );
            })}
          </div>
        </Fold>
      )}
    </div>
  );
}

/** How statements stand against the website, counted: differs, not on it, matches. `overall`: every assistant's. */
function CheckCounts({ statements, overall = false }: { statements: Statement[]; overall?: boolean }) {
  const t = useTranslations("Report.assistants");
  const counts = { contradicted: 0, unverified: 0, confirmed: 0 };
  for (const statement of statements) counts[statement.check] += 1;
  const parts = (["contradicted", "unverified", "confirmed"] as const).map((check) => {
    const mark = CHECK_MARK[check];
    return (
      // A count above 0 stands out: "not on the website" is what to act on, though its mark in a row is quiet grey
      <span key={check} className={cn("inline-flex items-center gap-1 whitespace-nowrap", counts[check] === 0 ? "text-muted-foreground" : check === "unverified" ? "font-medium text-foreground" : mark.color)}>
        <mark.icon aria-hidden className="size-3.5 shrink-0" weight="bold" />
        {t(`checks.${check}`)}: <span className="font-semibold tabular-nums">{counts[check]}</span>
      </span>
    );
  });
  return (
    <p data-block={overall ? "brand-checks" : undefined} className={cn("flex flex-wrap items-center gap-x-3 gap-y-1", overall ? "text-sm" : "text-xs")}>
      {overall && <span className="font-semibold">{t("overall")}</span>}
      {parts}
    </p>
  );
}

/**
 * Statements in a table: what was said, its topic and the brand questions whose answers said it (by their numbers in the
 * section's list: 6 Dec 2026, the user wanted no information cut), and how it stands against the website.
 */
function StatementTable({ statements, numberOf }: { statements: Statement[]; numberOf: (question: string) => number }) {
  const t = useTranslations("Report.assistants");
  const locale = useLocale() as Locale;
  return (
    <ReportCard>
      <ReportTable
        head={
          <>
            <th className="w-[58%]">{t("columns.says")}</th>
            <th>{t("columns.check")}</th>
          </>
        }
      >
        {statements.map((statement, at) => {
          const mark = CHECK_MARK[statement.check];
          return (
            <tr key={at}>
              <td className="text-pretty">
                <span className="text-xs text-muted-foreground">{t(`topics.${statement.topic}`)} · </span>
                {statement.text[locale]}
                <QuestionNumbers numbers={statement.questions.map(numberOf).filter((number) => number > 0)} />
              </td>
              <td className="text-pretty">
                <span className={cn("inline-flex items-start gap-1.5 font-medium", mark.color)}>
                  <mark.icon aria-hidden className="mt-0.5 size-3.5 shrink-0" weight="bold" />
                  {t(`checks.${statement.check}`)}
                </span>
                {statement.check === "contradicted" && statement.correct && <span className="block text-muted-foreground">{t("website", { text: statement.correct[locale] })}</span>}
              </td>
            </tr>
          );
        })}
      </ReportTable>
    </ReportCard>
  );
}

/** "· question 3", "· questions 1, 4": where a statement came from. */
function QuestionNumbers({ numbers }: { numbers: number[] }) {
  const t = useTranslations("Report.assistants");
  if (numbers.length === 0) return null;
  const sorted = [...new Set(numbers)].sort((a, b) => a - b);
  return <span className="text-xs whitespace-nowrap text-muted-foreground"> · {t("fromQuestions", { count: sorted.length, numbers: sorted.join(", ") })}</span>;
}
