import { useLocale, useTimeZone, useTranslations } from "next-intl";
import { Quote } from "@/shared/components/quote";
import { textIn } from "@/shared/helpers/translations";
import { ActionTitle } from "@/shared/components/actions/action-title";
import { Research, researchOrder, researchShown } from "@/shared/components/research";
import { TIME_ZONE } from "@/shared/constants";
import { formatLongDate } from "@/shared/helpers/dates";
import { cn } from "@/shared/helpers/utils";
import type { Action, Report, WaveMetrics, WaveResponse } from "@/shared/types/api";
import { FOLDED_BLOCK, sectionNumber } from "../constants";
import { answerNumbers } from "../helpers/evidence";
import { EvidenceLinks } from "./evidence";
import { Fold } from "./fold";
import { BlockTitle, ReportCard, ReportTable, Share } from "./report-parts";

const DOMAIN_TYPES = ["client_owned", "client_managed", "competitor_site", "directory", "media", "ugc", "telegram", "reference", "platform_docs", "unclassified"] as const;
const isDomainType = (type: string): type is (typeof DOMAIN_TYPES)[number] => DOMAIN_TYPES.some((known) => known === type);

const LINK = "text-muted-foreground underline-offset-4 hover:text-foreground hover:underline";

/**
 * Google's AI Overview, how to get into it (5 Dec 2026; the user's 30 Nov point 5, "SEO recommendations for AI
 * Overview", laid out as "Numbers, then actions"): where Google shows one, whom it names and what it cites, where the
 * client's site ranks among Google's results and whether Google's Maps block shows it, then what to change, why the
 * overview names others (the research on its own answers) and every question, folded. Every number comes from the
 * data object (`metrics.google_aio`), each beside its denominator; a finding opens its answers (A1…).
 */
