import { CheckCircleIcon as Stated } from "@phosphor-icons/react/dist/ssr/CheckCircle";
import { WarningCircleIcon as Missing } from "@phosphor-icons/react/dist/ssr/WarningCircle";
import { useLocale, useTranslations } from "next-intl";
import { Quote } from "@/shared/components/quote";
import { isEngineKey } from "@/shared/constants";
import { pathOf } from "@/shared/helpers/domain";
import { languageOf, textIn, type Translations } from "@/shared/helpers/translations";
import { cn } from "@/shared/helpers/utils";
import type { Report, WebsiteAudit as Audit, WebsiteChange, WebsiteCriterion, WebsitePage } from "@/shared/types/api";

/** Pages listed before the rest are folded (on paper, the rest are named by their count). */
const PAGES_SHOWN = 12;
/** A change's pages written out before "and N more". */
const CHANGE_PAGES = 3;

const IMPACT_CLASS = {
  high: "bg-worse/10 text-worse ring-worse/30",
  medium: "bg-progress/10 text-progress ring-progress/40",
  low: "bg-muted text-muted-foreground ring-border",
} as const;

/** The pages in the order a reader needs them: those AI cites, the home page, the pages with the facts, the rest. */
const FACT_PATH = /price|narx|цен|стоим|tarif|тариф|about|haqida|contact|контакт|aloqa|program|программ|dastur|услуг|xizmat|service|delivery|dostavka|доставк|faq/i;
export function pageOrder(audit: Audit): WebsitePage[] {
  const rank = (page: WebsitePage) => (page.cited ? 0 : page.url === audit.home ? 1 : FACT_PATH.test(pathOf(page.url)) ? 2 : 3);
  return [...audit.pages].sort((a, b) => rank(a) - rank(b) || (b.cited ?? 0) - (a.cited ?? 0));
}

/**
 * The client's website as AI's crawlers read it (the user, 2 Dec 2026, point 9: "what AI models in search are seeing in
 * websites, how it is actually recommending their website, what is the important criteria for recommending, what pages
 * are important, what can be overall improved"; asked, they chose "Criteria + every page"): the site's facts, what AI
 * looks for in the field with whether the client's pages say it, the pages AI reads, and what to change, most effect
 * first. From `backend/app/website.py`, kept on the check. `look`: "paper" in the report (square, ruled), "app" on the
 * Your website page.
 */
export function WebsiteAudit({ report, look = "paper" }: { report: Report; look?: "paper" | "app" }) {
  const t = useTranslations("Website");
  const audit = report.website;
  if (!audit) return <p className="text-sm text-pretty text-muted-foreground">{t("notYet")}</p>;
  const frame = look === "paper" ? "border border-foreground/15 bg-card" : "rounded-xl bg-card ring-1 ring-foreground/10";

  return (
    <div className="@container flex flex-col gap-6">
      <SiteFacts audit={audit} frame={frame} />
      <Block title={t("criteria.title")} text={t("criteria.text")} tour="criteria">
        <Criteria audit={audit} frame={frame} translations={report.translations} />
      </Block>
      <Block title={t("changes.title")} text={t("changes.text")} tour="changes">
        <Changes audit={audit} frame={frame} />
      </Block>
      <Block title={t("pages.title")} text={t("pages.text")} tour="pages">
        <Pages audit={audit} frame={frame} look={look} />
      </Block>
      <p className="text-xs text-pretty text-muted-foreground">{t("automated")}</p>
    </div>
  );
}

function Block({ title, text, tour, children }: { title: string; text: string; tour: string; children: React.ReactNode }) {
  return (
    <section data-tour={tour} className="flex flex-col gap-2.5">
      <div className="flex flex-col gap-0.5">
        <h3 className="text-base font-semibold text-balance">{title}</h3>
        <p className="text-sm text-pretty text-muted-foreground">{text}</p>
      </div>
      {children}
    </section>
  );
}

