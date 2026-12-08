"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getAccessToken, getCachedUser } from "@/lib/api";
import type { UserProfile } from "@/types/auth";

export default function HomePage() {
  const router = useRouter();
  const [user, setUser] = useState<UserProfile | null>(null);

  useEffect(() => {
    const token = getAccessToken();
    if (!token) {
      router.replace("/login");
      return;
    }
    setUser(getCachedUser());
  }, [router]);

  if (!user) {
    return (
      <div className="min-h-screen flex items-center justify-center text-sm text-slate-600">
        Loading WholesalePro ERP...
      </div>
    );
  }

  return (
    <main className="min-h-screen bg-slate-50 p-8">
      <div className="max-w-3xl mx-auto rounded-xl bg-white border border-slate-200 p-6 shadow-sm">
        <h1 className="text-xl font-bold text-slate-900">
          Welcome, {user.full_name}
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Business: <span className="font-medium">{user.business?.name || "System Admin"}</span> ·
          Currency: <span className="font-medium">{user.business?.default_currency || "TZS"}</span>
        </p>
        <p className="mt-4 text-sm text-emerald-700 bg-emerald-50 border border-emerald-200 rounded-lg p-3">
          Phase 1 Foundation is active. Ready for Phase 2 (Dashboard &amp; Navigation).
        </p>
      </div>
    </main>
  );
}
