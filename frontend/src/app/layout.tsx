import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "KaryAnvesh Career Agent",
  description:
    "Upload your resume. Get your Career Intelligence Score, ATS match analysis, AI displacement risk, and a personalized reskilling plan — in 60 seconds.",
};

export default function RootLayout({
  children,
}: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-bg text-foreground antialiased">
        {children}
      </body>
    </html>
  );
}