export function GoogleOverview({ report, metrics, wave, actions }: { report: Report; metrics: WaveMetrics; wave: WaveResponse; actions: Action[] }) {
  const t = useTranslations("Report.google");
  const types = useTranslations("DomainTypes");
  const locale = useLocale();
  const timeZone = useTimeZone() ?? TIME_ZONE;
  const google = metrics.google_aio;
  if (!google) return <p className="text-sm text-pretty text-muted-foreground">{t("notAsked")}</p>;

  const numbers = answerNumbers(wave.wave);
  const prompts = new Map(wave.wave.prompts.map((prompt) => [prompt.id, prompt]));
  // The overview's lost questions that section 6 researches already, over every assistant (6 Dec 2026, the user's "fix
  // section 8": the same questions twice): named there by their numbers, not shown again
  const sixth = new Map(researchOrder(researchShown(report) ?? []).map((finding, index) => [finding.promptId, index + 1]));
  const inSix = new Set((researchShown(report, "google") ?? []).map((finding) => finding.promptId).filter((id) => sixth.has(id)));
  const above = [...inSix].map((id) => sixth.get(id) ?? 0).sort((a, b) => a - b);
  const { results } = google;
  const cited = new Set(google.sites.map((site) => site.domain));
  // The plan's actions that serve the overview: its Maps block, a site it cites, a page for its questions
  const plan = actions.filter(
    (action) =>
      action.status !== "declined" &&
      ((action.kind === "listing" && (action.domain === "maps.google.com" || cited.has(action.domain))) || (action.kind === "content" && action.engine === "google_aio")),
  );
  const nosnippet = (report.website?.changes ?? []).find((change) => change.code === "nosnippet");
  const rank = (value: number | null, past: number) => (value === null ? t("notInFirst", { count: past }) : `#${value}`);

  const figures: { key: "shown" | "namesYou" | "citesYou" | "pageOne" | "mapsYou"; k: number; n: number; evidence?: string[] }[] = [
    { key: "shown", k: google.overviews, n: google.searches },
    { key: "namesYou", k: google.names_you.k, n: google.names_you.n, evidence: google.names_you.answers },
    { key: "citesYou", k: google.cites_you.k, n: google.cites_you.n, evidence: google.cites_you.answers },
    ...(results ? [{ key: "pageOne" as const, k: results.page_one, n: results.questions }] : []),
    ...(results && results.maps_shown > 0 ? [{ key: "mapsYou" as const, k: results.maps_you, n: results.maps_shown }] : []),
  ];

  return (
    <div className="flex flex-col gap-5">
      <div className="flex flex-col gap-2 print:break-inside-avoid">
        <BlockTitle>{t("figuresTitle")}</BlockTitle>
        <ReportCard className="overflow-x-auto">
          <ReportTable
            head={
              <>
                <th>{t("columns.figure")}</th>
                <th className="text-right">{t("columns.count")}</th>
                <th>{t("columns.answers")}</th>
              </>
            }
          >
            {figures.map((figure) => (
              <tr key={figure.key} data-google={figure.key}>
                <th scope="row" className="text-left font-normal">
                  {t(`figures.${figure.key}`)}
                </th>
                <td className="text-right whitespace-nowrap">
                  <Share k={figure.k} n={figure.n} className="font-bold" />
                </td>
                <td className="text-xs">{figure.evidence && figure.evidence.length > 0 ? <EvidenceLinks ids={figure.evidence} numbers={numbers} /> : <span className="text-muted-foreground">—</span>}</td>
              </tr>
            ))}
          </ReportTable>
        </ReportCard>
        <p className="text-xs text-pretty text-muted-foreground">
          {results ? t(results.reasked ? "resultsReasked" : "resultsSame", { date: formatLongDate(results.collected_at, locale, timeZone) }) : t("noResults")}
        </p>
      </div>

      <div className="flex flex-col gap-2 print:break-inside-avoid">
        <BlockTitle>{t("namedTitle")}</BlockTitle>
        {google.named.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t("namedNone")}</p>
        ) : (
          <ReportCard className="overflow-x-auto">
            <ReportTable
              head={
                <>
                  <th>{t("columns.business")}</th>
                  <th className="text-right">{t("columns.overviews")}</th>
                </>
              }
            >
              {google.named.map((row) => (
                <tr key={row.key}>
                  <th scope="row" className={cn("text-left font-semibold", row.own && "text-you")}>
                    {row.name}
                    {row.own && <span className="font-normal text-muted-foreground"> ({t("you")})</span>}
                    {!row.tracked && <span className="ml-1.5 text-xs font-normal text-muted-foreground">{t("unverified")}</span>}
                  </th>
                  <td className="text-right whitespace-nowrap">
                    <Share k={row.answers} n={google.overviews} />
                  </td>
                </tr>
              ))}
            </ReportTable>
          </ReportCard>
        )}
      </div>

      <div className="flex flex-col gap-2 print:break-inside-avoid">
        <BlockTitle>{t("citesTitle")}</BlockTitle>
        {google.sites.length === 0 ? (
          <p className="text-sm text-muted-foreground">{t("citesNone")}</p>
        ) : (
          <ReportCard className="overflow-x-auto">
            <ReportTable
              head={
                <>
                  <th>{t("columns.site")}</th>
                  <th>{t("columns.type")}</th>
                  <th className="text-right">{t("columns.overviews")}</th>
                  <th>{t("columns.onIt")}</th>
                </>
              }
            >
              {google.sites.map((site) => (
                <tr key={site.domain}>
                  <th scope="row" className="text-left font-medium break-words">
                    {site.domain}
                  </th>
                  <td className="text-xs">{isDomainType(site.type) ? types(`names.${site.type}`) : site.type}</td>
                  <td className="text-right whitespace-nowrap">
                    <Share k={site.answers} n={google.overviews} />
                  </td>
                  <td className="text-xs">{site.own ? t("onIt.own") : site.route ? t("onIt.route") : t("onIt.none")}</td>
                </tr>
              ))}
            </ReportTable>
          </ReportCard>
        )}
        {google.cites_you.pages.length > 0 && (
          <p className="text-xs text-pretty break-words text-muted-foreground">
            {t("yourPages")} {google.cites_you.pages.map((page) => `${page.url.replace(/^https?:\/\/(www\.)?/, "")} (${page.answers})`).join(", ")}
          </p>
        )}
      </div>

      <div className="flex flex-col gap-2 print:break-inside-avoid">
        <BlockTitle>{t("changesTitle")}</BlockTitle>
        {plan.length === 0 && !nosnippet ? (
          <p className="text-sm text-pretty text-muted-foreground">{t("changesNone")}</p>
        ) : (
          <ol className="flex list-decimal flex-col gap-1.5 pl-5 text-sm text-pretty">
            {nosnippet && (
              <li>
                {t("nosnippet", { count: nosnippet.pages.length })}{" "}
                <a href="#website" className={LINK}>
                  {t("inSection", { number: sectionNumber("website") })}
                </a>
              </li>
            )}
            {plan.map((action) => (
              <li key={action.id} data-google-action={action.kind}>
                <span className="font-medium">
                  <ActionTitle action={action} translations={report.translations} />
                </span>
                {action.kind === "listing" && action.maps ? `: ${t("mapsWhy", { missing: action.maps.missing, shown: action.maps.shown })}` : null}
                {action.kind === "listing" && !action.maps ? `: ${t("siteWhy", { k: google.sites.find((site) => site.domain === action.domain)?.answers ?? 0, n: google.overviews })}` : null}
                {action.kind === "content" ? `: ${t("pageWhy", { count: action.promptIds.length })}` : null}{" "}
                <a href="#actions" className={LINK}>
                  {t("inSection", { number: sectionNumber("actions") })}
                </a>
              </li>
            ))}
          </ol>
        )}
      </div>

      <div className="flex flex-col gap-2">
        <BlockTitle>{t("researchTitle")}</BlockTitle>
        {above.length > 0 && (
          <p data-block="google-research-above" className="text-sm text-pretty">
            {t.rich("researchAbove", {
              count: above.length,
              numbers: above.join(", "),
              section: sectionNumber("research"),
              link: (chunks) => (
                <a href="#research" className={LINK}>
                  {chunks}
                </a>
              ),
            })}
          </p>
        )}
        <Research report={report} scope="google" skip={inSix} />
      </div>

      <Fold label={t("questionsShow", { count: google.questions.length })} hideLabel={t("questionsHide")}>
        <div className={FOLDED_BLOCK}>
        <ReportCard className="overflow-x-auto">
          <ReportTable
            head={
              <>
                <th>{t("columns.question")}</th>
                <th>{t("columns.overview")}</th>
                <th className="text-right">{t("columns.rank")}</th>
                <th>{t("columns.cites")}</th>
                <th>{t("columns.maps")}</th>
              </>
            }
          >
            {google.questions.map((row) => {
              const prompt = prompts.get(row.prompt_id);
              return (
                <tr key={row.prompt_id} data-google-question={row.prompt_id}>
                  <th scope="row" className="min-w-48 text-left font-normal">
                    {prompt && <QuestionCell text={prompt.text} lang={prompt.lang} shown={textIn(prompt.text, locale, report.translations)} />}
                  </th>
                  <td className="min-w-32 text-xs">
                    {!row.overview ? t("overview.none") : row.names_you ? t("overview.namesYou") : row.named.length > 0 ? t("overview.names", { names: row.named.join(", ") }) : t("overview.nobody")}
                    {row.answers.length > 0 && (
                      <>
                        {" "}
                        <EvidenceLinks ids={row.answers} numbers={numbers} />
                      </>
                    )}
                  </td>
                  <td className="text-right whitespace-nowrap tabular-nums">{results ? rank(row.rank, results.depth) : "—"}</td>
                  <td className="min-w-36 text-xs break-words">
                    {row.cited.length > 0 ? (
                      <ul>
                        {row.cited.map((site) => (
                          <li key={site.domain}>
                            {site.domain}
                            {site.rank !== null && <span className="text-muted-foreground tabular-nums"> #{site.rank}</span>}
                          </li>
                        ))}
                      </ul>
                    ) : (
                      "—"
                    )}
                  </td>
                  <td className="min-w-32 text-xs">
                    {row.maps === null ? "—" : row.maps.length === 0 ? t("maps.none") : `${row.maps.join(", ")} · ${row.maps_you ? t("maps.you") : t("maps.notYou")}`}
                  </td>
                </tr>
              );
            })}
          </ReportTable>
        </ReportCard>
        {results && <p className="mt-2 text-xs text-pretty text-muted-foreground">{t("rankNote", { depth: results.depth })}</p>}
        </div>
      </Fold>
    </div>
  );
}

/** A question in the reader's language, its original set apart under it; as asked, with its language, untranslated. */
function QuestionCell({ text, lang, shown }: { text: string; lang: string; shown: string }) {
  if (shown === text)
    return (
      <>
        <span className="mr-1.5 align-[1px] text-[0.65rem] font-semibold text-muted-foreground uppercase">{lang}</span>
        {text}
      </>
    );
  return (
    <span className="flex flex-col gap-1">
      <span>{shown}</span>
      <Quote lang={lang} line placeholder={false}>
        {text}
      </Quote>
    </span>
  );
}
