export interface RolePermissionItem {
  id: number;
  role_code: string;
  role_display: string;
  module_name: string;
  can_view: boolean;
  can_create: boolean;
  can_edit: boolean;
  can_delete: boolean;
  can_approve: boolean;
  can_export: boolean;
}

export interface AuditLogItem {
  id: number;
  actor_email: string;
  actor_role: string;
  action: string;
  resource_type: string;
  resource_id: string;
  ip_address: string | null;
  created_at: string;
}

export interface SecurityOverview {
  business_id: number;
  business_name: string;
  roles_count: number;
  roles: { code: string; label: string }[];
  audit_events_count: number;
  data_isolation: string;
}
