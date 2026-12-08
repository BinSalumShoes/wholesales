export interface SalesReportRow {
  invoice_number: string;
  sale_date: string;
  customer_name: string;
  pricing_tier: string;
  payment_method: string;
  grand_total: string;
  amount_paid: string;
  outstanding_balance: string;
  status: string;
}

export interface SalesReportData {
  start_date: string;
  end_date: string;
  total_invoices: number;
  gross_sales: string;
  total_paid: string;
  outstanding_credit: string;
  total_discount: string;
  rows: SalesReportRow[];
}

export interface InventoryReportRow {
  sku: string;
  name: string;
  category: string;
  current_stock: string;
  weighted_avg_cost: string;
  stock_value: string;
  wholesale_price: string;
  retail_price: string;
}

export interface InventoryReportData {
  total_products: number;
  low_stock_items: number;
  expiring_within_30_days: number;
  valuation_at_cost: string;
  valuation_at_wholesale: string;
  valuation_at_retail: string;
  rows: InventoryReportRow[];
}

export interface PurchaseReportRow {
  reference_number: string;
  purchase_date: string;
  supplier_name: string;
  status: string;
  total_cost: string;
  amount_paid: string;
  outstanding_balance: string;
}

export interface PurchaseReportData {
  start_date: string;
  end_date: string;
  total_orders: number;
  total_purchase_cost: string;
  total_paid: string;
  outstanding_payable: string;
  rows: PurchaseReportRow[];
}

export interface ProfitAndLossData {
  start_date: string;
  end_date: string;
  gross_revenue: string;
  discounts_given: string;
  cost_of_goods_sold: string;
  gross_profit: string;
  gross_margin_percent: string;
  operating_expenses: string;
  net_profit: string;
  net_margin_percent: string;
}
