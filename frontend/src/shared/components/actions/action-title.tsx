import { useLocale, useMessages, useTranslations } from "next-intl";
import { topicIn, type Translations } from "@/shared/helpers/translations";
import type { Action, ActionKind, SourceType } from "@/shared/types/api";
import { IconPage, IconSiteFix, IconSources, IconWrongFacts } from "@/shared/components/own-icons";
import type { AppIcon } from "@/shared/types/icon";

export const ACTION_KIND_ICONS: Record<ActionKind, AppIcon> = {
  listing: IconSources,
  fact: IconWrongFacts,
  content: IconPage,
  technical: IconSiteFix,
};

/** A business can't "get listed" on its own or a competitor's site; those read as any other site. */
export const listingKind = (type: SourceType) => (type === "directory" || type === "news" || type === "social" ? type : "other");

/**
 * The action's title in the interface language: the backend sends what to do, the words are ours. A topic's name is
 * the project's own; the report passes its translations, so it reads in the reader's language (6 Dec 2026).
 */
export function useActionTitle(translations?: Translations | null) {
  const t = useTranslations("Actions.titles");
  const messages = useMessages();
  const locale = useLocale();
  const topic = (key: string) => topicIn(key, locale, messages.Topics as Record<string, string>, translations);
  return (action: Action): string => {
    switch (action.kind) {
      case "listing":
        // Google's Maps block is joined through a Google Business Profile, not a listing on a site (5 Dec 2026)
        if (action.domain === "maps.google.com") return t("googleProfile");
        return t(listingKind(action.sourceType), { domain: action.domain });
      case "fact":
        return t("fact");
      case "content":
        // A page the client added ("Add a page") is reworked, not written
        // A page for Google's AI Overview: its questions' overview names others and not the client (5 Dec 2026)
        if (action.engine === "google_aio" && action.url === null && action.pageType === null) return t("contentGoogle", { topic: topic(action.topic) });
        return t(action.url !== null || action.pageType !== null ? "rework" : "content", { topic: topic(action.topic) });
      case "technical":
        return t(action.check);
    }
  };
}

export function ActionTitle({ action, translations }: { action: Action; translations?: Translations | null }) {
  return useActionTitle(translations)(action);
}
