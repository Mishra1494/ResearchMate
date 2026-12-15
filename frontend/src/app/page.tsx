import {
  FileText,
  GitCompare,
  Layers,
  Search,
  ShieldCheck,
  Sparkles,
} from "lucide-react";

import { BrandMark } from "@/components/common/BrandMark";
import { APP_NAME, APP_TAGLINE } from "@/lib/constants/app";

const CAPABILITIES = [
  {
    icon: FileText,
    title: "Shared Paper Library",
    description:
      "Organize academic PDFs inside collaborative workspaces with versioned document tracking.",
  },
  {
    icon: Search,
    title: "Hybrid RAG & Citations",
    description:
      "Ask cross-paper questions grounded in retrieved passages with page-level evidence links.",
  },
  {
    icon: GitCompare,
    title: "Literature Synthesis",
    description:
      "Compare methodologies, surface contradictions, and explore potential research gaps.",
  },
] as const;

export default function HomePage() {
  return (
    <div className="flex flex-1 flex-col">
      <header className="border-b border-slate-200/80 bg-white/80 backdrop-blur dark:border-slate-800/80 dark:bg-slate-950/80">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6 lg:px-8">
          <BrandMark showTagline />
          <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 text-xs font-medium text-emerald-700 dark:border-emerald-900/70 dark:bg-emerald-950/60 dark:text-emerald-300">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" aria-hidden="true" />
            Frontend Ready
          </span>
        </div>
      </header>

      <main className="mx-auto flex w-full max-w-6xl flex-1 flex-col justify-center px-4 py-14 sm:px-6 lg:px-8">
        <section className="max-w-3xl">
          <div className="inline-flex items-center gap-2 rounded-full border border-sky-200 bg-sky-50 px-3.5 py-1 text-xs font-medium text-sky-700 dark:border-sky-900/70 dark:bg-sky-950/50 dark:text-sky-300">
            <Sparkles className="h-3.5 w-3.5" aria-hidden="true" />
            <span>{APP_TAGLINE}</span>
          </div>

          <h1 className="mt-5 text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl dark:text-white">
            {APP_NAME}
          </h1>

          <p className="mt-4 text-lg leading-8 text-slate-600 dark:text-slate-300">
            An evidence-backed workspace to upload academic research papers, query findings across
            documents with traceable citations, and synthesize structured literature reviews.
          </p>

          <div className="mt-6 flex flex-wrap items-center gap-4 text-xs font-medium text-slate-500 dark:text-slate-400">
            <span className="inline-flex items-center gap-1.5">
              <Layers className="h-4 w-4 text-sky-600 dark:text-sky-400" aria-hidden="true" />
              Next.js App Router + TypeScript
            </span>
            <span className="inline-flex items-center gap-1.5">
              <ShieldCheck className="h-4 w-4 text-sky-600 dark:text-sky-400" aria-hidden="true" />
              Connected to Core Backend API
            </span>
          </div>
        </section>

        <section
          aria-label="Core capabilities"
          className="mt-12 grid gap-6 sm:grid-cols-2 lg:grid-cols-3"
        >
          {CAPABILITIES.map(({ icon: Icon, title, description }) => (
            <article
              key={title}
              className="rounded-2xl border border-slate-200 bg-white p-6 shadow-xs transition hover:border-slate-300 dark:border-slate-800 dark:bg-slate-900 dark:hover:border-slate-700"
            >
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-sky-50 text-sky-600 dark:bg-sky-950/60 dark:text-sky-400">
                <Icon className="h-5 w-5" aria-hidden="true" />
              </div>
              <h2 className="mt-4 text-base font-semibold text-slate-900 dark:text-slate-100">
                {title}
              </h2>
              <p className="mt-2 text-sm leading-6 text-slate-600 dark:text-slate-400">
                {description}
              </p>
            </article>
          ))}
        </section>
      </main>

      <footer className="border-t border-slate-200/80 bg-white/60 dark:border-slate-800/80 dark:bg-slate-950/60">
        <div className="mx-auto flex max-w-6xl flex-col gap-2 px-4 py-5 text-xs text-slate-500 sm:flex-row sm:items-center sm:justify-between sm:px-6 lg:px-8 dark:text-slate-400">
          <span>{APP_NAME} — Initial Frontend Foundation</span>
          <span>API Client: Core Backend (/api/v1)</span>
        </div>
      </footer>
    </div>
  );
}
