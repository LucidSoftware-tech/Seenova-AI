import { shareOf } from "@/shared/hooks/use-count-words";
import type { HistoryPoint, Project, SourceHistoryPoint, WaveChange } from "@/shared/types/api";

/** What a week's row tells: the event, good or bad news for the client (or neither), and its numbers. */
export interface WeekEvent {
  kind:
    | "placeUp"
    | "placeDown"
    | "passedYou"
    | "youPassed"
    | "factsNew"
    | "done"
    | "visibilityUp"
    | "visibilityDown"
    | "competitorUp"
    | "siteNew"
    | "askedOther"
    | "youUp"
    | "youDown"
    | "rivalUp"
    | "rivalDown";
  tone: "good" | "bad" | "neutral";
  values: Record<string, string | number>;
}

/** A visibility change told as an event, in points, and a competitor's. */
const OWN_MOVE = 3;
const RIVAL_MOVE = 5;

const ranking = (point: HistoryPoint) => [...point.scores].sort((a, b) => b.visibility - a.visibility).map((score) => score.brandId);
const points = (point: HistoryPoint | undefined, id: string) => Math.round((point?.scores.find((score) => score.brandId === id)?.visibility ?? 0) * 100);

/**
 * What happened in the week up to a check, the most telling first: the client's place, who passed whom,
 * new wrong facts, actions done, a large move of its visibility or a competitor's, a site cited for the
 * first time. Each archive row tells the first one or two, so a week reads as a sentence.
 */
export function weekEvents(
  index: number,
  { project, history, sourceHistory, factDates, doneDates }: {
    project: Pick<Project, "brand" | "competitors">;
    history: HistoryPoint[];
    sourceHistory: SourceHistoryPoint[];
    factDates: string[];
    doneDates: string[];
  },
): WeekEvent[] {
  const now = history[index];
  const before = history[index - 1];
  if (!now || !before) return [];
  const { brand, competitors } = project;
  const names = new Map([brand, ...competitors].map((tracked) => [tracked.id, tracked.name]));
  const rankNow = ranking(now);
  const rankBefore = ranking(before);
  const placeNow = rankNow.indexOf(brand.id) + 1;
  const placeBefore = rankBefore.indexOf(brand.id) + 1;
  const since = Date.parse(before.collectedAt);
  const until = Date.parse(now.collectedAt);
  const inWeek = (date: string) => Date.parse(date) > since && Date.parse(date) <= until;
  const events: WeekEvent[] = [];
  // Two checks asked another way (other questions or assistants) are never compared as wholes: the row says so, and its
  // new wrong facts and actions done still count (6 Dec 2026: "You rose to 4th place" from a check on two assistants
  // against one on four)
  if (now.asked && before.asked && now.asked !== before.asked) {
    events.push(askedOther(now, before));
    const facts = factDates.filter(inWeek).length;
    if (facts > 0) events.push({ kind: "factsNew", tone: "bad", values: { count: facts } });
    const done = doneDates.filter(inWeek).length;
    if (done > 0) events.push({ kind: "done", tone: "good", values: { count: done } });
    return events;
  }

  if (placeNow < placeBefore) events.push({ kind: "placeUp", tone: "good", values: { now: placeNow } });
  if (placeNow > placeBefore) events.push({ kind: "placeDown", tone: "bad", values: { now: placeNow } });
  for (const id of rankNow) {
    if (id === brand.id) continue;
    const ahead = rankNow.indexOf(id) < placeNow - 1;
    const wasAhead = rankBefore.indexOf(id) < placeBefore - 1;
    if (ahead && !wasAhead) events.push({ kind: "passedYou", tone: "bad", values: { name: names.get(id) ?? "" } });
    if (!ahead && wasAhead) events.push({ kind: "youPassed", tone: "good", values: { name: names.get(id) ?? "" } });
  }
  const facts = factDates.filter(inWeek).length;
  if (facts > 0) events.push({ kind: "factsNew", tone: "bad", values: { count: facts } });
  const done = doneDates.filter(inWeek).length;
  if (done > 0) events.push({ kind: "done", tone: "good", values: { count: done } });
  const own = points(now, brand.id) - points(before, brand.id);
  if (own >= OWN_MOVE) events.push({ kind: "visibilityUp", tone: "good", values: { points: own } });
  if (own <= -OWN_MOVE) events.push({ kind: "visibilityDown", tone: "bad", values: { points: -own } });
  const rival = competitors
    .map((competitor) => ({ name: competitor.name, change: points(now, competitor.id) - points(before, competitor.id) }))
    .sort((a, b) => b.change - a.change)[0];
  if (rival && rival.change >= RIVAL_MOVE) events.push({ kind: "competitorUp", tone: "bad", values: { name: rival.name, points: rival.change } });
  // A site no earlier check cited
  const earlier = new Set(sourceHistory.slice(0, index).flatMap((point) => point.sources.map((source) => source.domain)));
  const fresh = sourceHistory[index]?.sources.find((source) => !earlier.has(source.domain));
  if (fresh && index > 0) events.push({ kind: "siteNew", tone: "neutral", values: { site: fresh.domain } });
  return events;
}