/** Four counts and the site's switches: what a crawler could read, at a glance. */
function SiteFacts({ audit, frame }: { audit: Audit; frame: string }) {
  const t = useTranslations("Website.facts");
  const read = audit.pages.filter((page) => page.status > 0 && page.status < 400);
  const readable = read.filter((page) => !page.issues.includes("thin")).length;
  const cited = audit.pages.filter((page) => (page.cited ?? 0) > 0).length;
  const problems = audit.pages.filter((page) => page.issues.length > 0).length;
  const languages = Object.entries(
    read.reduce<Record<string, number>>((counted, page) => (page.lang ? { ...counted, [page.lang]: (counted[page.lang] ?? 0) + 1 } : counted), {}),
  ).sort((a, b) => b[1] - a[1]);
  const tiles = [
    { key: "pages", value: audit.pages.length, tone: "text-foreground" },
    { key: "readable", value: readable, tone: readable === read.length ? "text-better" : "text-worse" },
    { key: "cited", value: cited, tone: cited > 0 ? "text-you" : "text-muted-foreground" },
    { key: "problems", value: problems, tone: problems > 0 ? "text-worse" : "text-better" },
  ] as const;
  const chip = (good: boolean, label: string) => (
    <span className={cn("inline-flex items-center gap-1 rounded-[3px] px-1.5 py-0.5 text-xs font-medium ring-1 ring-inset", good ? "bg-better/10 text-better ring-better/30" : "bg-worse/10 text-worse ring-worse/30")}>
      {good ? <Stated aria-hidden className="size-3.5" /> : <Missing aria-hidden className="size-3.5" />}
      {label}
    </span>
  );

  return (
    <div className="flex flex-col gap-2.5">
      <dl className={cn("grid grid-cols-2 divide-foreground/10 @lg:grid-cols-4 @lg:divide-x", frame)}>
        {tiles.map(({ key, value, tone }) => (
          <div key={key} className="flex flex-col gap-0.5 px-4 py-3">
            <dt className="text-xs text-muted-foreground">{t(key)}</dt>
            <dd className={cn("text-2xl font-bold tabular-nums", tone)}>{value}</dd>
          </div>
        ))}
      </dl>
      <p className="flex flex-wrap items-center gap-1.5">
        {chip(!audit.botsBlocked, t(audit.botsBlocked ? "botsBlocked" : "botsAllowed"))}
        {chip(audit.sitemap > 0, audit.sitemap > 0 ? t("sitemap", { count: audit.sitemap }) : t("noSitemap"))}
        {chip(audit.llmsTxt, t(audit.llmsTxt ? "llms" : "noLlms"))}
        {languages.length > 0 && (
          <span className="text-xs text-muted-foreground">
            {t("languages")}: {languages.map(([language, count]) => `${language.toUpperCase()} ${count}`).join(" · ")}
          </span>
        )}
      </p>
    </div>
  );
}

function Criteria({ audit, frame, translations }: { audit: Audit; frame: string; translations?: Translations | null }) {
  const t = useTranslations("Website.criteria");
  if (audit.criteriaStatus !== "done") return <p className="text-sm text-pretty text-muted-foreground">{t(audit.criteriaStatus)}</p>;
  if (audit.criteria.length === 0) return <p className="text-sm text-pretty text-muted-foreground">{t("none")}</p>;
  const stated = audit.criteria.filter((criterion) => criterion.client?.status === "stated").length;
  return (
    <div className="flex flex-col gap-2.5">
      <p className="text-sm font-medium text-pretty">
        {t("summary", { total: audit.criteria.length, stated })}
      </p>
      <ol className={cn("flex flex-col divide-y divide-foreground/10", frame)}>
        {[...audit.criteria]
          .map((criterion, index) => ({ criterion, index }))
          .sort((a, b) => b.criterion.answers - a.criterion.answers)
          .map(({ criterion, index }) => (
            <li key={index} className="print:break-inside-avoid">
              <CriterionRow criterion={criterion} translations={translations} />
            </li>
          ))}
      </ol>
    </div>
  );
}

/** One reason AI gives, with an answer's words and the client's page's, each set apart in its language (6 Dec 2026). */
function CriterionRow({ criterion, translations }: { criterion: WebsiteCriterion; translations?: Translations | null }) {
  const t = useTranslations("Website.criteria");
  const engines = useTranslations("Engines");
  const locale = useLocale() as "uz" | "ru" | "en";
  const client = criterion.client;
  const stated = client?.status === "stated";
  const engine = isEngineKey(criterion.answer.engine) ? engines(criterion.answer.engine) : criterion.answer.engine;
  return (
    <div className="flex gap-3 px-4 py-3.5">
      {stated ? <Stated aria-hidden className="mt-0.5 size-5 shrink-0 text-better" /> : <Missing aria-hidden className="mt-0.5 size-5 shrink-0 text-worse" />}
      <div className="flex min-w-0 flex-1 flex-col gap-1.5">
        <p className="flex flex-wrap items-baseline justify-between gap-x-3 gap-y-0.5">
          <span className="text-[0.9375rem] font-semibold text-pretty">{criterion.name[locale]}</span>
          <span className="shrink-0 text-sm font-bold text-you tabular-nums">{t("inAnswers", { count: criterion.answers })}</span>
        </p>
        <p className="text-sm text-pretty text-muted-foreground">{criterion.why[locale]}</p>
        {criterion.businesses.length > 0 && (
          <p className="text-sm text-pretty">
            <span className="text-muted-foreground">{t("namedFor")}: </span>
            <span className="font-medium">{criterion.businesses.join(", ")}</span>
          </p>
        )}
        <div className="flex flex-col gap-1 text-sm">
          <Quote lang={languageOf(criterion.quote)}>
            <span data-verbatim>{criterion.quote}</span>
          </Quote>
          <span className="text-xs text-pretty text-muted-foreground">{t("quoteFrom", { engine, question: textIn(criterion.answer.question, locale, translations) })}</span>
        </div>
        <div className={cn("flex flex-col gap-1 rounded-md px-3 py-2 text-sm", stated ? "bg-better/10" : "bg-worse/10")}>
          <p className={cn("font-semibold", stated ? "text-better" : "text-worse")}>
            {t("yourSite")}: {t(client?.status ?? "missing")}
            {client?.status === "stated" && (
              <>
                {" · "}
                <PageLink url={client.url} className="font-medium" />
              </>
            )}
          </p>
          {client?.status === "stated" && (
            <Quote lang={languageOf(client.quote)} className="bg-background/70">
              <span data-verbatim>{client.quote}</span>
            </Quote>
          )}
          {client?.status === "missing" && client.fix && <FixText fix={client.fix} page={client.page} />}
        </div>
      </div>
    </div>
  );
}

