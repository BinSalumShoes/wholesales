"use client";

import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import type { DashboardCharts as DashboardChartsData } from "@/types/dashboard";

const PIE_COLORS = ["#16a34a", "#dc2626", "#2563eb", "#0f172a", "#0891b2", "#4f46e5"];

export function DashboardCharts({ charts }: { charts: DashboardChartsData }) {
  return (
    <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
      {/* 1. Sales Trends */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-sm font-bold text-slate-900">Sales Trend</h2>
        <p className="text-xs text-slate-500 mb-4">Daily, weekly, or monthly revenue trajectory</p>
        <div className="h-64">
          {charts.sales_trends.length === 0 ? (
            <div className="h-full flex items-center justify-center text-xs text-slate-400">
              No sales recorded for the selected period.
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={charts.sales_trends}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="sales" stroke="#2563eb" strokeWidth={2.5} dot={{ r: 3 }} />
              </LineChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* 2. Purchases vs Sales */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-sm font-bold text-slate-900">Purchases vs Sales Comparison</h2>
        <p className="text-xs text-slate-500 mb-4">Total revenue compared to procurement outlay</p>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={charts.purchases_vs_sales}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="period" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="sales" name="Sales" fill="#16a34a" radius={[6, 6, 0, 0]} />
              <Bar dataKey="purchases" name="Purchases" fill="#2563eb" radius={[6, 6, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 3. Profit and Expense Analysis */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-sm font-bold text-slate-900">Profit &amp; Expense Analysis</h2>
        <p className="text-xs text-slate-500 mb-4">Gross profit, operating expenses, and net profit</p>
        <div className="h-64">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={charts.profit_and_expense}>
              <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
              <XAxis dataKey="name" tick={{ fontSize: 11 }} />
              <YAxis tick={{ fontSize: 11 }} />
              <Tooltip />
              <Bar dataKey="value" radius={[6, 6, 0, 0]}>
                {charts.profit_and_expense.map((entry, idx) => (
                  <Cell key={entry.name} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>

      {/* 4. Top 10 Selling Products */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-sm font-bold text-slate-900">Top 10 Selling Products</h2>
        <p className="text-xs text-slate-500 mb-4">Highest revenue-generating SKUs</p>
        <div className="h-64">
          {charts.top_selling_products.length === 0 ? (
            <div className="h-full flex items-center justify-center text-xs text-slate-400">
              No product sales data yet.
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.top_selling_products} layout="vertical">
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis type="number" tick={{ fontSize: 11 }} />
                <YAxis type="category" dataKey="name" width={120} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="revenue" name="Revenue" fill="#2563eb" radius={[0, 6, 6, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* 5. Best-Performing Product Categories */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-sm font-bold text-slate-900">Best-Performing Categories</h2>
        <p className="text-xs text-slate-500 mb-4">Revenue share across product categories</p>
        <div className="h-64">
          {charts.best_performing_categories.length === 0 ? (
            <div className="h-full flex items-center justify-center text-xs text-slate-400">
              No category revenue data yet.
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={charts.best_performing_categories}
                  dataKey="revenue"
                  nameKey="category"
                  cx="50%"
                  cy="50%"
                  outerRadius={85}
                  label
                >
                  {charts.best_performing_categories.map((entry, idx) => (
                    <Cell key={entry.category} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip />
                <Legend />
              </PieChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>

      {/* 6. Stock Movement Analysis */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
        <h2 className="text-sm font-bold text-slate-900">Stock Movement Analysis</h2>
        <p className="text-xs text-slate-500 mb-4">Units received (In) vs units issued/sold (Out)</p>
        <div className="h-64">
          {charts.stock_movement_analysis.length === 0 ? (
            <div className="h-full flex items-center justify-center text-xs text-slate-400">
              No stock movements recorded in this period.
            </div>
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={charts.stock_movement_analysis}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Legend />
                <Bar dataKey="stock_in" name="Stock In" fill="#16a34a" radius={[4, 4, 0, 0]} />
                <Bar dataKey="stock_out" name="Stock Out" fill="#dc2626" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </div>
      </div>
    </div>
  );
}
