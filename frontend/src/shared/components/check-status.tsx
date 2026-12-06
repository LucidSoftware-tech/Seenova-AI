"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowClockwiseIcon as Rerun } from "@phosphor-icons/react/dist/ssr/ArrowClockwise";
import { CalendarCheckIcon as Calendar } from "@phosphor-icons/react/dist/ssr/CalendarCheck";
import { CheckCircleIcon as CheckCircle } from "@phosphor-icons/react/dist/ssr/CheckCircle";
import { CircleNotchIcon as Spinner } from "@phosphor-icons/react/dist/ssr/CircleNotch";
import { HourglassIcon as Hourglass } from "@phosphor-icons/react/dist/ssr/Hourglass";
import { WarningCircleIcon as WarningCircle } from "@phosphor-icons/react/dist/ssr/WarningCircle";
import { useLocale, useTimeZone, useTranslations } from "next-intl";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { Hint } from "@/shared/components/hint";
import { Modal } from "@/shared/components/modal";
import { Button, buttonVariants } from "@/shared/components/ui/button";
import { Link } from "@/i18n/navigation";
import { ApiError, api } from "@/shared/api/client";
import { queryKeys } from "@/shared/api/query-keys";
import { ENGINES, TIME_ZONE, type EngineKey } from "@/shared/constants";
import { trialDaysLeft } from "@/shared/helpers/billing";
import { formatShortDate, formatWeekdayDate } from "@/shared/helpers/dates";
import { isTracked } from "@/shared/helpers/prompts";
import { cn } from "@/shared/helpers/utils";
import { useCurrentProject } from "@/shared/hooks/use-current-project";
import { useRerun } from "@/shared/hooks/use-rerun";
import type { DueCheck, Project, RerunState } from "@/shared/types/api";

/**
 * In the bar of every page of a project (the user, 30 Nov 2026: "rerun or time for next run is not showing up"): when the
 * timer checks it next, or that a trial is checked once with the way to the plans; and the rerun, up to ten questions
 * asked again now. Since 6 Dec 2026 (the review of the next check's timer, the user's "Fix the timer" and "3 a week"): the
 * countdown follows the server's clock, and once the check's time comes the bar says what the server says the check is
 * doing (waiting, asking, reading, its report ready, delayed) instead of "starting" by the browser's clock; it shows on a
 * phone too, shorter; and Pro's reruns left this week stand on the button. Nothing outside a project.
 */
export function CheckStatus() {
  const project = useCurrentProject();
  if (!project) return null;
  return <ProjectCheckStatus project={project} />;
}

/** What a screen reader hears once when the check that came due changes state: never the minutes or the counts. */
const LIVE = { waiting: "due.waiting", collecting: "due.collectingLive", reading: "due.reading", ready: "due.ready", delayed: "due.delayed" } as const satisfies Record<DueCheck["state"], string>;

