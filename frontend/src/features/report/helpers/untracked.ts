import type { WaveMetrics } from "@/shared/types/api";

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
