import type { Metadata } from "next";
import Link from "next/link";
import "./globals.css";

export const metadata: Metadata = {
  title: "CineAgent — alternate film endings by a team of AI agents",
  description:
    "Enter a film, pick a twist, and watch five LangGraph agents research, plan, write, critique and revise a new ending.",
};

export default function RootLayout({ children }: Readonly<{ children: React.ReactNode }>) {
  return (
    <html lang="en">
      <body className="min-h-screen antialiased">
        <header className="mx-auto flex max-w-6xl items-center justify-between px-5 py-5">
          <Link href="/" className="flex items-center gap-2 text-lg font-semibold tracking-tight">
            <span aria-hidden className="text-amber">◆</span> CineAgent
          </Link>
          <a
            href="https://github.com/yanimohellebi26/cineAgent"
            className="text-sm text-muted hover:text-white"
          >
            Source on GitHub
          </a>
        </header>
        <main className="mx-auto max-w-6xl px-5 pb-16">{children}</main>
        <footer className="mx-auto max-w-6xl px-5 pb-10 text-xs text-muted">
          AI-generated fiction. Film facts come from Wikipedia and may be summarised
          imperfectly.
        </footer>
      </body>
    </html>
  );
}
