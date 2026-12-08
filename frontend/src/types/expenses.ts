export interface ExpenseCategory {
  id: number;
  name: string;
  description: string;
  monthly_budget: string;
  is_active: boolean;
}

export interface Expense {
  id: number;
  category: number;
  category_name: string;
  reference_number: string;
  expense_date: string;
  payee_name: string;
  amount: string;
  payment_method: "cash" | "bank_transfer" | "mobile_money" | "petty_cash";
  approval_status: "pending" | "approved" | "rejected";
  description: string;
  receipt: string | null;
  created_by_name: string | null;
  approved_by_name: string | null;
  created_at: string;
}

export interface ExpenseSummary {
  today_expenses: string;
  week_expenses: string;
  month_expenses: string;
  pending_approvals: number;
}