/** The section to add, with where, and the reminder that its blanks are the client's own facts. */
function FixText({ fix, page }: { fix: string; page: string | null }) {
  const t = useTranslations("Website.criteria");
  return (
    <div className="flex flex-col gap-1">
      <p className="text-xs font-semibold text-foreground">
        {t("toAdd")} {page ? t("onPage", { page: pathOf(page) || "/" }) : t("newPage")}
      </p>
      <Quote lang={languageOf(fix)} className="border border-dashed border-foreground/25 bg-card text-foreground">
        {fix}
      </Quote>
      {fix.includes("[") && <p className="text-xs text-muted-foreground">{t("blanks")}</p>}
    </div>
  );
}

function PageLink({ url, className }: { url: string; className?: string }) {
  return (
    <a href={url} target="_blank" rel="noopener noreferrer" className={cn("break-all underline-offset-4 hover:underline", className)}>
      {pathOf(url) || "/"}
    </a>
  );
}

function Changes({ audit, frame }: { audit: Audit; frame: string }) {
  const t = useTranslations("Website.changes");
  if (audit.changes.length === 0) return <p className="text-sm text-pretty text-muted-foreground">{t("none")}</p>;
  return (
    <ol className={cn("flex flex-col divide-y divide-foreground/10", frame)}>
      {audit.changes.map((change, index) => (
        <li key={`${change.code}-${change.criterion ?? index}`} className="flex gap-3 px-4 py-3.5 print:break-inside-avoid">
          <span aria-hidden className="mt-px flex size-6 shrink-0 items-center justify-center rounded-full bg-foreground text-xs font-semibold text-background tabular-nums">
            {index + 1}
          </span>
          <ChangeBody audit={audit} change={change} />
        </li>
      ))}
    </ol>
  );
}

function ChangeBody({ audit, change }: { audit: Audit; change: WebsiteChange }) {
  const t = useTranslations("Website.changes");
  const locale = useLocale() as "uz" | "ru" | "en";
  const criterion = change.criterion !== undefined ? audit.criteria[change.criterion] : undefined;
  const words = { criterion: criterion?.name[locale] ?? "", answers: criterion?.answers ?? 0 };
  const shown = change.pages.slice(0, CHANGE_PAGES);
  const fix = criterion?.client?.status === "missing" ? criterion.client : null;
  return (
    <div className="flex min-w-0 flex-1 flex-col gap-1.5">
      <p className="flex flex-wrap items-center gap-1.5">
        <span className={cn("rounded-[3px] px-1.5 py-0.5 text-xs font-semibold ring-1 ring-inset", IMPACT_CLASS[change.impact])}>{t(`impact.${change.impact}`)}</span>
        <span className="rounded-[3px] bg-muted px-1.5 py-0.5 text-xs font-medium text-muted-foreground ring-1 ring-border ring-inset">{t(`kind.${change.kind}`)}</span>
      </p>
      <p className="text-[0.9375rem] font-semibold text-pretty">{t(`items.${change.code}.title`, words)}</p>
      <p className="text-sm text-pretty text-muted-foreground">{t(`items.${change.code}.text`, words)}</p>
      {fix?.fix && <FixText fix={fix.fix} page={fix.page} />}
      {/* A section to add says its page already */}
      {shown.length > 0 && !fix?.fix && (
        <p className="text-sm text-pretty">
          <span className="text-muted-foreground">{t("pages")} </span>
          {shown.map((url, index) => (
            <span key={url}>
              {index > 0 && ", "}
              <PageLink url={url} />
            </span>
          ))}
          {change.pages.length > CHANGE_PAGES && <span className="text-muted-foreground"> {t("more", { count: change.pages.length - CHANGE_PAGES })}</span>}
        </p>
      )}
    </div>
  );
}

