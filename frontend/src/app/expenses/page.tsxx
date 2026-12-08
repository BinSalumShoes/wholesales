"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Check, Plus, Receipt, Search, X } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { apiFetch } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import type { Expense, ExpenseCategory, ExpenseSummary } from "@/types/expenses";

interface Paginated<T> {
  count: number;
  results: T[];
}

export default function ExpensesPage() {
  const [expenses, setExpenses] = useState<Expense[]>([]);
  const [categories, setCategories] = useState<ExpenseCategory[]>([]);
  const [summary, setSummary] = useState<ExpenseSummary | null>(null);
  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [showAdd, setShowAdd] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  const [referenceNumber, setReferenceNumber] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [expenseDate, setExpenseDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [payeeName, setPayeeName] = useState("");
  const [amount, setAmount] = useState("");
  const [paymentMethod, setPaymentMethod] = useState<"cash" | "bank_transfer" | "mobile_money" | "petty_cash">("cash");
  const [approvalStatus, setApprovalStatus] = useState<"approved" | "pending">("approved");
  const [description, setDescription] = useState("");
  const [receiptFile, setReceiptFile] = useState<File | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const loadData = useCallback(async () => {
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (categoryFilter) params.set("category", categoryFilter);

      const [expRes, catRes, sumRes] = await Promise.all([
        apiFetch<Paginated<Expense>>(`/expenses/records/?${params.toString()}`),
        apiFetch<Paginated<ExpenseCategory>>("/expenses/categories/"),
        apiFetch<ExpenseSummary>("/expenses/summary/"),
      ]);
      setExpenses(expRes.results || []);
      const cats = catRes.results || [];
      setCategories(cats);
      if (cats.length > 0 && !categoryId) {
        setCategoryId(String(cats[0].id));
      }
      setSummary(sumRes);
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : "Failed to load expenses.",
      });
    }
  }, [search, categoryFilter, categoryId]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  async function handleCreateExpense(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setSubmitting(true);
    setFeedback(null);
    try {
      const formData = new FormData();
      formData.append("reference_number", referenceNumber.trim() || `EXP-${Date.now()}`);
      formData.append("category", categoryId);
      formData.append("expense_date", expenseDate);
      formData.append("payee_name", payeeName.trim());
      formData.append("amount", amount);
      formData.append("payment_method", paymentMethod);
      formData.append("approval_status", approvalStatus);
      formData.append("description", description.trim());
      if (receiptFile) {
        formData.append("receipt", receiptFile);
      }

      await apiFetch<Expense>("/expenses/records/", {
        method: "POST",
        body: formData,
      });

      setFeedback({ type: "ok", text: "Expense recorded successfully." });
      setShowAdd(false);
      setReferenceNumber("");
      setPayeeName("");
      setAmount("");
      setDescription("");
      setReceiptFile(null);
      await loadData();
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : "Could not save expense.",
      });
    } finally {
      setSubmitting(false);
    }
  }

  async function handleReview(expenseId: number, decision: "approved" | "rejected") {
    setFeedback(null);
    try {
      await apiFetch<Expense>(`/expenses/records/${expenseId}/review/`, {
        method: "POST",
        body: JSON.stringify({ decision }),
      });
      setFeedback({ type: "ok", text: `Expense marked as ${decision}.` });
      await loadData();
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : "Failed to update approval status.",
      });
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
              <Receipt className="h-6 w-6 text-blue-600" />
              Expense Management
            </h1>
            <p className="text-sm text-slate-500">
              Operating expenses, 11 standard categories, approvals, and receipt attachments
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowAdd(true)}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            <Plus className="h-4 w-4" />
            Record Expense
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

        {summary && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm border-l-4 border-l-blue-600">
              <p className="text-xs text-slate-500">Today&apos;s Expenses</p>
              <p className="mt-1 text-lg font-bold text-slate-900">
                {formatCurrency(summary.today_expenses, "TZS")}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm border-l-4 border-l-slate-700">
              <p className="text-xs text-slate-500">This Week&apos;s Expenses</p>
              <p className="mt-1 text-lg font-bold text-slate-900">
                {formatCurrency(summary.week_expenses, "TZS")}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm border-l-4 border-l-red-600">
              <p className="text-xs text-slate-500">This Month&apos;s Expenses</p>
              <p className="mt-1 text-lg font-bold text-red-700">
                {formatCurrency(summary.month_expenses, "TZS")}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm border-l-4 border-l-amber-500">
              <p className="text-xs text-slate-500">Pending Approvals</p>
              <p className="mt-1 text-lg font-bold text-amber-700">{summary.pending_approvals}</p>
            </div>
          </div>
        )}

        {/* Filter Bar */}
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search reference, payee, or description..."
              className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-700"
          >
            <option value="">All Categories ({categories.length})</option>
            {categories.map((c) => (
              <option key={c.id} value={String(c.id)}>
                {c.name}
              </option>
            ))}
          </select>
        </div>

        {/* Expenses Table */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm overflow-x-auto">
          <h2 className="text-sm font-bold text-slate-900 mb-3">Expense Ledger</h2>
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 text-slate-500">
              <tr>
                <th className="py-2">Ref</th>
                <th className="py-2">Date</th>
                <th className="py-2">Category</th>
                <th className="py-2">Payee</th>
                <th className="py-2 text-right">Amount</th>
                <th className="py-2">Status</th>
                <th className="py-2 text-right">Approval</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {expenses.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    No expenses recorded yet.
                  </td>
                </tr>
              ) : (
                expenses.map((exp) => (
                  <tr key={exp.id}>
                    <td className="py-2.5 font-mono font-semibold">{exp.reference_number}</td>
                    <td className="py-2.5 text-slate-600">{exp.expense_date}</td>
                    <td className="py-2.5 font-medium">{exp.category_name}</td>
                    <td className="py-2.5">{exp.payee_name}</td>
                    <td className="py-2.5 text-right font-bold text-red-700">
                      {formatCurrency(exp.amount, "TZS")}
                    </td>
                    <td className="py-2.5 uppercase text-[11px] font-semibold">{exp.approval_status}</td>
                    <td className="py-2.5 text-right">
                      {exp.approval_status === "pending" ? (
                        <div className="inline-flex gap-1.5">
                          <button
                            type="button"
                            onClick={() => handleReview(exp.id, "approved")}
                            className="inline-flex items-center gap-1 rounded bg-emerald-600 px-2 py-1 text-[11px] font-semibold text-white"
                          >
                            <Check className="h-3 w-3" /> Approve
                          </button>
                          <button
                            type="button"
                            onClick={() => handleReview(exp.id, "rejected")}
                            className="inline-flex items-center gap-1 rounded bg-red-600 px-2 py-1 text-[11px] font-semibold text-white"
                          >
                            <X className="h-3 w-3" /> Reject
                          </button>
                        </div>
                      ) : (
                        <span className="text-slate-400 text-[11px]">Reviewed</span>
                      )}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Add Expense Modal */}
        {showAdd && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
            <div className="w-full max-w-xl rounded-xl bg-white p-6 shadow-xl max-h-[90vh] overflow-y-auto">
              <h3 className="text-lg font-bold text-slate-900 mb-4">Record Operating Expense</h3>
              <form onSubmit={handleCreateExpense} className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Reference No.</label>
                  <input
                    value={referenceNumber}
                    onChange={(e) => setReferenceNumber(e.target.value)}
                    placeholder="Auto (e.g. EXP-1001)"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Expense Date *</label>
                  <input
                    type="date"
                    required
                    value={expenseDate}
                    onChange={(e) => setExpenseDate(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Category *</label>
                  <select
                    required
                    value={categoryId}
                    onChange={(e) => setCategoryId(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  >
                    {categories.map((c) => (
                      <option key={c.id} value={String(c.id)}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Payee / Recipient *</label>
                  <input
                    required
                    value={payeeName}
                    onChange={(e) => setPayeeName(e.target.value)}
                    placeholder="e.g. TANESCO / Landlord / Driver"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Amount (TZS) *</label>
                  <input
                    type="number"
                    step="0.01"
                    min="0.01"
                    required
                    value={amount}
                    onChange={(e) => setAmount(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Payment Method</label>
                  <select
                    value={paymentMethod}
                    onChange={(e) =>
                      setPaymentMethod(
                        e.target.value as "cash" | "bank_transfer" | "mobile_money" | "petty_cash"
                      )
                    }
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  >
                    <option value="cash">Cash</option>
                    <option value="mobile_money">Mobile Money</option>
                    <option value="bank_transfer">Bank Transfer</option>
                    <option value="petty_cash">Petty Cash</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Initial Status</label>
                  <select
                    value={approvalStatus}
                    onChange={(e) => setApprovalStatus(e.target.value as "approved" | "pending")}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  >
                    <option value="approved">Approved</option>
                    <option value="pending">Pending Approval</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Receipt Attachment</label>
                  <input
                    type="file"
                    accept="image/*,.pdf"
                    onChange={(e) => setReceiptFile(e.target.files?.[0] || null)}
                    className="w-full rounded-lg border border-slate-300 px-2 py-1.5 text-xs"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs font-medium text-slate-700 mb-1">Description</label>
                  <input
                    value={description}
                    onChange={(e) => setDescription(e.target.value)}
                    placeholder="Details of the expense..."
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div className="sm:col-span-2 flex justify-end gap-2 pt-3 border-t border-slate-200">
                  <button
                    type="button"
                    onClick={() => setShowAdd(false)}
                    className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
                  >
                    {submitting ? "Saving..." : "Save Expense"}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
