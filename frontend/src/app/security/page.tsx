"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Lock, Search, ShieldCheck } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { apiFetch } from "@/lib/api";
import type { AuditLogItem, RolePermissionItem, SecurityOverview } from "@/types/security";

interface Paginated<T> {
  count: number;
  results: T[];
}

export default function SecurityPage() {
  const [overview, setOverview] = useState<SecurityOverview | null>(null);
  const [permissions, setPermissions] = useState<RolePermissionItem[]>([]);
  const [logs, setLogs] = useState<AuditLogItem[]>([]);
  const [selectedRole, setSelectedRole] = useState("sales_rep");
  const [logSearch, setLogSearch] = useState("");
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  const loadSecurity = useCallback(async () => {
    try {
      const q = logSearch.trim() ? `?search=${encodeURIComponent(logSearch.trim())}` : "";
      const [ovRes, permRes, logRes] = await Promise.all([
        apiFetch<SecurityOverview>("/security/overview/"),
        apiFetch<Paginated<RolePermissionItem>>("/security/permissions/?page_size=200"),
        apiFetch<Paginated<AuditLogItem>>(`/security/audit-logs/${q}`),
      ]);
      setOverview(ovRes);
      setPermissions(permRes.results || []);
      setLogs(logRes.results || []);
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : "Failed to load security data.",
      });
    }
  }, [logSearch]);

  useEffect(() => {
    loadSecurity();
  }, [loadSecurity]);

  async function togglePerm(
    item: RolePermissionItem,
    field: "can_view" | "can_create" | "can_edit" | "can_delete" | "can_approve"
  ) {
    setFeedback(null);
    const nextVal = !item[field];
    try {
      const updated = await apiFetch<RolePermissionItem>(`/security/permissions/${item.id}/`, {
        method: "PATCH",
        body: JSON.stringify({ [field]: nextVal }),
      });
      setPermissions((prev) => prev.map((p) => (p.id === item.id ? updated : p)));
      setFeedback({
        type: "ok",
        text: `Updated ${item.role_display} (${item.module_name}) permission.`,
      });
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : "Failed to update permission.",
      });
    }
  }

  const visiblePerms = permissions.filter((p) => p.role_code === selectedRole);

  return (
    <AppShell>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
            <ShieldCheck className="h-6 w-6 text-blue-600" />
            Security, Roles &amp; Audit Trail
          </h1>
          <p className="text-sm text-slate-500">
            8 role levels, configurable module permissions, business data isolation, and immutable audit log
          </p>
        </div>

        {feedback && (
          <div
            className={`rounded-xl border p-3.5 text-sm ${
              feedback.type === "ok"
                ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                : "border-red-200 bg-red-50 text-red-700"
            }`}
          >
            {feedback.text}
          </div>
        )}

        {overview && (
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm border-l-4 border-l-blue-600">
              <p className="text-xs text-slate-500">Configured Roles</p>
              <p className="mt-1 text-lg font-bold text-slate-900">{overview.roles_count} Roles</p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm border-l-4 border-l-emerald-600">
              <p className="text-xs text-slate-500">Business Data Isolation</p>
              <p className="mt-1 text-sm font-bold text-emerald-700">
                Strict ({overview.business_name})
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm border-l-4 border-l-slate-700">
              <p className="text-xs text-slate-500">Immutable Audit Events</p>
              <p className="mt-1 text-lg font-bold text-slate-900">{overview.audit_events_count}</p>
            </div>
          </div>
        )}

        {/* Role Permission Matrix */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-sm font-bold text-slate-900">Configurable Role Permissions</h2>
            <select
              value={selectedRole}
              onChange={(e) => setSelectedRole(e.target.value)}
              className="rounded-lg border border-slate-300 px-3 py-1.5 text-xs font-semibold text-slate-700"
            >
              {(overview?.roles || []).map((r) => (
                <option key={r.code} value={r.code}>
                  {r.label} ({r.code})
                </option>
              ))}
            </select>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-slate-500">
                <tr>
                  <th className="py-2">Module</th>
                  <th className="py-2 text-center">View</th>
                  <th className="py-2 text-center">Create</th>
                  <th className="py-2 text-center">Edit</th>
                  <th className="py-2 text-center">Delete</th>
                  <th className="py-2 text-center">Approve</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {visiblePerms.map((p) => (
                  <tr key={p.id}>
                    <td className="py-2.5 font-semibold capitalize text-slate-900">{p.module_name}</td>
                    {(
                      ["can_view", "can_create", "can_edit", "can_delete", "can_approve"] as const
                    ).map((field) => (
                      <td key={field} className="py-2.5 text-center">
                        <input
                          type="checkbox"
                          checked={p[field]}
                          onChange={() => togglePerm(p, field)}
                          className="rounded border-slate-300"
                        />
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Immutable Audit Trail */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-sm font-bold text-slate-900 flex items-center gap-1.5">
              <Lock className="h-4 w-4 text-slate-500" />
              Immutable Audit Log (Read-Only)
            </h2>
            <div className="relative w-64">
              <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-slate-400" />
              <input
                type="search"
                value={logSearch}
                onChange={(e) => setLogSearch(e.target.value)}
                placeholder="Filter user, action, resource..."
                className="w-full rounded-lg border border-slate-300 pl-8 pr-2.5 py-1 text-xs"
              />
            </div>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-slate-500">
                <tr>
                  <th className="py-2">Time</th>
                  <th className="py-2">User</th>
                  <th className="py-2">Role</th>
                  <th className="py-2">Action</th>
                  <th className="py-2">Resource</th>
                  <th className="py-2">IP</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {logs.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="py-6 text-center text-slate-400">
                      No audit events recorded yet.
                    </td>
                  </tr>
                ) : (
                  logs.map((l) => (
                    <tr key={l.id}>
                      <td className="py-2 text-slate-500">{l.created_at.slice(0, 19).replace("T", " ")}</td>
                      <td className="py-2 font-medium">{l.actor_email || "System"}</td>
                      <td className="py-2 text-slate-600">{l.actor_role || "-"}</td>
                      <td className="py-2 font-mono font-semibold text-blue-700">{l.action}</td>
                      <td className="py-2">
                        {l.resource_type} {l.resource_id ? `#${l.resource_id}` : ""}
                      </td>
                      <td className="py-2 font-mono text-slate-400">{l.ip_address || "-"}</td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </div>
      </div>
    </AppShell>
  );
}