/** That a check was asked another way than the one before: its assistants and answers, and the check before's. */
function askedOther(now: Pick<HistoryPoint, "answers" | "engines">, before: Pick<HistoryPoint, "answers" | "engines">): WeekEvent {
  return {
    kind: "askedOther",
    tone: "neutral",
    values: { assistants: Object.keys(now.engines ?? {}).length, answers: now.answers, assistantsBefore: Object.keys(before.engines ?? {}).length, answersBefore: before.answers },
  };
}

/** A move's size in points, by the one rounding rule. */
const pointsMoved = (now: number, of: number, before: number, ofBefore: number) => Math.abs((shareOf(now, of) ?? 0) - (shareOf(before, ofBefore) ?? 0));

/**
 * The latest check's highlights, from its comparison with the check before over the answers both share (`metrics.change`,
 * 6 Dec 2026): that it was asked another way, the client's move and the competitors' when material, the new wrong facts,
 * the actions done, the sites cited for the first time on those answers. The most telling first.
 */
export function changeEvents(change: WaveChange, { now, before, factDates, doneDates }: { now: HistoryPoint; before: HistoryPoint; factDates: string[]; doneDates: string[] }): WeekEvent[] {
  const since = Date.parse(before.collectedAt);
  const until = Date.parse(now.collectedAt);
  const inWeek = (date: string) => Date.parse(date) > since && Date.parse(date) <= until;
  const { shared } = change;
  const events: WeekEvent[] = [];
  const same = change.same_way && shared.answers === change.now.answers && shared.answers_before === change.before.answers;
  if (!same) events.push(askedOther({ answers: change.now.answers, engines: change.now.engines }, { answers: change.before.answers, engines: change.before.engines }));
  const counts = { of: shared.answers, ofBefore: shared.answers_before };
  const client = change.brands.find((row) => row.own && row.material);
  if (client) events.push({ kind: client.now > client.before ? "youUp" : "youDown", tone: client.now > client.before ? "good" : "bad", values: { now: client.now, before: client.before, ...counts } });
  const facts = factDates.filter(inWeek).length;
  if (facts > 0) events.push({ kind: "factsNew", tone: "bad", values: { count: facts } });
  const done = doneDates.filter(inWeek).length;
  if (done > 0) events.push({ kind: "done", tone: "good", values: { count: done } });
  const rivals = change.brands
    .filter((row) => !row.own && row.material)
    .sort((a, b) => pointsMoved(b.now, shared.answers, b.before, shared.answers_before) - pointsMoved(a.now, shared.answers, a.before, shared.answers_before));
  for (const row of rivals) events.push({ kind: row.now > row.before ? "rivalUp" : "rivalDown", tone: row.now > row.before ? "bad" : "good", values: { name: row.name, now: row.now, before: row.before, ...counts } });
  for (const site of change.sites.rows.filter((row) => row.before === 0)) events.push({ kind: "siteNew", tone: "neutral", values: { site: site.domain } });
  return events;
}
