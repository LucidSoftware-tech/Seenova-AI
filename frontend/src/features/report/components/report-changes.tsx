import { ArrowDownIcon as ArrowDown } from "@phosphor-icons/react/dist/ssr/ArrowDown";
import { ArrowUpIcon as ArrowUp } from "@phosphor-icons/react/dist/ssr/ArrowUp";
import { CheckCircleIcon as CircleCheck } from "@phosphor-icons/react/dist/ssr/CheckCircle";
import { MinusIcon as Minus } from "@phosphor-icons/react/dist/ssr/Minus";
import { PlusIcon as Plus } from "@phosphor-icons/react/dist/ssr/Plus";
import { WarningIcon as TriangleAlert } from "@phosphor-icons/react/dist/ssr/Warning";
import { useLocale, useTimeZone, useTranslations } from "next-intl";
import { ActionTitle } from "@/shared/components/actions/action-title";
import { isEngineKey, TIME_ZONE } from "@/shared/constants";
import { formatLongDate } from "@/shared/helpers/dates";
import { cn } from "@/shared/helpers/utils";
import { useCountWords } from "@/shared/hooks/use-count-words";
import type { Action, Report, WaveChange } from "@/shared/types/api";
import { ReportCard } from "./report-parts";
import type { AppIcon } from "@/shared/types/icon";
import { factIn } from "@/shared/helpers/facts";

/**
 * Which way a move goes: its share's, never its count's (6 Dec 2026, the audit: a check of 30 answers against one of 10
 * gave a competitor 9 of 30, then 5 of 10, its count down and its share up, and it read as falling, in green).
 */
const up = (row: { points: number | null }) => (row.points ?? 0) > 0;

/** Whether a change is good or bad news for the client; a site's move is neither by itself. */
type Tone = "good" | "bad" | "neutral";

const COLORS: Record<Tone, string> = { good: "text-better", bad: "text-worse", neutral: "text-muted-foreground" };

interface Item {
  key: string;
  /** The way it moved (the mark), and what that means for the client (its color). */
  icon: AppIcon;
  tone: Tone;
  text: React.ReactNode;
}

/**
 * What changed since the report before: the events behind the numbers, for the reader who wants to know why they moved.
 * Since 6 Dec 2026 (the user's "Make it all true") the brands and the sites are counted only on the answers both checks
 * share, the questions asked on the same assistant in both (`metrics.change`, from the data object), in counts, and a
 * move is told only when it is material (2 answers and 10 points, the digest's rule): the section compared the whole of
 * a check on two assistants (15 answers) with the whole of one on four (40), and told "You moved up from 6th to 4th
 * place" and "visibility down 8 points" from it. A line over the cards says what was compared. Then the wrong facts
 * found this week, and the actions done this week (their effect shows in the checks after).
 */
