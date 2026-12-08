"use client";

import React, { useCallback, useEffect, useState } from "react";
import { BarChart3, Download, Printer } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { apiFetch } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import type {
  InventoryReportData,
  ProfitAndLossData,
  PurchaseReportData,
  SalesReportData,
} from "@/types/reports";

type ReportTab = "pnl" | "sales" | "inventory" | "purchases";

export default function ReportsPage() {
  const [activeTab, setActiveTab] = useState<ReportTab>("pnl");
  const [startDate, setStartDate] = useState(() => {
    const d = new Date();
    return new Date(d.getFullYear(), d.getMonth(), 1).toISOString().slice(0, 10);
  });
  const [endDate, setEndDate] = useState(() => new Date().toISOString().slice(0, 10));

  const [pnl, setPnl] = useState<ProfitAndLossData | null>(null);
  const [salesRep, setSalesRep] = useState<SalesReportData | null>(null);
  const [invRep, setInvRep] = useState<InventoryReportData | null>(null);
  const [purchRep, setPurchRep] = useState<PurchaseReportData | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadReports = useCallback(async () => {
    setError(null);
    try {
      const qs = `start_date=${encodeURIComponent(startDate)}&end_date=${encodeURIComponent(endDate)}`;
      const [pnlRes, sRes, iRes, pRes] = await Promise.all([
        apiFetch<ProfitAndLossData>(`/reports/profit-and-loss/?${qs}`),
        apiFetch<SalesReportData>(`/reports/sales/?${qs}`),
        apiFetch<InventoryReportData>(`/reports/inventory/`),
        apiFetch<PurchaseReportData>(`/reports/purchases/?${qs}`),
      ]);
      setPnl(pnlRes);
      setSalesRep(sRes);
      setInvRep(iRes);
      setPurchRep(pRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate reports.");
    }
  }, [startDate, endDate]);

  useEffect(() => {
    loadReports();
  }, [loadReports]);

  function downloadCsv(endpoint: string) {
    const baseUrl = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000/api/v1";
    const token = typeof window !== "undefined" ? localStorage.getItem("access_token") : "";
    const sep = endpoint.includes("?") ? "&" : "?";
    const url = `${baseUrl}${endpoint}${sep}export=csv`;

    fetch(url, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    })
      .then((res) => res.blob())
      .then((blob) => {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(blob);
        a.download = `${activeTab}_report.csv`;
        a.click();
      });
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
              <BarChart3 className="h-6 w-6 text-blue-600" />
              Reports &amp; Financial Analytics
            </h1>
            <p className="text-sm text-slate-500">
              Profit &amp; Loss, sales, stock valuation, purchase summaries, CSV &amp; printable PDF
            </p>
          </div>
          <div className="flex items-center gap-2 print:hidden">
            <button
              type="button"
              onClick={() =>
                downloadCsv(
                  activeTab === "inventory"
                    ? "/reports/inventory/"
                    : activeTab === "purchases"
                    ? `/reports/purchases/?start_date=${startDate}&end_date=${endDate}`
                    : `/reports/sales/?start_date=${startDate}&end_date=${endDate}`
                )
              }
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-2 text-xs font-semibold text-slate-700 hover:bg-slate-50"
            >
              <Download className="h-4 w-4" /> Export CSV
            </button>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 rounded-lg bg-blue-600 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-700"
            >
              <Printer className="h-4 w-4" /> Print PDF
            </button>
          </div>
        </div>

        {error && (
          <div className="rounded-xl border border-red-200 bg-red-50 p-3.5 text-sm text-red-700">
            {error}
          </div>
        )}

        {/* Date Filter & Tabs */}
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm print:hidden">
          <div className="inline-flex flex-wrap rounded-lg bg-slate-100 p-1 text-xs font-semibold">
            {(
              [
                ["pnl", "Profit & Loss"],
                ["sales", "Sales Report"],
                ["inventory", "Stock Valuation"],
                ["purchases", "Purchases Report"],
              ] as [ReportTab, string][]
            ).map(([key, label]) => (
              <button
                key={key}
                type="button"
                onClick={() => setActiveTab(key)}
                className={`rounded-md px-3 py-1.5 ${
                  activeTab === key ? "bg-white text-blue-600 shadow-sm" : "text-slate-600"
                }`}
              >
                {label}
              </button>
            ))}
          </div>

          <div className="flex items-center gap-2 text-xs">
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5"
            />
            <span className="text-slate-400">to</span>
            <input
              type="date"
              value={endDate}
              onChange={(e) => setEndDate(e.target.value)}
              className="rounded-lg border border-slate-300 px-2.5 py-1.5"
            />
          </div>
        </div>

        {/* P&L Tab */}
        {activeTab === "pnl" && pnl && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
            <div className="border-b border-slate-200 pb-3">
              <h2 className="text-base font-bold text-slate-900">
                Profit &amp; Loss Statement ({pnl.start_date} to {pnl.end_date})
              </h2>
            </div>
            <div className="space-y-2.5 text-sm">
              <div className="flex justify-between py-1.5 border-b border-slate-100">
                <span className="text-slate-700 font-medium">Gross Sales Revenue</span>
                <span className="font-bold text-slate-900">
                  {formatCurrency(pnl.gross_revenue, "TZS")}
                </span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-slate-100">
                <span className="text-slate-600">Less: Cost of Goods Sold (COGS)</span>
                <span className="font-semibold text-red-700">
                  -{formatCurrency(pnl.cost_of_goods_sold, "TZS")}
                </span>
              </div>
              <div className="flex justify-between py-2 border-b border-slate-200 bg-slate-50 px-3 rounded">
                <span className="font-bold text-slate-900">
                  Gross Profit ({pnl.gross_margin_percent}%)
                </span>
                <span className="font-bold text-emerald-700">
                  {formatCurrency(pnl.gross_profit, "TZS")}
                </span>
              </div>
              <div className="flex justify-between py-1.5 border-b border-slate-100">
                <span className="text-slate-600">Less: Approved Operating Expenses</span>
                <span className="font-semibold text-red-700">
                  -{formatCurrency(pnl.operating_expenses, "TZS")}
                </span>
              </div>
              <div className="flex justify-between py-2.5 bg-blue-50 px-3 rounded text-base">
                <span className="font-bold text-blue-950">
                  Net Profit ({pnl.net_margin_percent}%)
                </span>
                <span
                  className={`font-extrabold ${
                    parseFloat(pnl.net_profit) >= 0 ? "text-emerald-700" : "text-red-700"
                  }`}
                >
                  {formatCurrency(pnl.net_profit, "TZS")}
                </span>
              </div>
            </div>
          </div>
        )}

        {/* Sales Report Tab */}
        {activeTab === "sales" && salesRep && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="text-slate-500">Gross Sales</p>
                <p className="text-base font-bold text-slate-900 mt-0.5">
                  {formatCurrency(salesRep.gross_sales, "TZS")}
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="text-slate-500">Collected Cash/Bank/Mobile</p>
                <p className="text-base font-bold text-emerald-700 mt-0.5">
                  {formatCurrency(salesRep.total_paid, "TZS")}
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="text-slate-500">Outstanding Credit</p>
                <p className="text-base font-bold text-red-700 mt-0.5">
                  {formatCurrency(salesRep.outstanding_credit, "TZS")}
                </p>
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 text-slate-500">
                  <tr>
                    <th className="py-2">Invoice</th>
                    <th className="py-2">Date</th>
                    <th className="py-2">Customer</th>
                    <th className="py-2 text-right">Total</th>
                    <th className="py-2 text-right">Balance</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {salesRep.rows.map((r) => (
                    <tr key={r.invoice_number}>
                      <td className="py-2 font-mono">{r.invoice_number}</td>
                      <td className="py-2">{r.sale_date}</td>
                      <td className="py-2">{r.customer_name}</td>
                      <td className="py-2 text-right font-semibold">
                        {formatCurrency(r.grand_total, "TZS")}
                      </td>
                      <td className="py-2 text-right font-bold text-red-700">
                        {formatCurrency(r.outstanding_balance, "TZS")}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Inventory Valuation Tab */}
        {activeTab === "inventory" && invRep && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="text-slate-500">Stock Valuation (WAC)</p>
                <p className="text-base font-bold text-slate-900 mt-0.5">
                  {formatCurrency(invRep.valuation_at_cost, "TZS")}
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="text-slate-500">Wholesale Value</p>
                <p className="text-base font-bold text-emerald-700 mt-0.5">
                  {formatCurrency(invRep.valuation_at_wholesale, "TZS")}
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="text-slate-500">Retail Value</p>
                <p className="text-base font-bold text-blue-700 mt-0.5">
                  {formatCurrency(invRep.valuation_at_retail, "TZS")}
                </p>
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 text-slate-500">
                  <tr>
                    <th className="py-2">SKU</th>
                    <th className="py-2">Product</th>
                    <th className="py-2 text-right">Stock</th>
                    <th className="py-2 text-right">WAC</th>
                    <th className="py-2 text-right">Value</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {invRep.rows.map((r) => (
                    <tr key={r.sku}>
                      <td className="py-2 font-mono">{r.sku}</td>
                      <td className="py-2 font-medium">{r.name}</td>
                      <td className="py-2 text-right">{r.current_stock}</td>
                      <td className="py-2 text-right">{formatCurrency(r.weighted_avg_cost, "TZS")}</td>
                      <td className="py-2 text-right font-bold">
                        {formatCurrency(r.stock_value, "TZS")}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}

        {/* Purchases Report Tab */}
        {activeTab === "purchases" && purchRep && (
          <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm space-y-4">
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="text-slate-500">Total Purchase Cost</p>
                <p className="text-base font-bold text-slate-900 mt-0.5">
                  {formatCurrency(purchRep.total_purchase_cost, "TZS")}
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="text-slate-500">Paid to Suppliers</p>
                <p className="text-base font-bold text-emerald-700 mt-0.5">
                  {formatCurrency(purchRep.total_paid, "TZS")}
                </p>
              </div>
              <div className="rounded-lg bg-slate-50 p-3">
                <p className="text-slate-500">Outstanding Payables</p>
                <p className="text-base font-bold text-red-700 mt-0.5">
                  {formatCurrency(purchRep.outstanding_payable, "TZS")}
                </p>
              </div>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-slate-200 text-slate-500">
                  <tr>
                    <th className="py-2">PO Ref</th>
                    <th className="py-2">Date</th>
                    <th className="py-2">Supplier</th>
                    <th className="py-2 text-right">Total Cost</th>
                    <th className="py-2 text-right">Payable</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {purchRep.rows.map((r) => (
                    <tr key={r.reference_number}>
                      <td className="py-2 font-mono">{r.reference_number}</td>
                      <td className="py-2">{r.purchase_date}</td>
                      <td className="py-2">{r.supplier_name}</td>
                      <td className="py-2 text-right font-semibold">
                        {formatCurrency(r.total_cost, "TZS")}
                      </td>
                      <td className="py-2 text-right font-bold text-red-700">
                        {formatCurrency(r.outstanding_balance, "TZS")}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
