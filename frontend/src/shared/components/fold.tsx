"use client";

import { CaretDownIcon as ChevronDown } from "@phosphor-icons/react/dist/ssr/CaretDown";
import { useState } from "react";
import { cn } from "@/shared/helpers/utils";

/**
 * A table whose last rows are folded on the screen (29 Nov 2026: the report's sources listed 38 sites, most cited
 * once, over 3,000 pixels): the rows marked `FOLDED_ROW` (in constants: a server component can't read a value from
 * a client file) show when the line under the table is pressed. They are in the page all along, so the paper, a
 * screen reader's search and the tests have every row. Shared since 6 Dec 2026: the research block folds its findings too.
 */
export function Fold({ label, hideLabel, buttonClassName, children }: { label: string; hideLabel: string; /** The line's own spacing, inside a padded block. */ buttonClassName?: string; children: React.ReactNode }) {
  const [open, setOpen] = useState(false);
  return (
    <div className="group/fold" data-open={open}>
      {children}
      <button
        type="button"
        onClick={() => setOpen(!open)}
        aria-expanded={open}
        className={cn("flex w-full items-center gap-1.5 border-t px-4 py-2.5 text-left text-sm text-muted-foreground hover:text-foreground print:hidden", buttonClassName)}
      >
        {open ? hideLabel : label}
        <ChevronDown aria-hidden className={cn("size-3.5 transition-transform", open && "rotate-180")} />
      </button>
    </div>
  );
}
