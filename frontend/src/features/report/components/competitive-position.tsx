import { CaretDownIcon as ChevronDown } from "@phosphor-icons/react/dist/ssr/CaretDown";
import { useLocale, useTimeZone, useTranslations } from "next-intl";
import { ENGINES, isEngineKey, TIME_ZONE } from "@/shared/constants";
import { formatShortDate } from "@/shared/helpers/dates";
import { seriesBrands } from "@/shared/helpers/scores";
import { cn } from "@/shared/helpers/utils";
import type { Report, Tone, WaveBrand, WaveMetrics, WaveResponse } from "@/shared/types/api";
import { useCountWords } from "@/shared/hooks/use-count-words";
import { BlockTitle, PercentBar, ReportCard, ReportTable, Share } from "./report-parts";
import { ReportTrend } from "./report-trend";
import { sectionNumber } from "../constants";

/** The untracked businesses listed beside the tracked brands; the rest are folded under the table. */
const OTHERS_SHOWN = 8;
/** At most this many, when the names after the eighth are named as often as it (ties are not cut in two). */
const OTHERS_MAX = 12;
/** A row of several businesses, or one not tracked: its bar in gray, as no brand's color is its own. */
const NEUTRAL = "var(--rival-strong)";

/** One business in the list: a tracked brand (its id) or a name the answers used (its spelling). */
interface Entry {
  key: string;
  name: string;
  named: number;
  tracked: boolean;
  own: boolean;
}

/**
 * Where the client stands among every business AI named (report spec §4.4, rule 7; the user's choice of 29 Nov 2026,
 * "One list of all named", after the conclusion called the most named tracked brand the leader at 2 of 15 answers
 * while a name not tracked was in 7): every tracked brand, 0 too, and the names the answers used most, marked
 * "unverified", in one list, the most named first; businesses named equally often share a row (spec §6.3: ties
 * grouped). No rank number: the list goes on under the table, and a place among names not shown would mislead.
 * Each tracked brand's tone and place are said once under it, when they are the same for every brand, and its
 * share of voice once the brands are mentioned often enough. Their visibility over the checks follows from the
 * second check.
 */
