import Link from "next/link";
import { ThemeToggle } from "@/components/theme-toggle";

// The API dashboard, for people running the whole stack. It needs a live API. The
// public site at / does not, and is the only part that gets published.
const NAV = [
  { href: "/console", label: "Overview" },
  { href: "/hedge", label: "Hedge Lab" },
  { href: "/basis", label: "Basis Map" },
  { href: "/track-record", label: "Track Record" },
  { href: "/learn", label: "Learn" },
  { href: "/methods", label: "Methods" },
];

export default function ConsoleLayout({ children }: { children: React.ReactNode }) {
  return (
    <div className="flex min-h-full flex-col">
        <header className="border-b border-border">
          <div className="mx-auto flex max-w-6xl flex-wrap items-center justify-between gap-4 px-6 py-4">
            <div className="flex items-center gap-6">
              <Link href="/" className="text-sm font-semibold tracking-tight">
                MonsoonQuant
              </Link>
              <nav className="flex gap-4 text-xs text-muted">
                {NAV.map((item) => (
                  <Link key={item.href} href={item.href} className="hover:text-foreground">
                    {item.label}
                  </Link>
                ))}
              </nav>
            </div>
            <ThemeToggle />
          </div>
        </header>
        <main className="flex-1">{children}</main>
        <footer className="border-t border-border">
          <div className="mx-auto max-w-6xl px-6 py-4 text-xs text-muted">
            Research analytics. Not investment advice.
          </div>
        </footer>
    </div>
  );
}
