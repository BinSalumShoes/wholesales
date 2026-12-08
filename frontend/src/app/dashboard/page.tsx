"use client";

import { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { DashboardCharts } from "@/components/dashboard/DashboardCharts";
import { apiFetch } from "@/lib/api";
import { formatCurrency, formatNumber } from "@/lib/format";
import type { DashboardSummaryResponse } from "@/types/dashboard";

export default function DashboardPage() {
  const [data, setData] = useState<DashboardSummaryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [branch, setBranch] = useState("");
  const [period, setPeriod] = useState("daily");

  const loadDashboard = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const params = new URLSearchParams();
      if (startDate) params.set("start_date", startDate);
      if (endDate) params.set("end_date", endDate);
      if (branch) params.set("branch", branch);
      if (period) params.set("period", period);
      const qs = params.toString();
      const res = await apiFetch<DashboardSummaryResponse>(
        `/dashboard/summary/${qs ? `?${qs}` : ""}`
      );
      setData(res);
      if (!startDate && res.filters.start_date) setStartDate(res.filters.start_date);
      if (!endDate && res.filters.end_date) setEndDate(res.filters.end_date);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard.");
    } finally {
      setLoading(false);
    }
  }, [startDate, endDate, branch, period]);

  useEffect(() => {
    loadDashboard();
  }, [loadDashboard]);

  const currency = data?.currency || "TZS";
  const k = data?.kpis;

  const kpiCards = k
    ? [
        { label: "Total Sales Today", value: formatCurrency(k.total_sales_today, currency), tone: "positive" },
        { label: "Total Sales This Month", value: formatCurrency(k.total_sales_month, currency), tone: "positive" },
        { label: "Total Purchases", value: formatCurrency(k.total_purchases, currency), tone: "neutral" },
        { label: "Gross Profit", value: formatCurrency(k.gross_profit, currency), tone: parseFloat(k.gross_profit) >= 0 ? "positive" : "alert" },
        { label: "Net Profit", value: formatCurrency(k.net_profit, currency), tone: parseFloat(k.net_profit) >= 0 ? "positive" : "alert" },
        { label: "Total Expenses", value: formatCurrency(k.total_expenses, currency), tone: "alert" },
        { label: "Total Inventory Value", value: formatCurrency(k.total_inventory_value, currency), tone: "neutral" },
        { label: "Number of Products", value: formatNumber(k.number_of_products), tone: "neutral" },
        { label: "Low Stock Products", value: formatNumber(k.low_stock_products), tone: k.low_stock_products > 0 ? "alert" : "positive" },
        { label: "Outstanding Customer Debts", value: formatCurrency(k.outstanding_customer_debts, currency), tone: parseFloat(k.outstanding_customer_debts) > 0 ? "alert" : "positive" },
        { label: "Outstanding Supplier Payables", value: formatCurrency(k.outstanding_supplier_payables, currency), tone: parseFloat(k.outstanding_supplier_payables) > 0 ? "alert" : "neutral" },
      ]
    : [];

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Header & Filters */}
        <div className="flex flex-col lg:flex-row lg:items-center lg:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900">Executive Dashboard</h1>
            <p className="text-sm text-slate-500">
              Real-time sales, inventory, profit, and credit overview ({currency})
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700"
            />
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700"
            />
            <select
              value={branch}
              onChange={(e) => setBranch(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="">All Branches</option>
              {data?.branches.map((b) => (
                <option key={b.id} value={String(b.id)}>
                  {b.name} ({b.code})
                </option>
              ))}
            </select>
            <select
              value={period}
              onChange={(e) => setPeriod(e.target.value)}
              className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700"
            >
              <option value="daily">Daily Trend</option>
              <option value="weekly">Weekly Trend</option>
              <option value="monthly">Monthly Trend</option>
            </select>
            <button
              type="button"
              onClick={loadDashboard}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-blue-700"
            >
              <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
              Refresh
            </button>
          </div>
        </div>

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-4 text-sm text-red-700">
            {error}
          </div>
        )}

        {/* 11 KPI Cards */}
        <section className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4 gap-4">
          {kpiCards.map((card) => {
            const accent =
              card.tone === "positive"
                ? "border-l-4 border-l-emerald-600"
                : card.tone === "alert"
                ? "border-l-4 border-l-red-600"
                : "border-l-4 border-l-blue-600";
            const textTone =
              card.tone === "positive"
                ? "text-emerald-700"
                : card.tone === "alert"
                ? "text-red-700"
                : "text-slate-900";
            return (
              <div
                key={card.label}
                className={`rounded-xl border border-slate-200 bg-white p-4 shadow-sm ${accent}`}
              >
                <p className="text-xs font-medium text-slate-500">{card.label}</p>
                <p className={`mt-2 text-lg font-bold tracking-tight ${textTone}`}>{card.value}</p>
              </div>
            );
          })}
        </section>

        {/* 6 Charts */}
        {data && <DashboardCharts charts={data.charts} />}

        {/* 5 Activity & Alert Tables */}
        {data && (
          <section className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* Recent Sales */}
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="text-sm font-bold text-slate-900 mb-3">Recent Sales</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 text-slate-500">
                    <tr>
                      <th className="py-2">Invoice</th>
                      <th className="py-2">Customer</th>
                      <th className="py-2">Date</th>
                      <th className="py-2 text-right">Total</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.tables.recent_sales.length === 0 ? (
                      <tr>
                        <td colSpan={4} className="py-6 text-center text-slate-400">
                          No sales transactions recorded yet.
                        </td>
                      </tr>
                    ) : (
                      data.tables.recent_sales.map((s) => (
                        <tr key={s.id}>
                          <td className="py-2 font-medium text-blue-600">{s.invoice_number}</td>
                          <td className="py-2">{s.customer}</td>
                          <td className="py-2 text-slate-500">{s.sale_date}</td>
                          <td className="py-2 text-right font-semibold">
                            {formatCurrency(s.grand_total, currency)}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Recent Purchases */}
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="text-sm font-bold text-slate-900 mb-3">Recent Purchases</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 text-slate-500">
                    <tr>
                      <th className="py-2">Reference</th>
                      <th className="py-2">Supplier</th>
                      <th className="py-2">Date</th>
                      <th className="py-2 text-right">Cost</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.tables.recent_purchases.length === 0 ? (
                      <tr>
                        <td colSpan={4} className="py-6 text-center text-slate-400">
                          No purchase orders recorded yet.
                        </td>
                      </tr>
                    ) : (
                      data.tables.recent_purchases.map((p) => (
                        <tr key={p.id}>
                          <td className="py-2 font-medium text-slate-900">{p.reference_number}</td>
                          <td className="py-2">{p.supplier}</td>
                          <td className="py-2 text-slate-500">{p.purchase_date}</td>
                          <td className="py-2 text-right font-semibold">
                            {formatCurrency(p.total_cost, currency)}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Low-Stock Products */}
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="text-sm font-bold text-red-700 mb-3">Low-Stock Products</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 text-slate-500">
                    <tr>
                      <th className="py-2">SKU</th>
                      <th className="py-2">Product</th>
                      <th className="py-2 text-right">Stock</th>
                      <th className="py-2 text-right">Min</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.tables.low_stock_products.length === 0 ? (
                      <tr>
                        <td colSpan={4} className="py-6 text-center text-slate-400">
                          All products are above minimum stock levels.
                        </td>
                      </tr>
                    ) : (
                      data.tables.low_stock_products.map((item) => (
                        <tr key={item.id}>
                          <td className="py-2 font-mono text-slate-600">{item.sku}</td>
                          <td className="py-2 font-medium">{item.name}</td>
                          <td className="py-2 text-right font-bold text-red-600">{item.current_stock}</td>
                          <td className="py-2 text-right text-slate-500">{item.min_stock_level}</td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Recent Expenses */}
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
              <h3 className="text-sm font-bold text-slate-900 mb-3">Recent Expenses</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 text-slate-500">
                    <tr>
                      <th className="py-2">Code</th>
                      <th className="py-2">Category</th>
                      <th className="py-2">Date</th>
                      <th className="py-2 text-right">Amount</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.tables.recent_expenses.length === 0 ? (
                      <tr>
                        <td colSpan={4} className="py-6 text-center text-slate-400">
                          No expenses recorded yet.
                        </td>
                      </tr>
                    ) : (
                      data.tables.recent_expenses.map((ex) => (
                        <tr key={ex.id}>
                          <td className="py-2 font-medium">{ex.expense_code}</td>
                          <td className="py-2">{ex.category}</td>
                          <td className="py-2 text-slate-500">{ex.expense_date}</td>
                          <td className="py-2 text-right font-semibold text-red-600">
                            {formatCurrency(ex.amount, currency)}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>

            {/* Latest Customer Payments */}
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm lg:col-span-2">
              <h3 className="text-sm font-bold text-slate-900 mb-3">Latest Customer Payments</h3>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-slate-200 text-slate-500">
                    <tr>
                      <th className="py-2">Reference</th>
                      <th className="py-2">Customer</th>
                      <th className="py-2">Date</th>
                      <th className="py-2">Method</th>
                      <th className="py-2 text-right">Amount</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {data.tables.latest_customer_payments.length === 0 ? (
                      <tr>
                        <td colSpan={5} className="py-6 text-center text-slate-400">
                          No customer payments recorded yet.
                        </td>
                      </tr>
                    ) : (
                      data.tables.latest_customer_payments.map((pay) => (
                        <tr key={pay.id}>
                          <td className="py-2 font-medium">{pay.reference}</td>
                          <td className="py-2">{pay.customer}</td>
                          <td className="py-2 text-slate-500">{pay.payment_date}</td>
                          <td className="py-2 uppercase text-slate-600">{pay.method}</td>
                          <td className="py-2 text-right font-semibold text-emerald-700">
                            {formatCurrency(pay.amount, currency)}
                          </td>
                        </tr>
                      ))
                    )}
                  </tbody>
                </table>
              </div>
            </div>
          </section>
        )}
      </div>
    </AppShell>
  );
}
