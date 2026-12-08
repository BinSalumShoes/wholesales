export interface SaleItem {
  id: number;
  product: number;
  product_name: string;
  product_sku: string;
  quantity: string;
  unit_price: string;
  cost_price: string;
  discount_amount: string;
  tax_amount: string;
  line_total: string;
}

export interface Sale {
  id: number;
  invoice_number: string;
  sale_date: string;
  customer_name: string;
  customer_phone: string;
  pricing_tier: "wholesale" | "retail";
  payment_method: "cash" | "bank_transfer" | "mobile_money" | "credit" | "mixed";
  subtotal: string;
  discount_amount: string;
  tax_amount: string;
  grand_total: string;
  amount_paid: string;
  outstanding_balance: string;
  status: "completed" | "partial" | "credit" | "voided";
  notes: string;
  salesperson_name: string | null;
  items: SaleItem[];
  created_at: string;
}