export function CompetitivePosition({ report, metrics, wave }: { report: Report; metrics: WaveMetrics; /** The check's data object: the businesses named that aren't tracked. */ wave: WaveResponse }) {
  const t = useTranslations("Report.competitors");
  const engineNames = useTranslations("Engines");
  const locale = useLocale();
  const timeZone = useTimeZone() ?? TIME_ZONE;
  const words = useCountWords();
  const brands = seriesBrands(report.project);
  const colors = new Map(brands.map((brand) => [brand.id, brand.color]));
  const compared = report.history.length > 1;
  const askedOtherWays = report.history.some((point, index) => index > 0 && Boolean(point.asked) && Boolean(report.history[index - 1].asked) && point.asked !== report.history[index - 1].asked);
  const askedList = report.history
    .map(
      (point) =>
        `${formatShortDate(point.collectedAt, locale, timeZone)}: ${Object.entries(point.engines ?? {})
          // In the order the report names the assistants everywhere
          .sort(([a], [b]) => (ENGINE_KEYS.indexOf(a) + 1 || 99) - (ENGINE_KEYS.indexOf(b) + 1 || 99))
          .map(([engine, count]) => `${isEngineKey(engine) ? engineNames(engine) : engine} ${count}`)
          .join(", ")}`,
    )
    .join("; ");
  const { providers } = wave.metrics;
  const answers = providers.answers;

  const others = providers.rows.filter((row) => !row.tracked);
  let cut = Math.min(OTHERS_SHOWN, others.length);
  while (cut < others.length && cut < OTHERS_MAX && others[cut].answers > 1 && others[cut].answers === others[cut - 1].answers) cut += 1;
  const rest = others.slice(cut);
  // The most named first; at equal counts the client, then the tracked brands in the project's order, then the names
  const entries: Entry[] = [
    ...metrics.brands.rows.map((row) => ({ key: row.id, name: row.name, named: row.named, tracked: true, own: row.own })),
    ...others.slice(0, cut).map((row) => ({ key: row.key, name: row.name, named: row.answers, tracked: false, own: false })),
  ].sort((a, b) => b.named - a.named || Number(b.own) - Number(a.own) || Number(b.tracked) - Number(a.tracked));
  const yours = metrics.brands.rows.find((row) => row.own)?.named ?? 0;
  // Businesses named equally often share a row; the client keeps a row of its own, first among them
  const rows: Entry[][] = [];
  for (const entry of entries) {
    const last = rows.at(-1);
    if (last && last[0].named === entry.named && !last[0].own && !entry.own) last.push(entry);
    else rows.push([entry]);
  }

  return (
    <div className="flex flex-col gap-3.5">
      <ReportCard className="@container print:break-inside-avoid">
        <ReportTable
          head={
            <>
              <th scope="col">{t("business")}</th>
              <th scope="col" className="w-24 @xl:w-48">
                {t("named")}
              </th>
            </>
          }
        >
          {rows.map((row, rowIndex) => {
            const [first] = row;
            const color = row.length === 1 && first.tracked ? colors.get(first.key) : NEUTRAL;
            return (
              <tr key={row.map((entry) => entry.key).join(" ")} className={cn("align-top", first.own && "bg-you-soft/40")}>
                <th scope="row" className="text-left font-normal">
                  <ul className="flex flex-wrap gap-x-4 gap-y-1">
                    {row.map((entry) => (
                      <li key={entry.key} className="flex min-w-0 items-baseline gap-2">
                        {entry.tracked ? (
                          <span aria-hidden className="size-2.5 shrink-0 translate-y-px rounded-[3px]" style={{ background: colors.get(entry.key) }} />
                        ) : (
                          <span aria-hidden className="size-2.5 shrink-0 translate-y-px rounded-[3px] border border-dashed border-muted-foreground" />
                        )}
                        {/* The name and its tag as one line of text, so on a phone the tag wraps after the name, not the name */}
                        <span className="min-w-0">
                          <span
                            className={entry.own ? "font-semibold" : "font-medium"}
                            {...(entry.tracked ? { "data-metric": `brand.${entry.key}.mentions`, "data-k": entry.named, "data-n": answers, "data-tie": rowIndex } : {})}
                          >
                            {entry.name}
                          </span>
                          {entry.own && <span className="text-muted-foreground"> · {t("you")}</span>}
                          {!entry.tracked && <span className="text-xs whitespace-nowrap text-muted-foreground"> {t("unverified")}</span>}
                          {/* Each business with its count for a screen reader; the row's count is drawn once */}
                          {row.length > 1 && <span className="sr-only"> {words.fraction(entry.named, answers)}</span>}
                        </span>
                      </li>
                    ))}
                  </ul>
                </th>
                <td>
                  <span className="flex items-center gap-2.5" aria-hidden={row.length > 1 || undefined}>
                    <PercentBar value={answers > 0 ? (first.named / answers) * 100 : 0} color={color} className="hidden w-24 shrink-0 @xl:block" />
                    <span className={cn("font-bold tabular-nums", first.own ? "text-you" : first.named > yours ? "text-worse" : "text-foreground")}>{words.fraction(first.named, answers)}</span>
                  </span>
                </td>
              </tr>
            );
          })}
        </ReportTable>
        {rest.length > 0 && <RestOfNames rest={rest} answers={answers} />}
      </ReportCard>

      <TrackedNotes metrics={metrics} />
      <p className="-mt-1.5 text-xs text-pretty text-muted-foreground">{t("countNote", { answers })}</p>

      {compared && (
        <div className="flex flex-col gap-2 print:break-inside-avoid">
          <BlockTitle>{t("chart")}</BlockTitle>
          <ReportCard className="p-4">
            <ReportTrend history={report.history} brands={brands} label={t("chartLabel", { brands: brands.length, count: report.history.length })} youLabel={t("you")} />
          </ReportCard>
          {/* Checks asked another way are each their own whole: the chart says so, and how each was asked (6 Dec 2026) */}
          {askedOtherWays && <p className="text-xs text-pretty text-muted-foreground">{t("chartAsked", { checks: askedList, section: sectionNumber("changes") })}</p>}
        </div>
      )}
    </div>
  );
}

/** The assistants' keys in the report's order. */
const ENGINE_KEYS: string[] = ENGINES.map((engine) => engine.key);

