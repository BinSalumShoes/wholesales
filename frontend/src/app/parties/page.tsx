"use client";

import React, { useCallback, useEffect, useState } from "react";
import { FileText, Plus, Search, Truck, Users } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { apiFetch } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import type { Customer, PartyStatementResponse, Supplier } from "@/types/parties";

interface Paginated<T> {
  count: number;
  results: T[];
}

export default function PartiesPage() {
  const [activeTab, setActiveTab] = useState<"customers" | "suppliers">("customers");
  const [customers, setCustomers] = useState<Customer[]>([]);
  const [suppliers, setSuppliers] = useState<Supplier[]>([]);
  const [search, setSearch] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [statement, setStatement] = useState<PartyStatementResponse | null>(null);
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [phone, setPhone] = useState("");
  const [email, setEmail] = useState("");
  const [address, setAddress] = useState("");
  const [preferredTier, setPreferredTier] = useState<"wholesale" | "retail">("wholesale");
  const [creditLimit, setCreditLimit] = useState("0.00");
  const [openingBalance, setOpeningBalance] = useState("0.00");
  const [paymentTermsDays, setPaymentTermsDays] = useState("30");
  const [submitting, setSubmitting] = useState(false);

  const loadParties = useCallback(async () => {
    try {
      const q = search.trim() ? `?search=${encodeURIComponent(search.trim())}` : "";
      const [custRes, suppRes] = await Promise.all([
        apiFetch<Paginated<Customer>>(`/parties/customers/${q}`),
        apiFetch<Paginated<Supplier>>(`/parties/suppliers/${q}`),
      ]);
      setCustomers(custRes.results || []);
      setSuppliers(suppRes.results || []);
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : "Failed to load customers and suppliers.",
      });
    }
  }, [search]);

  useEffect(() => {
    loadParties();
  }, [loadParties]);

  async function handleSaveParty(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setSubmitting(true);
    setFeedback(null);
    try {
      if (activeTab === "customers") {
        await apiFetch<Customer>("/parties/customers/", {
          method: "POST",
          body: JSON.stringify({
            customer_code: code.trim() || `CUS-${Date.now()}`,
            name: name.trim(),
            phone: phone.trim(),
            email: email.trim(),
            address: address.trim(),
            preferred_tier: preferredTier,
            credit_limit: creditLimit || "0.00",
            opening_balance: openingBalance || "0.00",
          }),
        });
      } else {
        await apiFetch<Supplier>("/parties/suppliers/", {
          method: "POST",
          body: JSON.stringify({
            supplier_code: code.trim() || `SUP-${Date.now()}`,
            name: name.trim(),
            phone: phone.trim(),
            email: email.trim(),
            address: address.trim(),
            payment_terms_days: Number(paymentTermsDays) || 30,
            credit_limit: creditLimit || "0.00",
            opening_balance: openingBalance || "0.00",
          }),
        });
      }
      setFeedback({
        type: "ok",
        text: `${activeTab === "customers" ? "Customer" : "Supplier"} saved successfully.`,
      });
      setShowModal(false);
      setCode("");
      setName("");
      setPhone("");
      setEmail("");
      setAddress("");
      setCreditLimit("0.00");
      setOpeningBalance("0.00");
      await loadParties();
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : "Could not save record.",
      });
    } finally {
      setSubmitting(false);
    }
  }

  async function openStatement(kind: "customers" | "suppliers", id: number) {
    setFeedback(null);
    try {
      const data = await apiFetch<PartyStatementResponse>(`/parties/${kind}/${id}/statement/`);
      setStatement(data);
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : "Failed to load account statement.",
      });
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
              <Users className="h-6 w-6 text-blue-600" />
              Customers &amp; Suppliers
            </h1>
            <p className="text-sm text-slate-500">
              Credit limits, receivables &amp; payables balances, pricing tiers, and account statements
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowModal(true)}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            <Plus className="h-4 w-4" />
            {activeTab === "customers" ? "Add Customer" : "Add Supplier"}
          </button>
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

        {/* Tabs & Search */}
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="inline-flex rounded-lg bg-slate-100 p-1 text-xs font-semibold">
            <button
              type="button"
              onClick={() => setActiveTab("customers")}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 ${
                activeTab === "customers" ? "bg-white text-blue-600 shadow-sm" : "text-slate-600"
              }`}
            >
              <Users className="h-3.5 w-3.5" /> Customers ({customers.length})
            </button>
            <button
              type="button"
              onClick={() => setActiveTab("suppliers")}
              className={`inline-flex items-center gap-1.5 rounded-md px-3 py-1.5 ${
                activeTab === "suppliers" ? "bg-white text-blue-600 shadow-sm" : "text-slate-600"
              }`}
            >
              <Truck className="h-3.5 w-3.5" /> Suppliers ({suppliers.length})
            </button>
          </div>

          <div className="relative flex-1 max-w-sm">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search name, code, or phone..."
              className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>
        </div>

        {/* Customers or Suppliers Table */}
        {activeTab === "customers" ? (
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm overflow-x-auto">
            <h2 className="text-sm font-bold text-slate-900 mb-3">Customers Directory</h2>
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-slate-500">
                <tr>
                  <th className="py-2">Code</th>
                  <th className="py-2">Customer Name</th>
                  <th className="py-2">Phone</th>
                  <th className="py-2">Tier</th>
                  <th className="py-2 text-right">Credit Limit</th>
                  <th className="py-2 text-right">Balance Due</th>
                  <th className="py-2 text-right">Statement</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {customers.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="py-8 text-center text-slate-400">
                      No customers found.
                    </td>
                  </tr>
                ) : (
                  customers.map((c) => (
                    <tr key={c.id}>
                      <td className="py-2.5 font-mono">{c.customer_code}</td>
                      <td className="py-2.5 font-semibold text-slate-900">{c.name}</td>
                      <td className="py-2.5 text-slate-600">{c.phone || "-"}</td>
                      <td className="py-2.5 capitalize">{c.preferred_tier}</td>
                      <td className="py-2.5 text-right">{formatCurrency(c.credit_limit, "TZS")}</td>
                      <td
                        className={`py-2.5 text-right font-bold ${
                          parseFloat(c.metrics.outstanding_balance) > 0
                            ? "text-red-600"
                            : "text-emerald-700"
                        }`}
                      >
                        {formatCurrency(c.metrics.outstanding_balance, "TZS")}
                      </td>
                      <td className="py-2.5 text-right">
                        <button
                          type="button"
                          onClick={() => openStatement("customers", c.id)}
                          className="inline-flex items-center gap-1 rounded border border-slate-300 px-2 py-1 text-[11px] font-medium hover:bg-slate-50"
                        >
                          <FileText className="h-3 w-3" /> Statement
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm overflow-x-auto">
            <h2 className="text-sm font-bold text-slate-900 mb-3">Suppliers Directory</h2>
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200 text-slate-500">
                <tr>
                  <th className="py-2">Code</th>
                  <th className="py-2">Supplier Name</th>
                  <th className="py-2">Phone</th>
                  <th className="py-2 text-right">Terms</th>
                  <th className="py-2 text-right">Payable Balance</th>
                  <th className="py-2 text-right">Statement</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {suppliers.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="py-8 text-center text-slate-400">
                      No suppliers found.
                    </td>
                  </tr>
                ) : (
                  suppliers.map((s) => (
                    <tr key={s.id}>
                      <td className="py-2.5 font-mono">{s.supplier_code}</td>
                      <td className="py-2.5 font-semibold text-slate-900">{s.name}</td>
                      <td className="py-2.5 text-slate-600">{s.phone || "-"}</td>
                      <td className="py-2.5 text-right">{s.payment_terms_days} days</td>
                      <td
                        className={`py-2.5 text-right font-bold ${
                          parseFloat(s.metrics.outstanding_balance) > 0
                            ? "text-red-600"
                            : "text-emerald-700"
                        }`}
                      >
                        {formatCurrency(s.metrics.outstanding_balance, "TZS")}
                      </td>
                      <td className="py-2.5 text-right">
                        <button
                          type="button"
                          onClick={() => openStatement("suppliers", s.id)}
                          className="inline-flex items-center gap-1 rounded border border-slate-300 px-2 py-1 text-[11px] font-medium hover:bg-slate-50"
                        >
                          <FileText className="h-3 w-3" /> Statement
                        </button>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}

        {/* Add Customer / Supplier Modal */}
        {showModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
            <div className="w-full max-w-xl rounded-xl bg-white p-6 shadow-xl">
              <h3 className="text-lg font-bold text-slate-900 mb-4">
                {activeTab === "customers" ? "New Customer" : "New Supplier"}
              </h3>
              <form onSubmit={handleSaveParty} className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Code</label>
                  <input
                    value={code}
                    onChange={(e) => setCode(e.target.value)}
                    placeholder={activeTab === "customers" ? "CUS-001" : "SUP-001"}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Name *</label>
                  <input
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Phone</label>
                  <input
                    value={phone}
                    onChange={(e) => setPhone(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Email</label>
                  <input
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                {activeTab === "customers" ? (
                  <div>
                    <label className="block text-xs font-medium text-slate-700 mb-1">Preferred Pricing</label>
                    <select
                      value={preferredTier}
                      onChange={(e) => setPreferredTier(e.target.value as "wholesale" | "retail")}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2"
                    >
                      <option value="wholesale">Wholesale</option>
                      <option value="retail">Retail</option>
                    </select>
                  </div>
                ) : (
                  <div>
                    <label className="block text-xs font-medium text-slate-700 mb-1">Payment Terms (Days)</label>
                    <input
                      type="number"
                      min="0"
                      value={paymentTermsDays}
                      onChange={(e) => setPaymentTermsDays(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 px-3 py-2"
                    />
                  </div>
                )}
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Credit Limit (TZS)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={creditLimit}
                    onChange={(e) => setCreditLimit(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Opening Balance (TZS)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={openingBalance}
                    onChange={(e) => setOpeningBalance(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Address</label>
                  <input
                    value={address}
                    onChange={(e) => setAddress(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div className="sm:col-span-2 flex justify-end gap-2 pt-3 border-t border-slate-200">
                  <button
                    type="button"
                    onClick={() => setShowModal(false)}
                    className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
                  >
                    {submitting ? "Saving..." : "Save Record"}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Account Statement Modal */}
        {statement && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
            <div className="w-full max-w-2xl rounded-xl bg-white p-6 shadow-xl max-h-[85vh] overflow-y-auto space-y-4 text-xs">
              <div className="flex items-center justify-between border-b border-slate-200 pb-3">
                <div>
                  <h3 className="text-base font-bold text-slate-900">
                    Account Statement — {statement.customer_name || statement.supplier_name}
                  </h3>
                  <p className="text-slate-500">
                    Closing Balance: {formatCurrency(statement.closing_balance, "TZS")}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => setStatement(null)}
                  className="rounded-lg border border-slate-300 px-3 py-1.5 font-semibold"
                >
                  Close
                </button>
              </div>
              <table className="w-full text-left">
                <thead className="border-b border-slate-200 text-slate-500">
                  <tr>
                    <th className="py-2">Date</th>
                    <th className="py-2">Ref</th>
                    <th className="py-2">Description</th>
                    <th className="py-2 text-right">Debit</th>
                    <th className="py-2 text-right">Credit</th>
                    <th className="py-2 text-right">Balance</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {statement.entries.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="py-6 text-center text-slate-400">
                        No transactions recorded yet.
                      </td>
                    </tr>
                  ) : (
                    statement.entries.map((row, idx) => (
                      <tr key={idx}>
                        <td className="py-2">{row.date}</td>
                        <td className="py-2 font-mono">{row.reference}</td>
                        <td className="py-2">{row.description}</td>
                        <td className="py-2 text-right">{formatCurrency(row.debit, "TZS")}</td>
                        <td className="py-2 text-right">{formatCurrency(row.credit, "TZS")}</td>
                        <td className="py-2 text-right font-bold">
                          {formatCurrency(row.balance, "TZS")}
                        </td>
                      </tr>
                    ))
                  )}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
