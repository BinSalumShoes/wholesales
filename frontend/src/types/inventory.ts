export interface Category {
  id: number;
  name: string;
  description: string;
  is_active: boolean;
}

export interface Unit {
  id: number;
  name: string;
  short_name: string;
  is_active: boolean;
}

export interface Product {
  id: number;
  product_code: string;
  name: string;
  sku: string;
  barcode: string | null;
  category: number | null;
  category_name: string | null;
  unit: number | null;
  unit_short_name: string | null;
  brand: string;
  description: string;
  purchase_price: string;
  wholesale_price: string;
  retail_price: string;
  weighted_avg_cost: string;
  min_stock_level: string;
  current_stock: string;
  stock_value: string;
  is_low_stock: boolean;
  expiry_date: string | null;
  status: "active" | "inactive" | "discontinued";
  is_active: boolean;
}

export interface StockMovement {
  id: number;
  product: number;
  product_name: string;
  product_sku: string;
  warehouse: number | null;
  warehouse_name: string | null;
  movement_type: string;
  quantity_in: string;
  quantity_out: string;
  previous_balance: string;
  new_balance: string;
  unit_cost: string;
  reference_number: string;
  reason: string;
  created_by_name: string | null;
  created_at: string;
}

export interface InventorySummary {
  total_products: number;
  low_stock_count: number;
  out_of_stock_count: number;
  near_expiry_count: number;
  valuation_at_cost: string;
  valuation_at_wholesale: string;
  valuation_at_retail: string;
}
