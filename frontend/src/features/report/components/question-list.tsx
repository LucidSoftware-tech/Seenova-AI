"use client";

import { CaretDownIcon as ChevronDown } from "@phosphor-icons/react/dist/ssr/CaretDown";
import { useTranslations } from "next-intl";
import { useEffect, useState } from "react";
import { FilterChips } from "@/shared/components/filter-chips";
import { PROMPT_LANGUAGES } from "@/shared/constants";
import { cn } from "@/shared/helpers/utils";
import { answerAnchor } from "../helpers/evidence";

/** One question of the report's questions and answers, drawn on the server: its head, and each answer's card. */
export interface QuestionItem {
  id: string;
  lang: string;
  /** No answer names the client. */
  missing: boolean;
  /** The count of answers naming the client, in the card's first column. */
  badge: React.ReactNode;
  /** The question and what its answers say, beside the count; its answers open under it. */
  head: React.ReactNode;
  /** "4 answers · 12 cited pages", on the line that opens them. */
  summary: string;
  answers: { id: string; label: string; node: React.ReactNode }[];
}

type Filter = "all" | "missing" | string;

/**
 * Every question with its answers, one card each (6 Dec 2026, the user: "all questions and answers under one"; asked,
 * "One section, a card each"): the filters and the opening are for the screen. A card opens on its answers, one tab
 * per assistant; a link to an answer ("Evidence: A3") opens its card on its tab. On paper every answer prints in full
 * under its question, as the evidence section did.
 */
export function QuestionList({ items }: { items: QuestionItem[] }) {
  const t = useTranslations("Prompts");
  const [filter, setFilter] = useState<Filter>("all");
  const matches = (id: Filter) => (item: QuestionItem) => (id === "all" ? true : id === "missing" ? item.missing : item.lang === id);
  // A chip per language the questions are in; one language alone needs none
  const spoken = PROMPT_LANGUAGES.filter((language) => items.some((item) => item.lang === language));
  const filters: { id: Filter; label: string }[] = [
    { id: "all", label: t("all") },
    { id: "missing", label: t("missing") },
    ...(spoken.length > 1
      ? spoken.map((language) => ({
          id: language,
          label: language.toUpperCase(),
        }))
      : []),
  ];

  return (
    <div className="flex flex-col gap-3">
      <div className="print:hidden">
        <FilterChips
          label={t("filterLabel")}
          value={filter}
          onChange={setFilter}
          options={filters.map(({ id, label }) => ({
            id,
            label,
            count: items.filter(matches(id)).length,
          }))}
        />
      </div>
      <ol className="flex flex-col gap-3">
        {items.map((item) => (
          // Hidden by the filter, not removed: a link to one of its answers still finds it
          <li key={item.id} className={cn(!matches(filter)(item) && "hidden")}>
            <QuestionCard item={item} />
          </li>
        ))}
      </ol>
    </div>
  );
}

function QuestionCard({ item }: { item: QuestionItem }) {
  const t = useTranslations("Report.questions");
  const [open, setOpen] = useState(false);
  const [tab, setTab] = useState(0);

  // A link to one of its answers (the findings' "Evidence: A3", the top finding's) opens the card on that answer
  useEffect(() => {
    function follow() {
      const target = decodeURIComponent(window.location.hash.slice(1));
      const index = item.answers.findIndex((answer) => answerAnchor(answer.id) === target);
      if (index < 0) return;
      setOpen(true);
      setTab(index);
      requestAnimationFrame(() => document.getElementById(target)?.scrollIntoView({ block: "start" }));
    }
    follow();
    window.addEventListener("hashchange", follow);
    return () => window.removeEventListener("hashchange", follow);
  }, [item.answers]);

  return (
    <div data-question={item.id} className="grid grid-cols-[auto_minmax(0,1fr)] gap-x-3 rounded-[3px] border border-foreground/15 bg-card p-3.5 sm:p-4">
      {item.badge}
      <div className="flex min-w-0 flex-col gap-2.5">
        {item.head}
        {item.answers.length > 0 && (
          <button
            type="button"
            aria-expanded={open}
            onClick={() => setOpen(!open)}
            className="inline-flex w-fit items-center gap-1.5 text-sm font-medium underline-offset-4 hover:underline print:hidden"
          >
            {open ? t("hide") : item.summary}
            <ChevronDown aria-hidden className={cn("size-3.5 transition-transform", open && "rotate-180")} />
          </button>
        )}
        <div className={cn("flex-col gap-3", open ? "flex" : "hidden", "print:flex")}>
          {item.answers.length > 1 && (
            <div role="tablist" aria-label={t("tabs")} className="inline-flex w-fit flex-wrap gap-0.5 rounded-md bg-muted p-0.5 print:hidden">
              {item.answers.map((answer, index) => (
                <button
                  key={answer.id}
                  type="button"
                  role="tab"
                  aria-selected={tab === index}
                  onClick={() => setTab(index)}
                  className={cn(
                    "rounded-[5px] px-2.5 py-1 text-sm font-medium transition-colors",
                    tab === index ? "bg-background text-foreground shadow-xs" : "text-muted-foreground hover:text-foreground",
                  )}
                >
                  {answer.label}
                </button>
              ))}
            </div>
          )}
          {item.answers.map((answer, index) => (
            <div key={answer.id} role="tabpanel" className={cn(index === tab ? "block" : "hidden", "print:block")}>
              {answer.node}
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
