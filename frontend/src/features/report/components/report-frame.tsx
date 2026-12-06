"use client";

import { ArrowsInSimpleIcon as Minimize2 } from "@phosphor-icons/react/dist/ssr/ArrowsInSimple";
import { ArrowsOutSimpleIcon as Maximize2 } from "@phosphor-icons/react/dist/ssr/ArrowsOutSimple";
import { useTranslations } from "next-intl";
import { useEffect, useRef, useState } from "react";
import { Hint } from "@/shared/components/hint";
import { Button } from "@/shared/components/ui/button";
import { cn } from "@/shared/helpers/utils";

/**
 * A report's page under its title bar (the user, 6 Dec 2026: "make the Top sticky and scroll only the body and add
 * full screen only report page"). The strip with the report's number, period and ways out stays in place, and only
 * the report under it scrolls, its contents beside it (from `lg`: on a phone the panel scrolls as before, where a
 * fixed top would take a third of the screen). "Full screen" lays the strip and the report over the whole window,
 * the sidebar and the title bar hidden, and asks the browser for its own full screen where it allows one (not an
 * iPhone's): the button or Esc leaves both. The report keeps its place in either view: it is the same element.
 */
export function ReportFrame({ strip, children }: { strip: React.ReactNode; children: React.ReactNode }) {
  const t = useTranslations("Reports.detail");
  const [full, setFull] = useState(false);
  // Whether this page asked the browser for its full screen, so that leaving one leaves both
  const asked = useRef(false);

  useEffect(() => {
    function changed() {
      if (!document.fullscreenElement && asked.current) {
        asked.current = false;
        setFull(false);
      }
    }
    document.addEventListener("fullscreenchange", changed);
    return () => {
      document.removeEventListener("fullscreenchange", changed);
      // Left by a link inside the report
      if (asked.current && document.fullscreenElement) void document.exitFullscreen().catch(() => {});
    };
  }, []);

  useEffect(() => {
    if (!full) return;
    // Without the browser's full screen (refused, or an iPhone) Esc leaves it too, unless it closes a window or a menu
    function key(event: KeyboardEvent) {
      if (event.key !== "Escape" || event.defaultPrevented || document.fullscreenElement) return;
      if (document.querySelector("[role=dialog],[role=menu],[role=listbox]")) return;
      setFull(false);
    }
    document.addEventListener("keydown", key);
    return () => document.removeEventListener("keydown", key);
  }, [full]);

  function enter() {
    setFull(true);
    if (document.fullscreenEnabled && !document.fullscreenElement) {
      asked.current = true;
      document.documentElement.requestFullscreen().catch(() => {
        asked.current = false;
      });
    }
  }

  function leave() {
    setFull(false);
    if (asked.current && document.fullscreenElement) {
      asked.current = false;
      void document.exitFullscreen().catch(() => {});
    }
  }

  return (
    // Under the menus, windows and hints (z-50, drawn outside the page), over the sidebar and the title bar
    <div className={full ? "fixed inset-0 z-40 flex flex-col bg-background" : "flex flex-1 flex-col lg:min-h-0"}>
      <div className="flex shrink-0 flex-wrap items-center gap-2 border-b bg-background px-4 py-2 sm:px-6">
        {strip}
        <Hint text={t(full ? "exitFullScreenHint" : "fullScreenHint")}>
          {(describedBy) => (
            <Button variant="outline" aria-describedby={describedBy} onClick={full ? leave : enter}>
              {full ? <Minimize2 aria-hidden data-icon="inline-start" /> : <Maximize2 aria-hidden data-icon="inline-start" />}
              <span className="max-sm:sr-only">{t(full ? "exitFullScreen" : "fullScreen")}</span>
            </Button>
          )}
        </Hint>
      </div>
      {/* The gray ground the paper lies on, and what scrolls. Its size is a container's: the contents' panel takes
          its height (cqh), the paper's tables its width. A section the contents jump to stops just under its top
          (under the title bar too where the panel scrolls, on a phone) */}
      <div
        className={cn(
          "flex-1 overscroll-contain bg-muted/60 p-3 sm:p-4",
          full
            ? "min-h-0 overflow-y-auto [container-type:size] [&_section]:scroll-mt-4"
            : "@container lg:min-h-0 lg:overflow-y-auto lg:[container-type:size] [&_section]:scroll-mt-16 lg:[&_section]:scroll-mt-4",
        )}
      >
        {children}
      </div>
    </div>
  );
}