export function ReportChanges({ report, actions, change }: { report: Report; actions: Action[]; change?: WaveChange | null }) {
  const t = useTranslations("Report.changes");
  const engineNames = useTranslations("Engines");
  const locale = useLocale();
  const timeZone = useTimeZone() ?? TIME_ZONE;
  const words = useCountWords();
  const now = report.history.at(-1);
  const before = report.history.at(-2);
  if (!now || !before) return <p className="text-sm text-pretty text-muted-foreground">{t("first")}</p>;

  const engineList = (engines: Record<string, number>) => words.names(Object.entries(engines).map(([engine, count]) => `${isEngineKey(engine) ? engineNames(engine) : engine} ${count}`));
  const date = formatLongDate(change?.before.collected_at ?? before.collectedAt, locale, timeZone);
  const shared = change?.shared;
  const comparable = Boolean(change && shared && shared.answers > 0);
  // What was compared: the same way, the answers both share, or nothing
  const scope = !change
    ? t("unknown", { date })
    : !comparable
      ? t("unmatched", { date })
      : change.same_way && shared!.answers === change.now.answers && shared!.answers_before === change.before.answers
        ? t("sameWay", { date, answers: shared!.answers })
        : t("shared", {
            date,
            answers: shared!.answers,
            sharedList: engineList(shared!.engines),
            before: change.before.answers,
            beforeList: engineList(change.before.engines),
            now: change.now.answers,
            nowList: engineList(change.now.engines),
          });

  const of = shared?.answers ?? 0;
  const ofBefore = shared?.answers_before ?? 0;
  const client = change?.brands.find((row) => row.own);
  const brands: Item[] =
    change && comparable
      ? [
          ...(client
            ? [
                {
                  key: "you",
                  icon: client.material ? (up(client) ? ArrowUp : ArrowDown) : Minus,
                  tone: (client.material ? (up(client) ? "good" : "bad") : "neutral") as Tone,
                  text: t("you", { now: client.now, of, before: client.before, ofBefore }),
                },
              ]
            : []),
          ...change.brands
            .filter((row) => !row.own && row.material)
            .map(
              (row): Item => ({
                key: `moved-${row.id}`,
                icon: up(row) ? ArrowUp : ArrowDown,
                // A competitor gaining is bad news for the client
                tone: up(row) ? "bad" : "good",
                text: t(up(row) ? "competitorUp" : "competitorDown", { name: row.name, now: row.now, of, before: row.before, ofBefore }),
              }),
            ),
        ]
      : [];
  const rivalsMoved = brands.some((item) => item.key.startsWith("moved-"));

  const sites: Item[] =
    change && comparable
      ? change.sites.rows.map(
          (site): Item => ({
            key: `site-${site.domain}`,
            icon: site.before === 0 ? Plus : up(site) ? ArrowUp : ArrowDown,
            tone: "neutral",
            text: t(site.before === 0 ? "siteNew" : up(site) ? "siteUp" : "siteDown", { site: site.domain, now: site.now, of: change.sites.cited, before: site.before, ofBefore: change.sites.cited_before }),
          }),
        )
      : [];

  const since = Date.parse(before.collectedAt);
  const until = Date.parse(now.collectedAt);
  const facts: Item[] = report.wrongFacts
    .filter((fact) => Date.parse(fact.foundAt) > since)
    .map((fact): Item => ({ key: `fact-${fact.claim}`, icon: TriangleAlert, tone: "bad", text: t("factNew", { claim: factIn(fact, locale).claim }) }));
  const done: Item[] = actions
    .filter((action) => action.doneAt && Date.parse(action.doneAt) > since && Date.parse(action.doneAt) <= until)
    .map((action): Item => ({ key: `done-${action.id}`, icon: CircleCheck, tone: "good", text: <ActionTitle action={action} translations={report.translations} /> }));

  const material = change?.material ?? { answers: 2, points: 10 };
  const groups = [
    { key: "brands", items: brands, empty: comparable ? "" : t("notCompared"), note: comparable && !rivalsMoved ? t("brandsSteady", { answers: material.answers }) : undefined },
    { key: "sources", items: sites, empty: !comparable ? t("notCompared") : change?.sites.compared === false ? t("sitesNotCompared") : t("sitesNone", { answers: material.answers }) },
    { key: "facts", items: facts, empty: report.factsUnchecked ? t("factsUnchecked", { count: report.factsUnchecked }) : t(report.factsChecked === false ? "factsNotChecked" : "factsNone") },
    { key: "done", items: done, empty: t("doneNone"), note: done.length > 0 ? t("doneNote") : undefined },
  ] as const;

  return (
    <div className="flex flex-col gap-3">
      <p data-block="change-scope" className="text-sm text-pretty text-muted-foreground print:break-inside-avoid">
        {scope}
      </p>
      <div className="grid gap-3 sm:grid-cols-2 print:grid-cols-2">
        {groups.map(({ key, items, empty, ...rest }) => (
          <ReportCard key={key} className="flex flex-col gap-3 p-4 print:break-inside-avoid">
            <h3 className="text-sm font-semibold">{t(`groups.${key}`)}</h3>
            {items.length === 0 ? (
              empty && <p className="text-sm text-pretty text-muted-foreground">{empty}</p>
            ) : (
              <ul className="flex flex-col gap-2">
                {items.map(({ key, icon: Icon, tone, text }) => (
                  <li key={key} className="flex items-start gap-2.5 text-sm">
                    <Icon aria-hidden className={cn("mt-0.5 size-4 shrink-0", COLORS[tone])} />
                    <span className="min-w-0 text-pretty">{text}</span>
                  </li>
                ))}
              </ul>
            )}
            {"note" in rest && rest.note && <p className="text-xs text-pretty text-muted-foreground">{rest.note}</p>}
          </ReportCard>
        ))}
      </div>
      {comparable && <p className="text-xs text-pretty text-muted-foreground">{t("materialNote", { answers: material.answers, points: material.points })}</p>}
    </div>
  );
}