function ProjectCheckStatus({ project }: { project: Project }) {
  const t = useTranslations("Rerun");
  const locale = useLocale();
  const timeZone = useTimeZone() ?? TIME_ZONE;
  const router = useRouter();
  const { data: state, dataUpdatedAt, refetch } = useRerun(project.id);
  const [open, setOpen] = useState(false);
  const running = state?.rerun?.status === "running" || state?.rerun?.status === "analyzing";
  // The server's clock against the browser's, from when its answer came: the countdown follows the server's (the
  // browser's when a backend from before 6 Dec 2026 sends no time)
  const served = state?.serverTime ? Date.parse(state.serverTime) : Number.NaN;
  const skew = Number.isFinite(served) ? served - dataUpdatedAt : 0;
  const schedule = state?.schedule;
  const nextAt = schedule ? schedule.nextAt : (project.nextCheckAt ?? null);
  const due = schedule?.due ?? null;
  const askAgain = useCallback(() => void refetch(), [refetch]);
  const allowance = !running && state?.allowance?.period === "week" ? state.allowance : null;

  // A check seen finishing here: the page is read again, so its numbers are the new report's
  const seen = useRef(due?.state);
  useEffect(() => {
    if (due?.state === "ready" && (seen.current === "waiting" || seen.current === "collecting" || seen.current === "reading")) router.refresh();
    seen.current = due?.state;
  }, [due?.state, router]);

  const status = project.billing.status;
  // Not checked again by itself: why, with the way to the plans (the user, 2 Dec 2026: a trial shows its days left)
  const idle =
    status === "trial"
      ? { label: t("trialLeft", { days: trialDaysLeft(project.billing) }), short: t("short.trial", { days: trialDaysLeft(project.billing) }), hint: t("trialHint") }
      : status === "trial_ended"
        ? { label: t("trialEnded"), short: t("short.trialEnded"), hint: t("trialHint") }
        : status === "unpaid" || status === "canceled"
          ? { label: t("paused"), short: t("short.paused"), hint: t("pausedHint") }
          : { label: t("checkedOnce"), short: t("short.checkedOnce"), hint: t("checkedOnceHint") };

  return (
    <div className="flex items-center gap-2">
      {due ? (
        <DueStatus project={project} due={due} nextAt={nextAt} />
      ) : nextAt ? (
        <Hint text={t("nextCheckHint", { date: formatWeekdayDate(nextAt, locale, timeZone) })}>
          <span className="flex items-center gap-1.5 text-sm text-muted-foreground tabular-nums">
            <Calendar aria-hidden className="size-4 shrink-0" />
            <NextCheckIn at={nextAt} skew={skew} onDue={askAgain} />
          </span>
        </Hint>
      ) : (
        <Hint text={idle.hint}>
          {(describedBy) => (
            <Link aria-describedby={describedBy} href={`/projects/${project.id}/settings/plan`} className="flex items-center gap-1.5 rounded-md px-1 text-sm text-muted-foreground hover:text-foreground">
              <Calendar aria-hidden className="size-4 shrink-0" />
              <Narrow short={idle.short} long={idle.label} />
            </Link>
          )}
        </Hint>
      )}
      {/* Said once when the check changes state, the countdown and its counts never */}
      <span role="status" className="sr-only">
        {due ? t(LIVE[due.state]) : ""}
      </span>
      {/* Navy, the brand's color, apart from the workspace's black buttons (the user's choice, 2 Dec 2026) */}
      <Button variant="brand" size="sm" onClick={() => setOpen(true)} disabled={!state}>
        {running ? <Spinner aria-hidden className="animate-spin" data-icon="inline-start" /> : <Rerun aria-hidden data-icon="inline-start" />}
        {running && state?.rerun ? t("running", { answered: state.rerun.answered, total: state.rerun.total }) : t("button")}
        {/* Pro's reruns left this week (6 Dec 2026) */}
        {allowance && (
          <>
            <span aria-hidden className="rounded-full bg-white/20 px-1.5 text-xs leading-5 tabular-nums">
              {allowance.left}/{allowance.limit}
            </span>
            <span className="sr-only">{t("leftSr", { left: allowance.left, limit: allowance.limit })}</span>
          </>
        )}
      </Button>
      {open && state && <RerunDialog project={project} state={state} onClose={() => setOpen(false)} />}
    </div>
  );
}

/** A phone's short words and a wider screen's long ones. */
function Narrow({ short, long }: { short: React.ReactNode; long: React.ReactNode }) {
  return (
    <>
      <span className="md:hidden">{short}</span>
      <span className="hidden md:inline">{long}</span>
    </>
  );
}

/**
 * The full check that came due, as the server says (`RerunState.schedule.due`): waiting for the timer, asking with its
 * answers in, reading, its report ready (a link to it), or delayed. Each with what it means on hover or a tap.
 */
