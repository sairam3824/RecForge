"use client";

import Link from "next/link";
import { Film, LayoutDashboard, LogOut, Search, Sparkles } from "lucide-react";

import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/utils";

export function SiteNav() {
  const { user, logout } = useAuth();

  const links = [
    { href: "/home", label: "Home", icon: Sparkles },
    { href: "/search", label: "Search", icon: Search },
    { href: "/saved", label: "Saved", icon: Film }
  ];

  if (user?.is_admin) {
    links.push({ href: "/admin", label: "Admin", icon: LayoutDashboard });
  }

  return (
    <header className="sticky top-0 z-30 border-b border-white/70 bg-white/80 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between gap-4 px-6 py-4">
        <Link href="/" className="font-display text-2xl font-semibold tracking-tight text-ink">
          RecForge
        </Link>
        <nav className="flex items-center gap-2 rounded-full border border-ink/10 bg-white/70 p-1">
          {links.map((link) => {
            const Icon = link.icon;
            return (
              <Link
                key={link.href}
                href={link.href}
                className={cn(
                  "inline-flex items-center gap-2 rounded-full px-4 py-2 text-sm font-medium text-ink/70 transition hover:bg-sand hover:text-ink"
                )}
              >
                <Icon className="h-4 w-4" />
                {link.label}
              </Link>
            );
          })}
        </nav>
        <div className="flex items-center gap-3">
          <div className="hidden text-right sm:block">
            <p className="text-sm font-semibold text-ink">{user?.full_name ?? "Guest"}</p>
            <p className="text-xs text-ink/60">{user?.email ?? "Sign in for personalized recs"}</p>
          </div>
          {user ? (
            <button
              type="button"
              onClick={logout}
              className="inline-flex items-center gap-2 rounded-full border border-ink/10 px-4 py-2 text-sm font-semibold text-ink transition hover:border-ink/20 hover:bg-sand"
            >
              <LogOut className="h-4 w-4" />
              Logout
            </button>
          ) : (
            <Link href="/login" className="rounded-full bg-ink px-4 py-2 text-sm font-semibold text-white">
              Sign In
            </Link>
          )}
        </div>
      </div>
    </header>
  );
}
