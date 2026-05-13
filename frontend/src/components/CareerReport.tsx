"use client";

import ReactMarkdown from "react-markdown";
import { Download } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card, CardTitle } from "@/components/ui/card";

export function CareerReportView({
  markdown,
  sessionId,
}: {
  markdown: string;
  sessionId: string;
}) {
  const download = () => {
    const blob = new Blob([markdown], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `career-report-${sessionId}.md`;
    a.click();
    URL.revokeObjectURL(url);
  };

  return (
    <Card>
      <div className="flex items-start justify-between gap-4">
        <CardTitle>Full Career Intelligence Report</CardTitle>
        <Button size="sm" variant="outline" onClick={download}>
          <Download className="h-4 w-4" /> Download
        </Button>
      </div>
      <div className="prose prose-sm mt-4 max-w-none text-foreground prose-headings:text-foreground prose-strong:text-foreground prose-li:my-0.5">
        <ReactMarkdown>{markdown}</ReactMarkdown>
      </div>
    </Card>
  );
}
