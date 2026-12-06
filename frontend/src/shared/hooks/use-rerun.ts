"use client";

import { useQuery } from "@tanstack/react-query";
import { api } from "@/shared/api/client";
import { queryKeys } from "@/shared/api/query-keys";

/** While a rerun is asked, how often its state is read again. */
const RUNNING_POLL_MS = 5000;
/** While a full check that came due waits, asks or is read, how often the bar asks the server what it is doing. */
const DUE_POLL_MS = 60_000;

/**
 * The project's newest rerun, whether one can start and how many are left, and its full checks' schedule (`RerunState`):
 * read again every few seconds while a rerun runs, every minute while a full check is under way (6 Dec 2026: the bar
 * says what the check is doing from the server, not from the browser's clock), and when the window comes back to focus.
 */
export function useRerun(projectId: string | undefined) {
  return useQuery({
    queryKey: queryKeys.rerun(projectId ?? ""),
    queryFn: () => api.getLatestRerun(projectId ?? ""),
    enabled: Boolean(projectId),
    refetchInterval: (query) => {
      const data = query.state.data;
      const status = data?.rerun?.status;
      if (status === "running" || status === "analyzing") return RUNNING_POLL_MS;
      const due = data?.schedule?.due?.state;
      return due === "waiting" || due === "collecting" || due === "reading" ? DUE_POLL_MS : false;
    },
  });
}
