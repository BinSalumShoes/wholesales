export interface PurchaseItem {
  id: number;
  product: number;
  product_name: string;
  product_sku: string;
  quantity_ordered: string;
  quantity_received: string;
  unit_cost: string;
  discount_amount: string;
  tax_amount: string;
  line_total: string;
}

export interface Purchase {
  id: number;
  reference_number: string;
  supplier_invoice_number: string;
  supplier_name: string;
  supplier_phone: string;
  purchase_date: string;
  expected_delivery_date: string | null;
  payment_method: "cash" | "bank_transfer" | "mobile_money" | "credit";
  subtotal: string;
  additional_costs: string;
  discount_amount: string;
  tax_amount: string;
  total_cost: string;
  amount_paid: string;
  outstanding_balance: string;
  status: "pending" | "partial_received" | "received" | "cancelled";
  notes: string;
  created_by_name: string | null;
  items: PurchaseItem[];
  created_at: string;
}
