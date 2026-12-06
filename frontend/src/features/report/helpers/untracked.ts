import type { WaveMetrics, WaveOthers, WaveTop } from "@/shared/types/api";

/** How many answers the most named tracked competitor appears in (0 when none is named). */
export const mostTrackedRival = (metrics: WaveMetrics) => Math.max(0, ...metrics.brands.rows.filter((row) => !row.own).map((row) => row.named));

/**
 * The businesses AI named more often than every tracked brand, the client's included, none of them tracked (spec rule
 * 7: as the AI wrote them, unverified), the most named first; [] when a tracked brand is named as often as any. The
 * summary leads with them when there are any (6 Dec 2026, the user chose "Summary: the real story": the user's own
 * platform's summary ranked it against tracked competitors named in 2 of 40 answers while AI named others in up to 10).
 */
export function untrackedAhead(metrics: WaveMetrics, limit = 4) {
  const mostTracked = Math.max(0, ...metrics.brands.rows.map((row) => row.named));
  return metrics.providers.rows.filter((row) => !row.tracked && !row.own && row.answers > mostTracked).slice(0, limit);
}

/**
 * Who is named most among some answers, the tracked brands and the businesses not tracked together (6 Dec 2026, the
 * user's "Make it all true": section 4 said Google AI Mode "names nobody" where it named businesses not tracked in 10 of
 * its 10 answers): the top count, the tracked brands at it, the names not tracked at it and how many more share it, and
 * the tracked brands' own top when the others are named more often. Every count from the data object.
 */
export function mostNamed(top: WaveTop, others?: WaveOthers) {
  const othersValue = others?.value ?? 0;
  const value = Math.max(top.value, othersValue);
  const untracked = value > 0 && others && othersValue === value ? others.names : [];
  return {
    value,
    tracked: value > 0 && top.value === value ? top.ids : [],
    untracked,
    more: value > 0 && others && othersValue === value ? Math.max(0, others.tied - untracked.length) : 0,
    /** The tracked brands' top when businesses not tracked are named more often; null otherwise. */
    trackedBelow: top.value > 0 && top.value < value ? top : null,
  };
}
