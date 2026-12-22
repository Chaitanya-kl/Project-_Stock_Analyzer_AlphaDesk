"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useState } from "react";
import {
  LayoutDashboard,
  Lightbulb,
  Briefcase,
  LineChart,
  Star,
  Settings as SettingsIcon,
  ScrollText,
  Menu,
  X,
  TrendingUp,
} from "lucide-react";

const NAV = [
  { href: "/", label: "Dashboard", icon: LayoutDashboard },
  { href: "/ideas", label: "Ideas", icon: Lightbulb },
  { href: "/portfolio", label: "Portfolio", icon: Briefcase },
  { href: "/track-record", label: "Track Record", icon: LineChart },
  { href: "/watchlist", label: "Watchlist", icon: Star },
  { href: "/agent-log", label: "Agent Log", icon: ScrollText },
  { href: "/settings", label: "Settings", icon: SettingsIcon },
];

export function MobileNav() {
  const pathname = usePathname();
  const [open, setOpen] = useState(false);

  return (
    <div className="md:hidden">
      <div className="flex items-center justify-between border-b border-[var(--border)] bg-[var(--surface-card)] px-4 py-3">
        <div className="flex items-center gap-2">
          <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-[var(--accent)] text-white">
            <TrendingUp size={16} />
          </div>
          <span className="text-sm font-semibold">AlphaDesk</span>
        </div>
        <button onClick={() => setOpen((o) => !o)} aria-label="Toggle navigation">
          {open ? <X size={20} /> : <Menu size={20} />}
        </button>
      </div>

      {open && (
        <nav className="space-y-1 border-b border-[var(--border)] bg-[var(--surface-card)] px-3 py-3">
          {NAV.map(({ href, label, icon: Icon }) => {
            const active = href === "/" ? pathname === "/" : pathname.startsWith(href);
            return (
              <Link
                key={href}
                href={href}
                onClick={() => setOpen(false)}
                className={`flex items-center gap-3 rounded-xl px-3 py-2 text-sm font-medium ${
                  active ? "bg-[var(--accent-soft)] text-[var(--accent)]" : "text-[var(--text-secondary)]"
                }`}
              >
                <Icon size={16} />
                {label}
              </Link>
            );
          })}
        </nav>
      )}
    </div>
  );
}
