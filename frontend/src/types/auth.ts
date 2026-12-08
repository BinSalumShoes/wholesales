export interface BusinessSummary {
  id: number;
  name: string;
  tin_number: string;
  vrn_number: string;
  phone: string;
  email: string;
  address: string;
  region: string;
  country: string;
  default_currency: string;
  timezone: string;
  is_active: boolean;
}

export interface BranchSummary {
  id: number;
  business: number;
  name: string;
  code: string;
  region: string;
  is_main: boolean;
  is_active: boolean;
}

export interface UserProfile {
  id: number;
  full_name: string;
  email: string;
  phone: string;
  business: BusinessSummary | null;
  branch: BranchSummary | null;
  role: number | null;
  role_name: string | null;
  role_slug: string | null;
  permissions: string[];
  is_active: boolean;
  last_login: string | null;
}

export interface LoginResponse {
  access: string;
  refresh: string;
  user: UserProfile;
}
