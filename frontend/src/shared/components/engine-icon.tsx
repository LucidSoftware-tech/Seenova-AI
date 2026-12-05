import { ChatCenteredDotsIcon as SearchChat } from "@phosphor-icons/react/dist/ssr/ChatCenteredDots";
import { ListMagnifyingGlassIcon as ResultsPage } from "@phosphor-icons/react/dist/ssr/ListMagnifyingGlass";
import { RobotIcon as Bot } from "@phosphor-icons/react/dist/ssr/Robot";
import { SparkleIcon as Sparkles } from "@phosphor-icons/react/dist/ssr/Sparkle";
import type { EngineKey } from "@/shared/constants";
import { cn } from "@/shared/helpers/utils";

// Generic icons, not the companies' logos
const ICONS = { chatgpt: Bot, gemini: Sparkles, google_aio: ResultsPage, google_ai_mode: SearchChat } as const;

export function EngineIcon({ engine, className }: { engine: EngineKey; className?: string }) {
  const Icon = ICONS[engine];
  return <Icon aria-hidden className={cn("size-4 shrink-0", className)} />;
}
