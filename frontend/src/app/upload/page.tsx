import Link from "next/link";
import ResumeUploader from "@/components/ResumeUploader";

export default function UploadPage() {
  return (
    <main className="mx-auto flex min-h-screen max-w-3xl flex-col gap-10 px-6 py-16">
      <Link
        href="/"
        className="flex items-center gap-2 text-sm font-medium text-muted hover:text-primary"
      >
        ← Back home
      </Link>
      <header className="flex flex-col gap-3">
        <h1 className="text-3xl font-semibold sm:text-4xl">
          Upload your resume
        </h1>
        <p className="text-muted">
          We&apos;ll parse it, score it, and generate your Career Intelligence
          Report. Your file never leaves the analysis pipeline.
        </p>
      </header>
      <ResumeUploader />
    </main>
  );
}
