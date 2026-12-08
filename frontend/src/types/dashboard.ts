export interface DashboardKPIs {
  total_sales_today: string;
  total_sales_month: string;
  total_purchases: string;
  gross_profit: string;
  net_profit: string;
  total_expenses: string;
  total_inventory_value: string;
  number_of_products: number;
  low_stock_products: number;
  outstanding_customer_debts: string;
  outstanding_supplier_payables: string;
}

export interface DashboardCharts {
  sales_trends: Array<{ label: string; sales: number }>;
  purchases_vs_sales: Array<{ period: string; sales: number; purchases: number }>;
  profit_and_expense: Array<{ name: string; value: number }>;
  top_selling_products: Array<{ name: string; sku: string; quantity: number; revenue: number }>;
  best_performing_categories: Array<{ category: string; revenue: number }>;
  stock_movement_analysis: Array<{ date: string; stock_in: number; stock_out: number }>;
}

export interface DashboardTables {
  recent_sales: Array<{
    id: number;
    invoice_number: string;
    customer: string;
    sale_date: string;
    grand_total: string;
    amount_paid: string;
    status: string;
  }>;
  recent_purchases: Array<{
    id: number;
    reference_number: string;
    supplier: string;
    purchase_date: string;
    total_cost: string;
    status: string;
  }>;
  recent_expenses: Array<{
    id: number;
    expense_code: string;
    category: string;
    expense_date: string;
    amount: string;
    status: string;
  }>;
  low_stock_products: Array<{
    id: number;
    sku: string;
    name: string;
    category: string;
    current_stock: string;
    min_stock_level: string;
  }>;
  latest_customer_payments: Array<{
    id: number;
    reference: string;
    customer: string;
    payment_date: string;
    method: string;
    amount: string;
  }>;
}

export interface DashboardSummaryResponse {
  currency: string;
  timezone: string;
  filters: {
    start_date: string;
    end_date: string;
    branch: string | null;
    period: string;
  };
  branches: Array<{ id: number; name: string; code: string }>;
  kpis: DashboardKPIs;
  charts: DashboardCharts;
  tables: DashboardTables;
}
