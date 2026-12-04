import type { PropsWithChildren } from "react";
import { ChevronDown } from "lucide-react";

interface Props {
  id: string;
  title: string;
  description: string;
}

/** Native disclosure keeps optional detail keyboard accessible without hiding alerts. */
export function ResultDetails({ id, title, description, children }: PropsWithChildren<Props>) {
  return (
    <details id={id} className="group scroll-mt-28 overflow-hidden rounded-2xl border border-slate-200 bg-white shadow-sm">
      <summary className="flex min-h-20 cursor-pointer list-none items-center justify-between gap-4 px-5 py-4 transition hover:bg-slate-50 sm:px-6">
        <span className="min-w-0">
          <span className="block text-base font-semibold text-slate-950">{title}</span>
          <span className="mt-1 block text-sm leading-relaxed text-slate-600">{description}</span>
        </span>
        <ChevronDown aria-hidden="true" className="h-5 w-5 shrink-0 text-teal-700 transition-transform group-open:rotate-180" />
      </summary>
      <div className="border-t border-slate-100 px-5 py-6 sm:px-6">{children}</div>
    </details>
  );
}
