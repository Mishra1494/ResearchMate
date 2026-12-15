import { BookOpenCheck } from "lucide-react";

import { APP_NAME } from "@/lib/constants/app";

interface BrandMarkProps {
  showTagline?: boolean;
}

export function BrandMark({ showTagline = false }: BrandMarkProps) {
  return (
    <div className="inline-flex items-center gap-2.5">
      <span className="flex h-9 w-9 items-center justify-center rounded-xl bg-slate-900 text-white shadow-sm dark:bg-sky-500 dark:text-slate-950">
        <BookOpenCheck className="h-5 w-5" aria-hidden="true" />
      </span>
      <div className="flex flex-col">
        <span className="text-base font-semibold tracking-tight text-slate-900 dark:text-slate-100">
          {APP_NAME}
        </span>
        {showTagline ? (
          <span className="text-xs text-slate-500 dark:text-slate-400">
            Evidence-backed AI research assistant
          </span>
        ) : null}
      </div>
    </div>
  );
}