function DueStatus({ project, due, nextAt }: { project: Project; due: DueCheck; nextAt: string | null }) {
  const t = useTranslations("Rerun.due");
  const locale = useLocale();
  const timeZone = useTimeZone() ?? TIME_ZONE;
  const date = due.dueAt ? formatWeekdayDate(due.dueAt, locale, timeZone) : "";
  const next = nextAt ? formatWeekdayDate(nextAt, locale, timeZone) : "";
  const answered = due.answered ?? 0;
  const total = due.total ?? 0;
  const view = (() => {
    switch (due.state) {
      case "waiting":
        return { Icon: Hourglass, spin: false, tone: "text-muted-foreground", short: t("waitingShort"), long: t("waiting"), hint: t("waitingHint", { date }) };
      case "collecting":
        return { Icon: Spinner, spin: true, tone: "text-foreground", short: t("collectingShort", { answered, total }), long: t("collecting", { answered, total }), hint: t("collectingHint", { answered, total }) };
      case "reading":
        return { Icon: Spinner, spin: true, tone: "text-foreground", short: t("readingShort"), long: t("reading"), hint: t("readingHint") };
      case "ready":
        return { Icon: CheckCircle, spin: false, tone: "text-positive", short: t("readyShort"), long: t("ready"), hint: t("readyHint", { next }) };
      case "delayed":
        return { Icon: WarningCircle, spin: false, tone: "text-progress", short: t("delayedShort"), long: t("delayed"), hint: t("delayedHint", { date }) };
    }
  })();
  const body = (
    <>
      <view.Icon aria-hidden className={cn("size-4 shrink-0", view.spin && "animate-spin motion-reduce:animate-none")} />
      <Narrow short={view.short} long={view.long} />
    </>
  );
  if (due.state === "ready" && due.runId) {
    return (
      <Hint text={view.hint}>
        {(describedBy) => (
          <Link aria-describedby={describedBy} href={`/projects/${project.id}/reports/${due.runId}`} className={cn("flex items-center gap-1.5 rounded-md px-1 text-sm font-medium hover:underline", view.tone)}>
            {body}
          </Link>
        )}
      </Hint>
    );
  }
  return (
    <Hint text={view.hint}>
      <span className={cn("flex items-center gap-1.5 text-sm tabular-nums", view.tone)}>{body}</span>
    </Hint>
  );
}

function RerunDialog({ project, state, onClose }: { project: Project; state: RerunState; onClose: () => void }) {
  const t = useTranslations("Rerun");
  const tEngines = useTranslations("Engines");
  const locale = useLocale();
  const timeZone = useTimeZone() ?? TIME_ZONE;
  const queryClient = useQueryClient();
  const router = useRouter();
  const [chosen, setChosen] = useState<string[]>([]);
  const prompts = useQuery({ queryKey: queryKeys.prompts(project.id), queryFn: () => api.getPrompts(project.id), enabled: state.canStart });
  const start = useMutation({
    mutationFn: () => api.startRerun(project.id, chosen),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: queryKeys.rerun(project.id) });
      onClose();
      // The Overview's card shows it running
      router.refresh();
    },
    // Refused (another member started one, the week's are used): the bar and this window read the state again
    onError: () => queryClient.invalidateQueries({ queryKey: queryKeys.rerun(project.id) }),
  });
  const failed = start.error instanceof ApiError ? start.error.message : start.error ? "generic" : null;
  const allowance = state.allowance;
  const reset = allowance ? formatWeekdayDate(allowance.resetsAt, locale, timeZone) : "";
  const tracked = (prompts.data ?? []).filter(isTracked);
  const toggle = (id: string) => setChosen((current) => (current.includes(id) ? current.filter((one) => one !== id) : current.length < state.max ? [...current, id] : current));
  const assistants = (state.rerun?.engines.length ? state.rerun.engines : ENGINES.filter((engine) => engine.live).map((engine) => engine.key))
    .map((key) => (ENGINES.some((engine) => engine.key === key) ? tEngines(key as EngineKey) : key))
    .join(", ");

  if (!state.canStart) {
    const plan = state.reason === "plan";
    // Why not now: one is running (one at a time), or the period's are used (Pro's week, or the day)
    const blocked =
      state.reason === "running" && state.rerun
        ? t("runningNow", { answered: state.rerun.answered, total: state.rerun.total })
        : state.reason === "used_up" && allowance
          ? allowance.period === "week"
            ? t("usedWeek", { limit: allowance.limit, date: reset })
            : t("usedToday", { date: reset })
          : t("unavailable");
    return (
      <Modal
        open
        onOpenChange={(next) => !next && onClose()}
        closeButton
        title={plan ? t("planTitle") : t("title")}
        description={plan ? t("planText", { max: state.max }) : blocked}
        footer={
          plan ? (
            <Link href={`/projects/${project.id}/settings/plan`} className={buttonVariants()} onClick={onClose}>
              {t("plans")}
            </Link>
          ) : (
            <Button variant="outline" onClick={onClose}>
              {t("close")}
            </Button>
          )
        }
      />
    );
  }

  return (
    <Modal
      open
      onOpenChange={(next) => !next && onClose()}
      closeButton
      title={t("title")}
      description={t("description", { max: state.max, engines: assistants })}
      footer={
        <>
          {failed && <p className="mr-auto text-sm text-destructive">{t(failed === "rerun_used_up" || failed === "rerun_running" || failed === "rerun_plan" ? `errors.${failed}` : "errors.generic")}</p>}
          <Button variant="outline" onClick={onClose}>
            {t("cancel")}
          </Button>
          <Button onClick={() => start.mutate()} disabled={chosen.length === 0 || start.isPending}>
            {start.isPending && <Spinner aria-hidden className="animate-spin" data-icon="inline-start" />}
            {t("start", { count: chosen.length })}
          </Button>
        </>
      }
    >
      <div className="flex flex-col gap-2">
        {/* How many are left, and that this one uses one (6 Dec 2026: Pro three a week) */}
        {allowance && (
          <p className="text-sm text-pretty text-muted-foreground">
            {allowance.period === "week" ? t("allowanceWeek", { left: allowance.left, limit: allowance.limit, date: reset }) : t("allowanceDay")}
          </p>
        )}
        <p className="text-sm font-medium" aria-live="polite">
          {t("chosen", { count: chosen.length, max: state.max })}
        </p>
        {prompts.isPending ? (
          <div className="skeleton h-40 rounded-lg" />
        ) : (
          <ul className="flex max-h-[46svh] flex-col divide-y overflow-y-auto rounded-lg border">
            {tracked.map((prompt) => {
              const on = chosen.includes(prompt.id);
              const full = !on && chosen.length >= state.max;
              return (
                <li key={prompt.id}>
                  <label className={cn("flex cursor-pointer items-start gap-3 px-3 py-2.5 text-sm", full && "cursor-not-allowed opacity-50")}>
                    <input type="checkbox" checked={on} disabled={full} onChange={() => toggle(prompt.id)} className="mt-0.5 size-4 shrink-0 accent-foreground" />
                    <span className="min-w-0 flex-1 text-pretty">{prompt.text}</span>
                    <span className="shrink-0 font-mono text-xs text-muted-foreground uppercase">{prompt.language}</span>
                  </label>
                </li>
              );
            })}
          </ul>
        )}
      </div>
    </Modal>
  );
}

