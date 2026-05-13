import Link from "next/link";
import {
  ArrowRight,
  FileText,
  Gauge,
  ShieldAlert,
  GraduationCap,
  Upload,
  BarChart3,
  Sparkles,
  Compass,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardDescription, CardTitle } from "@/components/ui/card";

const features = [
  {
    icon: FileText,
    title: "ATS Match Analysis",
    desc: "Score your resume against 50 real job descriptions across 10 tech roles with TF-IDF cosine similarity.",
  },
  {
    icon: Gauge,
    title: "Career Score (0–1000)",
    desc: "A weighted, transparent composite across 5 dimensions — including a percentile and grade.",
  },
  {
    icon: ShieldAlert,
    title: "AI Displacement Risk",
    desc: "Find out how exposed your role is to AI automation, with a 3–5 year timeline and protective signals.",
  },
  {
    icon: GraduationCap,
    title: "Reskilling Plan",
    desc: "A personalized 90-day plan with curated courses targeting your highest-leverage skill gaps.",
  },
];

const steps = [
  { icon: Upload, label: "Upload" },
  { icon: Sparkles, label: "Analyze" },
  { icon: BarChart3, label: "Score" },
  { icon: Compass, label: "Plan" },
];

export default function Home() {
  return (
    <main className="mx-auto flex max-w-6xl flex-col gap-24 px-6 py-16">
      <header className="flex items-center justify-between">
        <Link
          href="/"
          className="flex items-center gap-2 text-lg font-semibold text-foreground"
        >
          <span className="inline-flex h-9 w-9 items-center justify-center rounded-xl bg-primary text-white">
            K
          </span>
          KaryAnvesh
        </Link>
        <Link
          href="/upload"
          className="text-sm font-medium text-primary hover:underline"
        >
          Start analysis →
        </Link>
      </header>

      <section className="grid gap-12 md:grid-cols-[1.1fr_1fr] md:items-center">
        <div className="flex flex-col gap-6">
          <span className="inline-flex w-fit items-center gap-2 rounded-full bg-primaryBg px-3 py-1 text-xs font-medium text-primary">
            <Sparkles className="h-3.5 w-3.5" /> Built for the AI era
          </span>
          <h1 className="text-4xl font-bold leading-tight text-foreground sm:text-5xl md:text-6xl">
            Know Your Worth in the{" "}
            <span className="text-primary">AI Era</span>
          </h1>
          <p className="max-w-xl text-lg text-muted">
            Upload your resume. Get your Career Intelligence Score, ATS match
            analysis, AI displacement risk, and a personalized reskilling
            plan — in 60 seconds.
          </p>
          <div className="flex flex-wrap gap-3">
            <Link href="/upload">
              <Button size="lg">
                Analyze My Resume <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
            <a
              href="#how-it-works"
              className="inline-flex h-14 items-center justify-center rounded-xl px-7 text-sm font-medium text-foreground hover:bg-primaryBg"
            >
              How it works
            </a>
          </div>
          <p className="text-xs text-muted">
            No sign-up. Your resume is processed in-session and never sold.
          </p>
        </div>
        <div className="rounded-2xl border border-border bg-surface p-6 shadow-sm">
          <div className="flex items-center justify-between text-xs text-muted">
            <span>Sample Career Intelligence</span>
            <span>preview</span>
          </div>
          <div className="mt-4 grid grid-cols-2 gap-4">
            <div className="rounded-xl bg-primaryBg p-4">
              <p className="text-xs text-muted">Career Score</p>
              <p className="mt-1 text-3xl font-bold text-primary">812</p>
              <p className="text-xs text-muted">A — Senior Ready</p>
            </div>
            <div className="rounded-xl border border-border p-4">
              <p className="text-xs text-muted">Displacement Risk</p>
              <p className="mt-1 text-3xl font-bold text-foreground">22</p>
              <p className="text-xs text-muted">Low · ~7y</p>
            </div>
            <div className="col-span-2 rounded-xl border border-border p-4">
              <p className="text-xs text-muted">Top ATS Match</p>
              <p className="mt-1 text-sm font-medium text-foreground">
                Senior Backend Engineer · Stripe
              </p>
              <div className="mt-3 h-2 rounded-full bg-bg">
                <div className="h-2 w-[78%] rounded-full bg-primary" />
              </div>
              <p className="mt-1 text-xs text-muted">78% match</p>
            </div>
          </div>
        </div>
      </section>

      <section id="how-it-works" className="flex flex-col gap-8">
        <div className="flex flex-col items-start gap-2">
          <h2 className="text-2xl font-semibold sm:text-3xl">How it works</h2>
          <p className="text-muted">Four steps. One PDF. A complete intelligence report.</p>
        </div>
        <ol className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {steps.map((step, idx) => (
            <li
              key={step.label}
              className="flex items-center gap-4 rounded-2xl border border-border bg-surface p-5"
            >
              <span className="flex h-12 w-12 items-center justify-center rounded-xl bg-primaryBg text-primary">
                <step.icon className="h-5 w-5" />
              </span>
              <div>
                <p className="text-xs uppercase tracking-wide text-muted">
                  Step {idx + 1}
                </p>
                <p className="text-base font-medium text-foreground">
                  {step.label}
                </p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      <section className="flex flex-col gap-8">
        <div className="flex flex-col items-start gap-2">
          <h2 className="text-2xl font-semibold sm:text-3xl">
            What you&apos;ll learn
          </h2>
          <p className="text-muted">
            Four pillars of career intelligence, one orchestrated agent.
          </p>
        </div>
        <div className="grid gap-4 md:grid-cols-2">
          {features.map((f) => (
            <Card key={f.title}>
              <div className="flex items-start gap-4">
                <span className="mt-1 inline-flex h-10 w-10 items-center justify-center rounded-xl bg-primaryBg text-primary">
                  <f.icon className="h-5 w-5" />
                </span>
                <div>
                  <CardTitle>{f.title}</CardTitle>
                  <CardDescription>{f.desc}</CardDescription>
                </div>
              </div>
            </Card>
          ))}
        </div>
      </section>

      <section className="rounded-2xl border border-border bg-surface p-10 text-center">
        <h2 className="text-2xl font-semibold">Ready to see your score?</h2>
        <p className="mx-auto mt-2 max-w-xl text-muted">
          Drop your PDF in. The agent does the rest in roughly 60 seconds.
        </p>
        <Link href="/upload" className="mt-6 inline-block">
          <Button size="lg">
            Analyze My Resume <ArrowRight className="h-4 w-4" />
          </Button>
        </Link>
      </section>

      <footer className="flex flex-col items-center gap-2 border-t border-border pt-8 text-sm text-muted">
        <p>© 2026 KaryAnvesh · MIT licensed</p>
        <p className="text-xs">
          Built for the Rapid Agent Hackathon · MongoDB · Gemini · Google Cloud
        </p>
      </footer>
    </main>
  );
}
