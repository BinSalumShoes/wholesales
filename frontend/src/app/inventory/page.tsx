"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Barcode, Boxes, Plus, Search } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { apiFetch } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import type { Category, InventorySummary, Product, StockMovement, Unit } from "@/types/inventory";

interface Paginated<T> {
  count: number;
  results: T[];
}

export default function InventoryPage() {
  const [products, setProducts] = useState<Product[]>([]);
  const [categories, setCategories] = useState<Category[]>([]);
  const [units, setUnits] = useState<Unit[]>([]);
  const [movements, setMovements] = useState<StockMovement[]>([]);
  const [summary, setSummary] = useState<InventorySummary | null>(null);

  const [search, setSearch] = useState("");
  const [categoryFilter, setCategoryFilter] = useState("");
  const [onlyLowStock, setOnlyLowStock] = useState(false);
  const [showAddModal, setShowAddModal] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  // Add Product Form State
  const [productCode, setProductCode] = useState("");
  const [name, setName] = useState("");
  const [sku, setSku] = useState("");
  const [barcode, setBarcode] = useState("");
  const [brand, setBrand] = useState("");
  const [categoryId, setCategoryId] = useState("");
  const [unitId, setUnitId] = useState("");
  const [purchasePrice, setPurchasePrice] = useState("0.00");
  const [wholesalePrice, setWholesalePrice] = useState("0.00");
  const [retailPrice, setRetailPrice] = useState("0.00");
  const [minStock, setMinStock] = useState("5.00");
  const [openingStock, setOpeningStock] = useState("0.00");
  const [expiryDate, setExpiryDate] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadData = useCallback(async () => {
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (categoryFilter) params.set("category", categoryFilter);
      if (onlyLowStock) params.set("low_stock", "true");

      const [prodRes, catRes, unitRes, movRes, sumRes] = await Promise.all([
        apiFetch<Paginated<Product>>(`/inventory/products/?${params.toString()}`),
        apiFetch<Paginated<Category>>("/inventory/categories/"),
        apiFetch<Paginated<Unit>>("/inventory/units/"),
        apiFetch<Paginated<StockMovement>>("/inventory/movements/"),
        apiFetch<InventorySummary>("/inventory/summary/"),
      ]);

      setProducts(prodRes.results || []);
      setCategories(catRes.results || []);
      setUnits(unitRes.results || []);
      setMovements(movRes.results || []);
      setSummary(sumRes);
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : "Failed to load inventory data.",
      });
    }
  }, [search, categoryFilter, onlyLowStock]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  async function handleCreateProduct(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setSubmitting(true);
    setFeedback(null);
    try {
      await apiFetch("/inventory/products/", {
        method: "POST",
        body: JSON.stringify({
          product_code: productCode.trim(),
          name: name.trim(),
          sku: sku.trim(),
          barcode: barcode.trim() || null,
          brand: brand.trim(),
          category: categoryId ? Number(categoryId) : null,
          unit: unitId ? Number(unitId) : null,
          purchase_price: purchasePrice,
          wholesale_price: wholesalePrice,
          retail_price: retailPrice,
          min_stock_level: minStock,
          opening_stock: openingStock,
          expiry_date: expiryDate || null,
          status: "active",
          is_active: true,
        }),
      });
      setFeedback({ type: "ok", text: "Product saved and opening stock ledger recorded." });
      setShowAddModal(false);
      setProductCode("");
      setName("");
      setSku("");
      setBarcode("");
      setBrand("");
      setOpeningStock("0.00");
      setExpiryDate("");
      await loadData();
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : "Could not create product.",
      });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        {/* Header */}
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
              <Boxes className="h-6 w-6 text-blue-600" />
              Inventory Management
            </h1>
            <p className="text-sm text-slate-500">
              Products, wholesale/retail pricing, stock valuation, and permanent stock ledger
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowAddModal(true)}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            <Plus className="h-4 w-4" />
            Add Product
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

        {/* Inventory Summary Cards */}
        {summary && (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm border-l-4 border-l-blue-600">
              <p className="text-xs text-slate-500">Stock Valuation (WAC Cost)</p>
              <p className="mt-1 text-lg font-bold text-slate-900">
                {formatCurrency(summary.valuation_at_cost, "TZS")}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm border-l-4 border-l-emerald-600">
              <p className="text-xs text-slate-500">Wholesale Stock Value</p>
              <p className="mt-1 text-lg font-bold text-emerald-700">
                {formatCurrency(summary.valuation_at_wholesale, "TZS")}
              </p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm border-l-4 border-l-red-600">
              <p className="text-xs text-slate-500">Low Stock Items</p>
              <p className="mt-1 text-lg font-bold text-red-700">{summary.low_stock_count}</p>
            </div>
            <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm border-l-4 border-l-slate-700">
              <p className="text-xs text-slate-500">Expiring Within 30 Days</p>
              <p className="mt-1 text-lg font-bold text-slate-900">{summary.near_expiry_count}</p>
            </div>
          </div>
        )}

        {/* Search & Filter Bar */}
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Scan/enter barcode, SKU, or product name..."
              className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            className="rounded-lg border border-slate-300 px-3 py-1.5 text-sm text-slate-700"
          >
            <option value="">All Categories</option>
            {categories.map((c) => (
              <option key={c.id} value={String(c.id)}>
                {c.name}
              </option>
            ))}
          </select>
          <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={onlyLowStock}
              onChange={(e) => setOnlyLowStock(e.target.checked)}
              className="rounded border-slate-300"
            />
            Low Stock Only
          </label>
        </div>

        {/* Products Table */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm overflow-x-auto">
          <h2 className="text-sm font-bold text-slate-900 mb-3">Products Catalogue</h2>
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 text-slate-500">
              <tr>
                <th className="py-2">SKU / Barcode</th>
                <th className="py-2">Product Name</th>
                <th className="py-2">Category</th>
                <th className="py-2 text-right">Wholesale</th>
                <th className="py-2 text-right">Retail</th>
                <th className="py-2 text-right">Stock</th>
                <th className="py-2 text-right">Value (WAC)</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {products.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-8 text-center text-slate-400">
                    No products found. Click &ldquo;Add Product&rdquo; to register your first item.
                  </td>
                </tr>
              ) : (
                products.map((p) => (
                  <tr key={p.id}>
                    <td className="py-2.5">
                      <p className="font-mono font-medium text-slate-800">{p.sku}</p>
                      {p.barcode && (
                        <p className="text-[11px] text-slate-400 flex items-center gap-1">
                          <Barcode className="h-3 w-3" /> {p.barcode}
                        </p>
                      )}
                    </td>
                    <td className="py-2.5 font-semibold text-slate-900">{p.name}</td>
                    <td className="py-2.5 text-slate-600">{p.category_name || "-"}</td>
                    <td className="py-2.5 text-right">{formatCurrency(p.wholesale_price, "TZS")}</td>
                    <td className="py-2.5 text-right">{formatCurrency(p.retail_price, "TZS")}</td>
                    <td
                      className={`py-2.5 text-right font-bold ${
                        p.is_low_stock ? "text-red-600" : "text-emerald-700"
                      }`}
                    >
                      {p.current_stock} {p.unit_short_name || ""}
                    </td>
                    <td className="py-2.5 text-right font-medium">
                      {formatCurrency(p.stock_value, "TZS")}
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Permanent Stock Movement Ledger */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm overflow-x-auto">
          <h2 className="text-sm font-bold text-slate-900 mb-3">Permanent Stock Movement Ledger</h2>
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 text-slate-500">
              <tr>
                <th className="py-2">Ref</th>
                <th className="py-2">Product</th>
                <th className="py-2">Type</th>
                <th className="py-2 text-right">In</th>
                <th className="py-2 text-right">Out</th>
                <th className="py-2 text-right">Prev</th>
                <th className="py-2 text-right">New Balance</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {movements.length === 0 ? (
                <tr>
                  <td colSpan={7} className="py-6 text-center text-slate-400">
                    No stock movements recorded yet.
                  </td>
                </tr>
              ) : (
                movements.map((m) => (
                  <tr key={m.id}>
                    <td className="py-2 font-mono">{m.reference_number}</td>
                    <td className="py-2 font-medium">{m.product_name}</td>
                    <td className="py-2 uppercase text-slate-600">{m.movement_type.replaceAll("_", " ")}</td>
                    <td className="py-2 text-right text-emerald-700 font-semibold">{m.quantity_in}</td>
                    <td className="py-2 text-right text-red-600 font-semibold">{m.quantity_out}</td>
                    <td className="py-2 text-right text-slate-500">{m.previous_balance}</td>
                    <td className="py-2 text-right font-bold">{m.new_balance}</td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Add Product Modal */}
        {showAddModal && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
            <div className="w-full max-w-2xl rounded-xl bg-white p-6 shadow-xl max-h-[90vh] overflow-y-auto">
              <h3 className="text-lg font-bold text-slate-900 mb-4">Register New Product</h3>
              <form onSubmit={handleCreateProduct} className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-sm">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Product ID / Code *</label>
                  <input
                    required
                    value={productCode}
                    onChange={(e) => setProductCode(e.target.value)}
                    placeholder="PRD-001"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">SKU *</label>
                  <input
                    required
                    value={sku}
                    onChange={(e) => setSku(e.target.value)}
                    placeholder="SKU-RICE-25KG"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div className="sm:col-span-2">
                  <label className="block text-xs font-medium text-slate-700 mb-1">Product Name *</label>
                  <input
                    required
                    value={name}
                    onChange={(e) => setName(e.target.value)}
                    placeholder="Kilombero Super Rice 25kg"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Barcode</label>
                  <input
                    value={barcode}
                    onChange={(e) => setBarcode(e.target.value)}
                    placeholder="6201234567890"
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Brand</label>
                  <input
                    value={brand}
                    onChange={(e) => setBrand(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Category</label>
                  <select
                    value={categoryId}
                    onChange={(e) => setCategoryId(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  >
                    <option value="">Select Category</option>
                    {categories.map((c) => (
                      <option key={c.id} value={String(c.id)}>
                        {c.name}
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Unit</label>
                  <select
                    value={unitId}
                    onChange={(e) => setUnitId(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  >
                    <option value="">Select Unit</option>
                    {units.map((u) => (
                      <option key={u.id} value={String(u.id)}>
                        {u.name} ({u.short_name})
                      </option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Purchase Price (TZS)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={purchasePrice}
                    onChange={(e) => setPurchasePrice(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Wholesale Price (TZS)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={wholesalePrice}
                    onChange={(e) => setWholesalePrice(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Retail Price (TZS)</label>
                  <input
                    type="number"
                    step="0.01"
                    value={retailPrice}
                    onChange={(e) => setRetailPrice(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Opening Stock</label>
                  <input
                    type="number"
                    step="0.01"
                    value={openingStock}
                    onChange={(e) => setOpeningStock(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Minimum Stock Alert</label>
                  <input
                    type="number"
                    step="0.01"
                    value={minStock}
                    onChange={(e) => setMinStock(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Expiry Date (Optional)</label>
                  <input
                    type="date"
                    value={expiryDate}
                    onChange={(e) => setExpiryDate(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-2"
                  />
                </div>
                <div className="sm:col-span-2 flex justify-end gap-2 pt-3 border-t border-slate-200">
                  <button
                    type="button"
                    onClick={() => setShowAddModal(false)}
                    className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submitting}
                    className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
                  >
                    {submitting ? "Saving..." : "Save Product"}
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