const MINUTE = 60_000;
const subscribeMinutes = (tick: () => void) => {
  const timer = setInterval(tick, MINUTE);
  return () => clearInterval(timer);
};
const currentMinute = () => Math.floor(Date.now() / MINUTE);

/** Once the countdown reaches zero, how often the server is asked again until it says the check came due. */
const DUE_RETRY_MS = 30_000;

/**
 * The time left until the next check, to the minute (the user, 2 Dec 2026: "instead of Checked once there must be time
 * left for the next run"), on the server's clock (`skew`, 6 Dec 2026). Counted in the browser only: the server's render
 * and the first one in the browser show the date, so the two never differ. At zero it says the check is due and asks
 * the server (`onDue`) what it is doing, never that it is starting.
 */
function NextCheckIn({ at, skew, onDue }: { at: string; skew: number; onDue: () => void }) {
  const t = useTranslations("Rerun");
  const locale = useLocale();
  const timeZone = useTimeZone() ?? TIME_ZONE;
  const minute = useSyncExternalStore(subscribeMinutes, currentMinute, () => null);
  const left = minute === null ? null : Math.ceil((Date.parse(at) - (minute * MINUTE + skew)) / MINUTE);
  const due = left !== null && left <= 0;
  useEffect(() => {
    if (!due) return;
    onDue();
    const timer = setInterval(onDue, DUE_RETRY_MS);
    return () => clearInterval(timer);
  }, [due, onDue]);
  if (left === null) return <Narrow short={formatShortDate(at, locale, timeZone)} long={t("nextCheck", { date: formatWeekdayDate(at, locale, timeZone) })} />;
  if (due) return <Narrow short={t("due.checkingShort")} long={t("due.checking")} />;
  const days = Math.floor(left / 1440);
  const hours = Math.floor((left % 1440) / 60);
  const minutes = left % 60;
  return days > 0 ? (
    <Narrow short={t("short.inDays", { days, hours })} long={t("nextInDays", { days, hours })} />
  ) : hours > 0 ? (
    <Narrow short={t("short.inHours", { hours, minutes })} long={t("nextInHours", { hours, minutes })} />
  ) : (
    <Narrow short={t("short.inMinutes", { minutes })} long={t("nextInMinutes", { minutes })} />
  );
}