function Pages({ audit, frame, look }: { audit: Audit; frame: string; look: "paper" | "app" }) {
  const t = useTranslations("Website.pages");
  const ordered = pageOrder(audit);
  const first = ordered.slice(0, PAGES_SHOWN);
  const rest = ordered.slice(PAGES_SHOWN);
  return (
    <div className={cn("flex flex-col", frame)}>
      <PageRows pages={first} head />
      {rest.length > 0 &&
        (look === "app" ? (
          <details className="group border-t border-foreground/10">
            <summary className="cursor-pointer px-4 py-2.5 text-sm font-medium text-muted-foreground hover:text-foreground">{t("more", { count: rest.length })}</summary>
            <PageRows pages={rest} />
          </details>
        ) : (
          <>
            <details className="group border-t border-foreground/10 print:hidden">
              <summary className="cursor-pointer px-4 py-2.5 text-sm font-medium text-muted-foreground hover:text-foreground">{t("more", { count: rest.length })}</summary>
              <PageRows pages={rest} />
            </details>
            <p className="hidden border-t border-foreground/10 px-4 py-2 text-xs text-muted-foreground print:block">{t("printMore", { count: rest.length })}</p>
          </>
        ))}
    </div>
  );
}

function PageRows({ pages, head = false }: { pages: WebsitePage[]; head?: boolean }) {
  const t = useTranslations("Website.pages");
  const issues = useTranslations("Website.issues");
  return (
    <table className="w-full table-fixed text-sm">
      {head && (
        <thead className="text-left text-xs text-muted-foreground">
          <tr className="border-b border-foreground/10">
            <th scope="col" className="px-4 py-2 font-medium">
              {t("page")}
            </th>
            <th scope="col" className="hidden w-20 px-2 py-2 font-medium @lg:table-cell">
              {t("language")}
            </th>
            <th scope="col" className="hidden w-16 px-2 py-2 text-right font-medium @lg:table-cell">
              {t("words")}
            </th>
            <th scope="col" className="w-20 px-2 py-2 text-right font-medium">
              {t("cited")}
            </th>
            <th scope="col" className="hidden w-[38%] px-4 py-2 font-medium @2xl:table-cell">
              {t("problems")}
            </th>
          </tr>
        </thead>
      )}
      <tbody className="divide-y divide-foreground/10">
        {pages.map((page) => (
          <tr key={page.url} className="align-top print:break-inside-avoid">
            <td className="px-4 py-2.5">
              <PageLink url={page.url} className="font-medium" />
              {page.title && <span className="block truncate text-xs text-muted-foreground">{page.title}</span>}
              {/* Under the page on a narrow sheet, where the column is left out */}
              <span className="mt-1 flex flex-wrap gap-1 @2xl:hidden">
                <Issues page={page} label={(issue) => issues(issue)} ok={t("ok")} />
              </span>
            </td>
            <td className="hidden px-2 py-2.5 text-xs uppercase @lg:table-cell">{page.lang || "—"}</td>
            <td className={cn("hidden px-2 py-2.5 text-right tabular-nums @lg:table-cell", (page.words ?? 0) < 60 && "font-semibold text-worse")}>{page.status > 0 && page.status < 400 ? page.words ?? 0 : "—"}</td>
            <td className={cn("px-2 py-2.5 text-right font-semibold tabular-nums", page.cited ? "text-you" : "text-muted-foreground")}>{page.cited ?? 0}</td>
            <td className="hidden px-4 py-2.5 @2xl:table-cell">
              <span className="flex flex-wrap gap-1">
                <Issues page={page} label={(issue) => issues(issue)} ok={t("ok")} />
              </span>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

function Issues({ page, label, ok }: { page: WebsitePage; label: (issue: WebsitePage["issues"][number]) => string; ok: string }) {
  if (page.issues.length === 0) return <span className="text-xs font-medium text-better">{ok}</span>;
  return (
    <>
      {page.issues.map((issue) => (
        <span
          key={issue}
          className={cn(
            "rounded-[3px] px-1.5 py-0.5 text-xs font-medium ring-1 ring-inset",
            issue === "unreachable" || issue === "noindex" || issue === "thin" ? "bg-worse/10 text-worse ring-worse/30" : "bg-progress/10 text-progress ring-progress/40",
          )}
        >
          {label(issue)}
        </span>
      ))}
    </>
  );
}
