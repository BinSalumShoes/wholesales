export interface CustomerMetrics {
  total_billed: string;
  total_paid: string;
  outstanding_balance: string;
  available_credit: string;
  invoice_count: number;
}

export interface Customer {
  id: number;
  customer_code: string;
  name: string;
  phone: string;
  email: string;
  address: string;
  tax_id: string;
  preferred_tier: "wholesale" | "retail";
  credit_limit: string;
  opening_balance: string;
  notes: string;
  is_active: boolean;
  metrics: CustomerMetrics;
}

export interface SupplierMetrics {
  total_purchased: string;
  total_paid: string;
  outstanding_balance: string;
  order_count: number;
}

export interface Supplier {
  id: number;
  supplier_code: string;
  name: string;
  contact_person: string;
  phone: string;
  email: string;
  address: string;
  tax_id: string;
  payment_terms_days: number;
  credit_limit: string;
  opening_balance: string;
  notes: string;
  is_active: boolean;
  metrics: SupplierMetrics;
}

export interface StatementEntry {
  date: string;
  reference: string;
  description: string;
  debit: string;
  credit: string;
  balance: string;
}

export interface PartyStatementResponse {
  customer_id?: number;
  customer_name?: string;
  supplier_id?: number;
  supplier_name?: string;
  closing_balance: string;
  entries: StatementEntry[];
}
