"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Bell, LogOut, Menu, Search, UserCircle2 } from "lucide-react";
import { apiFetch, clearAuthSession, getRefreshToken } from "@/lib/api";
import type { UserProfile } from "@/types/auth";

interface TopbarProps {
  user: UserProfile;
  onOpenMobileMenu: () => void;
}

interface SearchHit {
  type: string;
  id: number;
  title: string;
  subtitle: string;
  href: string;
}

export function Topbar({ user, onOpenMobileMenu }: TopbarProps) {
  const router = useRouter();
  const [clock, setClock] = useState<string>("");
  const [query, setQuery] = useState("");
  const [hits, setHits] = useState<SearchHit[]>([]);
  const [searchOpen, setSearchOpen] = useState(false);

  const tz = user.business?.timezone || "Africa/Dar_es_Salaam";

  useEffect(() => {
    const updateClock = () => {
      try {
        const formatted = new Intl.DateTimeFormat("en-GB", {
          timeZone: tz,
          weekday: "short",
          day: "2-digit",
          month: "short",
          year: "numeric",
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
          hour12: false,
        }).format(new Date());
        setClock(formatted);
      } catch {
        setClock(new Date().toLocaleString());
      }
    };
    updateClock();
    const timer = setInterval(updateClock, 1000);
    return () => clearInterval(timer);
  }, [tz]);

  useEffect(() => {
    const trimmed = query.trim();
    if (trimmed.length < 2) {
      setHits([]);
      return;
    }
    const handle = setTimeout(async () => {
      try {
        const data = await apiFetch<{ results: SearchHit[] }>(
          `/search/?q=${encodeURIComponent(trimmed)}`
        );
        setHits(data.results || []);
        setSearchOpen(true);
      } catch {
        setHits([]);
      }
    }, 250);
    return () => clearTimeout(handle);
  }, [query]);

  async function handleLogout() {
    const refresh = getRefreshToken();
    try {
      if (refresh) {
        await apiFetch("/auth/logout/", {
          method: "POST",
          body: JSON.stringify({ refresh }),
        });
      }
    } catch {
      // Clear local session regardless
    } finally {
      clearAuthSession();
      router.replace("/login");
    }
  }

  return (
    <header className="sticky top-0 z-30 flex h-16 items-center justify-between gap-4 border-b border-slate-200 bg-white px-4 lg:px-6">
      <div className="flex items-center gap-3">
        <button
          type="button"
          onClick={onOpenMobileMenu}
          aria-label="Open menu"
          className="rounded-lg p-2 text-slate-600 hover:bg-slate-100 lg:hidden"
        >
          <Menu className="h-5 w-5" />
        </button>

        <div className="flex items-center gap-2.5">
          <div className="h-9 w-9 rounded-lg bg-slate-900 text-white flex items-center justify-center font-bold text-xs">
            {(user.business?.name || "WP").slice(0, 2).toUpperCase()}
          </div>
          <div className="hidden sm:block">
            <p className="text-sm font-bold text-slate-900 leading-tight">
              {user.business?.name || "WholesalePro Platform"}
            </p>
            <p className="text-xs text-slate-500">
              {user.branch?.name || "All Branches"} · {user.business?.default_currency || "TZS"}
            </p>
          </div>
        </div>
      </div>

      {/* Global Search */}
      <div className="relative flex-1 max-w-md">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
          <input
            type="search"
            value={query}
            onFocus={() => hits.length > 0 && setSearchOpen(true)}
            onBlur={() => setTimeout(() => setSearchOpen(false), 180)}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search products, SKU, barcode, customers..."
            className="w-full rounded-lg border border-slate-200 bg-slate-50 pl-9 pr-3 py-1.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-blue-600 focus:bg-white focus:outline-none"
          />
        </div>
        {searchOpen && hits.length > 0 && (
          <div className="absolute left-0 right-0 mt-1 rounded-xl border border-slate-200 bg-white shadow-lg overflow-hidden z-40">
            {hits.map((hit) => (
              <button
                key={`${hit.type}-${hit.id}`}
                type="button"
                onMouseDown={() => {
                  setSearchOpen(false);
                  setQuery("");
                  router.push(hit.href);
                }}
                className="flex w-full items-center justify-between px-3.5 py-2.5 text-left hover:bg-slate-50 border-b border-slate-100 last:border-b-0"
              >
                <div>
                  <p className="text-sm font-medium text-slate-900">{hit.title}</p>
                  <p className="text-xs text-slate-500">{hit.subtitle}</p>
                </div>
                <span className="rounded bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-600">
                  {hit.type}
                </span>
              </button>
            ))}
          </div>
        )}
      </div>

      {/* Right Utilities: Date/Time, Notifications, Profile, Logout */}
      <div className="flex items-center gap-3">
        <div className="hidden xl:block text-right">
          <p className="text-xs font-medium text-slate-700">{clock}</p>
          <p className="text-[11px] text-slate-400">{tz}</p>
        </div>

        <button
          type="button"
          aria-label="Notifications"
          className="relative rounded-lg p-2 text-slate-600 hover:bg-slate-100"
        >
          <Bell className="h-5 w-5" />
        </button>

        <div className="hidden md:flex items-center gap-2 border-l border-slate-200 pl-3">
          <UserCircle2 className="h-6 w-6 text-slate-500" />
          <div className="text-left">
            <p className="text-xs font-semibold text-slate-900 leading-tight">{user.full_name}</p>
            <p className="text-[11px] text-slate-500">{user.role_name || "Staff"}</p>
          </div>
        </div>

        <button
          type="button"
          onClick={handleLogout}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-red-50 hover:text-red-700 hover:border-red-200"
        >
          <LogOut className="h-4 w-4" />
          <span className="hidden sm:inline">Logout</span>
        </button>
      </div>
    </header>
  );
}