/** The names past the list, folded on the screen with their counts; on paper the line that says how many. */
function RestOfNames({ rest, answers }: { rest: WaveResponse["metrics"]["providers"]["rows"]; answers: number }) {
  const t = useTranslations("Report.competitors");
  const words = useCountWords();
  const counts = rest.map((row) => row.answers);
  const [least, most] = [Math.min(...counts), Math.max(...counts)];
  const label = least === most ? t("moreSame", { count: rest.length, named: most }) : t("moreRange", { count: rest.length, least, most });
  return (
    <details className="group border-t px-4 py-2.5 text-sm">
      <summary className="inline-flex cursor-pointer list-none items-center gap-1.5 text-muted-foreground hover:text-foreground print:cursor-auto [&::-webkit-details-marker]:hidden">
        {label}
        <ChevronDown aria-hidden className="size-3.5 transition-transform group-open:rotate-180 print:hidden" />
      </summary>
      <ul className="mt-2 grid gap-x-8 gap-y-1 sm:grid-cols-2 @3xl:grid-cols-3">
        {rest.map((row) => (
          <li key={row.key} className="flex items-baseline gap-2">
            <span className="min-w-0 flex-1 truncate">{row.name}</span>
            <span className="shrink-0 font-medium tabular-nums">{words.fraction(row.answers, answers)}</span>
          </li>
        ))}
      </ul>
    </details>
  );
}

/**
 * The tracked brands' tone, place in an answer and share of voice, each once: a sentence when it is the same for
 * every brand named (one tone in every mention, no numbered list anywhere), else each brand's own words. The
 * client's tone is always its own (N/A when it isn't named).
 */
function TrackedNotes({ metrics }: { metrics: WaveMetrics }) {
  const t = useTranslations("Report.competitors");
  const tones = useTranslations("Tone");
  const words = useCountWords();
  const { rows, share_of_voice: share, tone_summary_from: minimum } = metrics.brands;
  const client = rows.find((row) => row.own);
  const named = rows.filter((row) => row.tone.mentions > 0);
  const brandTone = (row: WaveBrand) => <span data-metric={`brand.${row.id}.sentiment`}>{words.tone(row)}</span>;

  // One tone in every mention of every brand named, none of them with enough mentions for a word of its own
  const toneKeys = new Set(named.flatMap((row) => Object.keys(row.tone.counts) as Tone[]));
  const sameTone = named.length > 1 && toneKeys.size === 1 && named.every((row) => row.tone.summary === null) ? [...toneKeys][0] : null;
  const ordered = rows.filter((row) => row.position.named > 0);
  const anyPlace = ordered.some((row) => row.position.median !== null);

  const list = (items: React.ReactNode[]) => items.flatMap((item, index) => (index === 0 ? [item] : ["; ", item]));
  const tone =
    named.length === 0
      ? [t("toneNobody")]
      : sameTone
        ? [
            ...(client && client.tone.mentions === 0 ? [<span key="you">{client.name} ({t("you")}): {brandTone(client)}; </span>] : []),
            t("toneSame", { tone: tones(sameTone).toLowerCase(), minimum }),
          ]
        : list(
            [...(client && client.tone.mentions === 0 ? [client] : []), ...named].map((row) => (
              <span key={row.id}>
                {row.name}
                {row.own && ` (${t("you")})`}: {brandTone(row)}
              </span>
            )),
          );
  const place =
    ordered.length === 0
      ? t("placeNobody")
      : !anyPlace
        ? t("placeNone")
        : [
            ...list(
              ordered
                .filter((row) => row.position.median !== null)
                .map((row) => (
                  <span key={row.id}>
                    {row.name}: <span data-metric={`brand.${row.id}.position`}>{words.position(row)}</span>
                  </span>
                )),
            ),
            ...(ordered.some((row) => row.position.median === null) ? [`; ${t("placeOthers")}`] : []),
          ];

  return (
    <dl className="flex flex-col gap-1 text-sm text-pretty print:break-inside-avoid">
      <div>
        <dt className="inline font-semibold">{t("tone")}: </dt>
        <dd className="inline">{tone}</dd>
      </div>
      <div>
        <dt className="inline font-semibold">{t("position")}: </dt>
        <dd className="inline">{place}</dd>
      </div>
      <div>
        <dt className="inline font-semibold">{t("shareOfVoice")}: </dt>
        <dd className="inline">
          {share.shown
            ? list(
                rows
                  .filter((row) => share.shares?.[row.id])
                  .map((row) => (
                    <span key={row.id}>
                      {row.name} <Share k={share.shares?.[row.id]?.k ?? 0} n={share.shares?.[row.id]?.n ?? 0} />
                    </span>
                  )),
              )
            : t("noShareOfVoice", { mentions: share.mentions, minimum: share.minimum })}
        </dd>
      </div>
    </dl>
  );
}
