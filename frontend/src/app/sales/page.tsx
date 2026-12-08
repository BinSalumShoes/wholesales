"use client";

import React, { useCallback, useEffect, useState } from "react";
import { Plus, Printer, Search, ShoppingCart, Trash2 } from "lucide-react";
import { AppShell } from "@/components/layout/AppShell";
import { apiFetch } from "@/lib/api";
import { formatCurrency } from "@/lib/format";
import type { Product } from "@/types/inventory";
import type { Sale } from "@/types/sales";

interface Paginated<T> {
  count: number;
  results: T[];
}

interface DraftLine {
  productId: number;
  quantity: string;
  unitPrice: string;
  discountAmount: string;
}

export default function SalesPage() {
  const [sales, setSales] = useState<Sale[]>([]);
  const [products, setProducts] = useState<Product[]>([]);
  const [search, setSearch] = useState("");
  const [unpaidOnly, setUnpaidOnly] = useState(false);
  const [showCreate, setShowCreate] = useState(false);
  const [receiptSale, setReceiptSale] = useState<Sale | null>(null);
  const [feedback, setFeedback] = useState<{ type: "ok" | "err"; text: string } | null>(null);

  // Invoice form state
  const [invoiceNumber, setInvoiceNumber] = useState("");
  const [saleDate, setSaleDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [customerName, setCustomerName] = useState("Walk-in Customer");
  const [customerPhone, setCustomerPhone] = useState("");
  const [pricingTier, setPricingTier] = useState<"wholesale" | "retail">("wholesale");
  const [paymentMethod, setPaymentMethod] = useState<"cash" | "bank_transfer" | "mobile_money" | "credit">("cash");
  const [discountAmount, setDiscountAmount] = useState("0.00");
  const [amountPaid, setAmountPaid] = useState("0.00");
  const [notes, setNotes] = useState("");
  const [lines, setLines] = useState<DraftLine[]>([]);
  const [submitting, setSubmitting] = useState(false);

  const loadSalesAndProducts = useCallback(async () => {
    try {
      const params = new URLSearchParams();
      if (search.trim()) params.set("search", search.trim());
      if (unpaidOnly) params.set("unpaid_only", "true");

      const [salesRes, prodRes] = await Promise.all([
        apiFetch<Paginated<Sale>>(`/sales/invoices/?${params.toString()}`),
        apiFetch<Paginated<Product>>("/inventory/products/?page_size=200"),
      ]);
      setSales(salesRes.results || []);
      const availProds = prodRes.results || [];
      setProducts(availProds);
      if (availProds.length > 0 && lines.length === 0) {
        setLines([
          {
            productId: availProds[0].id,
            quantity: "1",
            unitPrice: availProds[0].wholesale_price,
            discountAmount: "0.00",
          },
        ]);
      }
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : "Failed to load sales.",
      });
    }
  }, [search, unpaidOnly, lines.length]);

  useEffect(() => {
    loadSalesAndProducts();
  }, [loadSalesAndProducts]);

  function handleTierChange(nextTier: "wholesale" | "retail") {
    setPricingTier(nextTier);
    setLines((prev) =>
      prev.map((line) => {
        const prod = products.find((p) => p.id === line.productId);
        if (!prod) return line;
        return {
          ...line,
          unitPrice: nextTier === "wholesale" ? prod.wholesale_price : prod.retail_price,
        };
      })
    );
  }

  function addLine() {
    if (products.length === 0) return;
    const first = products[0];
    setLines((prev) => [
      ...prev,
      {
        productId: first.id,
        quantity: "1",
        unitPrice: pricingTier === "wholesale" ? first.wholesale_price : first.retail_price,
        discountAmount: "0.00",
      },
    ]);
  }

  function removeLine(idx: number) {
    setLines((prev) => prev.filter((_, i) => i !== idx));
  }

  const estimatedTotal = Math.max(
    0,
    lines.reduce((acc, l) => {
      const q = parseFloat(l.quantity) || 0;
      const u = parseFloat(l.unitPrice) || 0;
      const d = parseFloat(l.discountAmount) || 0;
      return acc + Math.max(0, q * u - d);
    }, 0) - (parseFloat(discountAmount) || 0)
  );

  async function handleCreateSale(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    setSubmitting(true);
    setFeedback(null);
    try {
      const created = await apiFetch<Sale>("/sales/invoices/", {
        method: "POST",
        body: JSON.stringify({
          invoice_number: invoiceNumber.trim() || `INV-${Date.now()}`,
          sale_date: saleDate,
          customer_name: customerName.trim() || "Walk-in Customer",
          customer_phone: customerPhone.trim(),
          pricing_tier: pricingTier,
          payment_method: paymentMethod,
          discount_amount: discountAmount || "0.00",
          amount_paid: amountPaid || "0.00",
          notes: notes.trim(),
          items_input: lines.map((l) => ({
            product: l.productId,
            quantity: l.quantity,
            unit_price: l.unitPrice,
            discount_amount: l.discountAmount || "0.00",
          })),
        }),
      });
      setFeedback({ type: "ok", text: `Invoice ${created.invoice_number} created and stock updated.` });
      setShowCreate(false);
      setInvoiceNumber("");
      setReceiptSale(created);
      await loadSalesAndProducts();
    } catch (err) {
      setFeedback({
        type: "err",
        text: err instanceof Error ? err.message : "Could not create sale invoice.",
      });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <AppShell>
      <div className="space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-slate-900 flex items-center gap-2">
              <ShoppingCart className="h-6 w-6 text-blue-600" />
              Sales &amp; Invoicing
            </h1>
            <p className="text-sm text-slate-500">
              Wholesale &amp; retail invoices, Cash / Bank / Mobile Money, credit balances, and receipts
            </p>
          </div>
          <button
            type="button"
            onClick={() => setShowCreate(true)}
            className="inline-flex items-center gap-2 rounded-lg bg-blue-600 px-4 py-2 text-sm font-semibold text-white hover:bg-blue-700"
          >
            <Plus className="h-4 w-4" />
            New Sale Invoice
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

        {/* Search & Filter */}
        <div className="flex flex-wrap items-center gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
          <div className="relative flex-1 min-w-[220px]">
            <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              type="search"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search invoice number, customer name or phone..."
              className="w-full rounded-lg border border-slate-300 pl-9 pr-3 py-1.5 text-sm focus:border-blue-600 focus:outline-none"
            />
          </div>
          <label className="inline-flex items-center gap-2 text-xs font-medium text-slate-700">
            <input
              type="checkbox"
              checked={unpaidOnly}
              onChange={(e) => setUnpaidOnly(e.target.checked)}
              className="rounded border-slate-300"
            />
            Unpaid / Credit Balances Only
          </label>
        </div>

        {/* Sales Invoices Table */}
        <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm overflow-x-auto">
          <h2 className="text-sm font-bold text-slate-900 mb-3">Sales History</h2>
          <table className="w-full text-left text-xs">
            <thead className="border-b border-slate-200 text-slate-500">
              <tr>
                <th className="py-2">Invoice</th>
                <th className="py-2">Date</th>
                <th className="py-2">Customer</th>
                <th className="py-2">Tier</th>
                <th className="py-2 text-right">Grand Total</th>
                <th className="py-2 text-right">Balance Due</th>
                <th className="py-2">Status</th>
                <th className="py-2 text-right">Receipt</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {sales.length === 0 ? (
                <tr>
                  <td colSpan={8} className="py-8 text-center text-slate-400">
                    No sales invoices recorded yet.
                  </td>
                </tr>
              ) : (
                sales.map((s) => (
                  <tr key={s.id}>
                    <td className="py-2.5 font-mono font-semibold text-blue-600">{s.invoice_number}</td>
                    <td className="py-2.5 text-slate-600">{s.sale_date}</td>
                    <td className="py-2.5 font-medium">{s.customer_name}</td>
                    <td className="py-2.5 capitalize">{s.pricing_tier}</td>
                    <td className="py-2.5 text-right font-semibold">{formatCurrency(s.grand_total, "TZS")}</td>
                    <td
                      className={`py-2.5 text-right font-bold ${
                        parseFloat(s.outstanding_balance) > 0 ? "text-red-600" : "text-emerald-700"
                      }`}
                    >
                      {formatCurrency(s.outstanding_balance, "TZS")}
                    </td>
                    <td className="py-2.5 uppercase text-[11px] font-semibold">{s.status}</td>
                    <td className="py-2.5 text-right">
                      <button
                        type="button"
                        onClick={() => setReceiptSale(s)}
                        className="inline-flex items-center gap-1 rounded border border-slate-300 px-2 py-1 text-[11px] font-medium hover:bg-slate-50"
                      >
                        <Printer className="h-3 w-3" /> Receipt
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>

        {/* Create Sale Modal */}
        {showCreate && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
            <div className="w-full max-w-3xl rounded-xl bg-white p-6 shadow-xl max-h-[92vh] overflow-y-auto">
              <h3 className="text-lg font-bold text-slate-900 mb-4">Create Sale Invoice</h3>
              <form onSubmit={handleCreateSale} className="space-y-4 text-sm">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-700 mb-1">Invoice No.</label>
                    <input
                      value={invoiceNumber}
                      onChange={(e) => setInvoiceNumber(e.target.value)}
                      placeholder="Auto (e.g. INV-1001)"
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-700 mb-1">Sale Date *</label>
                    <input
                      type="date"
                      required
                      value={saleDate}
                      onChange={(e) => setSaleDate(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-700 mb-1">Pricing Tier</label>
                    <select
                      value={pricingTier}
                      onChange={(e) => handleTierChange(e.target.value as "wholesale" | "retail")}
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5"
                    >
                      <option value="wholesale">Wholesale Price</option>
                      <option value="retail">Retail Price</option>
                    </select>
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-700 mb-1">Customer Name</label>
                    <input
                      value={customerName}
                      onChange={(e) => setCustomerName(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-700 mb-1">Customer Phone</label>
                    <input
                      value={customerPhone}
                      onChange={(e) => setCustomerPhone(e.target.value)}
                      placeholder="+255..."
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-700 mb-1">Payment Method</label>
                    <select
                      value={paymentMethod}
                      onChange={(e) =>
                        setPaymentMethod(
                          e.target.value as "cash" | "bank_transfer" | "mobile_money" | "credit"
                        )
                      }
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5"
                    >
                      <option value="cash">Cash</option>
                      <option value="mobile_money">Mobile Money</option>
                      <option value="bank_transfer">Bank Transfer</option>
                      <option value="credit">Credit (Unpaid)</option>
                    </select>
                  </div>
                </div>

                {/* Line Items */}
                <div className="border border-slate-200 rounded-lg p-3 space-y-2.5 bg-slate-50">
                  <div className="flex items-center justify-between">
                    <span className="text-xs font-bold text-slate-700">Invoice Items</span>
                    <button
                      type="button"
                      onClick={addLine}
                      className="text-xs font-semibold text-blue-600 hover:underline"
                    >
                      + Add Line Item
                    </button>
                  </div>
                  {lines.map((line, idx) => (
                    <div key={idx} className="grid grid-cols-12 gap-2 items-center">
                      <select
                        value={line.productId}
                        onChange={(e) => {
                          const pid = Number(e.target.value);
                          const prod = products.find((p) => p.id === pid);
                          setLines((prev) =>
                            prev.map((item, i) =>
                              i === idx
                                ? {
                                    ...item,
                                    productId: pid,
                                    unitPrice: prod
                                      ? pricingTier === "wholesale"
                                        ? prod.wholesale_price
                                        : prod.retail_price
                                      : item.unitPrice,
                                  }
                                : item
                            )
                          );
                        }}
                        className="col-span-5 rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
                      >
                        {products.map((p) => (
                          <option key={p.id} value={p.id}>
                            {p.name} (Stock: {p.current_stock})
                          </option>
                        ))}
                      </select>
                      <input
                        type="number"
                        step="0.01"
                        min="0.01"
                        value={line.quantity}
                        onChange={(e) =>
                          setLines((prev) =>
                            prev.map((item, i) => (i === idx ? { ...item, quantity: e.target.value } : item))
                          )
                        }
                        placeholder="Qty"
                        className="col-span-2 rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
                      />
                      <input
                        type="number"
                        step="0.01"
                        value={line.unitPrice}
                        onChange={(e) =>
                          setLines((prev) =>
                            prev.map((item, i) => (i === idx ? { ...item, unitPrice: e.target.value } : item))
                          )
                        }
                        placeholder="Price"
                        className="col-span-2 rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
                      />
                      <input
                        type="number"
                        step="0.01"
                        value={line.discountAmount}
                        onChange={(e) =>
                          setLines((prev) =>
                            prev.map((item, i) =>
                              i === idx ? { ...item, discountAmount: e.target.value } : item
                            )
                          )
                        }
                        placeholder="Disc"
                        className="col-span-2 rounded border border-slate-300 bg-white px-2 py-1.5 text-xs"
                      />
                      <button
                        type="button"
                        onClick={() => removeLine(idx)}
                        aria-label="Remove item"
                        className="col-span-1 text-red-600 hover:text-red-800 flex justify-center"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </div>
                  ))}
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
                  <div>
                    <label className="block text-xs font-medium text-slate-700 mb-1">Invoice Discount (TZS)</label>
                    <input
                      type="number"
                      step="0.01"
                      value={discountAmount}
                      onChange={(e) => setDiscountAmount(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5"
                    />
                  </div>
                  <div>
                    <label className="block text-xs font-medium text-slate-700 mb-1">Amount Paid (TZS)</label>
                    <input
                      type="number"
                      step="0.01"
                      value={amountPaid}
                      onChange={(e) => setAmountPaid(e.target.value)}
                      className="w-full rounded-lg border border-slate-300 px-3 py-1.5"
                    />
                  </div>
                  <div className="rounded-lg bg-slate-100 px-3 py-2 flex flex-col justify-center">
                    <span className="text-[11px] text-slate-500">Estimated Total</span>
                    <span className="text-sm font-bold text-slate-900">
                      {formatCurrency(estimatedTotal, "TZS")}
                    </span>
                  </div>
                </div>

                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">Notes</label>
                  <input
                    value={notes}
                    onChange={(e) => setNotes(e.target.value)}
                    className="w-full rounded-lg border border-slate-300 px-3 py-1.5"
                  />
                </div>

                <div className="flex justify-end gap-2 pt-3 border-t border-slate-200">
                  <button
                    type="button"
                    onClick={() => setShowCreate(false)}
                    className="rounded-lg border border-slate-300 px-4 py-2 text-xs font-semibold text-slate-700"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    disabled={submitting || lines.length === 0}
                    className="rounded-lg bg-blue-600 px-4 py-2 text-xs font-semibold text-white hover:bg-blue-700 disabled:opacity-50"
                  >
                    {submitting ? "Posting Sale..." : "Confirm & Post Sale"}
                  </button>
                </div>
              </form>
            </div>
          </div>
        )}

        {/* Printable Receipt Modal */}
        {receiptSale && (
          <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/50 p-4">
            <div className="w-full max-w-md rounded-xl bg-white p-6 shadow-xl space-y-4 text-xs">
              <div className="border-b border-dashed border-slate-300 pb-3 text-center">
                <h3 className="text-base font-bold text-slate-900">WholesalePro ERP Receipt</h3>
                <p className="text-slate-500">Invoice: {receiptSale.invoice_number}</p>
                <p className="text-slate-500">Date: {receiptSale.sale_date}</p>
                <p className="font-medium text-slate-800 mt-1">Customer: {receiptSale.customer_name}</p>
              </div>
              <div className="space-y-1.5">
                {receiptSale.items.map((item) => (
                  <div key={item.id} className="flex justify-between">
                    <span>
                      {item.product_name} × {item.quantity}
                    </span>
                    <span className="font-semibold">{formatCurrency(item.line_total, "TZS")}</span>
                  </div>
                ))}
              </div>
              <div className="border-t border-dashed border-slate-300 pt-3 space-y-1">
                <div className="flex justify-between font-bold text-sm">
                  <span>Grand Total</span>
                  <span>{formatCurrency(receiptSale.grand_total, "TZS")}</span>
                </div>
                <div className="flex justify-between text-emerald-700">
                  <span>Amount Paid</span>
                  <span>{formatCurrency(receiptSale.amount_paid, "TZS")}</span>
                </div>
                <div className="flex justify-between text-red-700 font-semibold">
                  <span>Outstanding Balance</span>
                  <span>{formatCurrency(receiptSale.outstanding_balance, "TZS")}</span>
                </div>
              </div>
              <div className="flex justify-end gap-2 pt-2 print:hidden">
                <button
                  type="button"
                  onClick={() => window.print()}
                  className="rounded-lg bg-blue-600 px-3 py-1.5 font-semibold text-white"
                >
                  Print
                </button>
                <button
                  type="button"
                  onClick={() => setReceiptSale(null)}
                  className="rounded-lg border border-slate-300 px-3 py-1.5 font-semibold text-slate-700"
                >
                  Close
                </button>
              </div>
            </div>
          </div>
        )}
      </div>
    </AppShell>
  );
}
