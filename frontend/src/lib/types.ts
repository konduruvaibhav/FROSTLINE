export type UserRole = "Administrator" | "Maintenance Manager" | "Field Technician";

export interface UserPublic {
  user_id: string;
  name: string;
  email: string;
  role: UserRole;
  organization_id: string;
  created_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in_minutes: number;
  user: UserPublic;
}

export type EquipmentStatus =
  | "Operational"
  | "Degraded"
  | "Under Maintenance"
  | "Offline";

export interface EquipmentRecord {
  equipment_id: string;
  organization_id: string;
  name: string;
  category: string;
  manufacturer: string;
  model: string;
  serial_number: string;
  installation_date: string;
  location: string;
  operating_environment: string;
  status: EquipmentStatus;
  notes?: string | null;
  is_synthetic: boolean;
  created_at: string;
  updated_at: string;
  incident_count: number;
  active_incident_count: number;
  repeat_incident_count: number;
}

export type IncidentSeverity = "Low" | "Medium" | "High" | "Critical";
export type IncidentStatus =
  | "Reported"
  | "Under Investigation"
  | "Awaiting Technician Feedback"
  | "Resolved"
  | "Reopened";

export type VerificationStatus =
  | "Unverified"
  | "Pending Follow-up"
  | "Verified Success"
  | "Verified Failed";

export interface IncidentRecord {
  incident_id: string;
  organization_id: string;
  equipment_id: string;
  equipment_name?: string | null;
  equipment_category?: string | null;
  reported_symptoms: string[];
  description: string;
  severity: IncidentSeverity;
  fault_category: string;
  status: IncidentStatus;
  reported_at: string;
  technician_id: string;
  technician_name: string;
  environmental_conditions: string;
  equipment_operating_state: string;
  investigation_notes?: string | null;
  intervention_performed?: string | null;
  resolution?: string | null;
  outcome_succeeded?: boolean | null;
  verification_status: VerificationStatus;
  recommendation_accepted?: boolean | null;
  technician_feedback?: string | null;
  hindsight_retained: boolean;
  hindsight_document_id?: string | null;
  is_repeat_incident: boolean;
  is_synthetic: boolean;
  resolved_at?: string | null;
  updated_at: string;
}

export interface RecalledMemoryItem {
  memory_id?: string | null;
  text: string;
  memory_type?: string | null;
  context?: string | null;
  occurred_start?: string | null;
  occurred_end?: string | null;
  mentioned_at?: string | null;
  document_id?: string | null;
  metadata: Record<string, unknown>;
}

export interface MemoryRecallResponse {
  success: boolean;
  bank_id: string;
  query: string;
  results: RecalledMemoryItem[];
  error?: string | null;
  latency_ms: number;
}

export interface MemoryRetainResponse {
  success: boolean;
  bank_id: string;
  document_id?: string | null;
  operation_id?: string | null;
  error?: string | null;
  latency_ms: number;
}

export interface MemoryAuditRecord {
  audit_id: string;
  organization_id: string;
  bank_id: string;
  operation: string;
  equipment_id?: string | null;
  incident_id?: string | null;
  query_or_summary: string;
  success: boolean;
  result_count: number;
  results_preview: string[];
  error?: string | null;
  latency_ms: number;
  triggered_by: string;
  timestamp: string;
}

export interface AgentStructuredResponse {
  session_id: string;
  equipment_id?: string | null;
  incident_id?: string | null;
  answer: string;
  historical_facts: string[];
  hypotheses: string[];
  recommended_checks: string[];
  failed_interventions_noted: string[];
  successful_interventions_noted: string[];
  referenced_incidents: string[];
  recalled_memories: RecalledMemoryItem[];
  hindsight_used: boolean;
  hindsight_error?: string | null;
  tool_calls_executed: string[];
  model_used: string;
  generated_at: string;
}

export interface MemoryComparisonResult {
  equipment_id: string;
  symptoms: string[];
  description: string;
  without_memory: AgentStructuredResponse;
  with_memory: AgentStructuredResponse;
  key_differences: string[];
}

export interface DashboardOverview {
  total_equipment: number;
  operational_equipment: number;
  active_incidents: number;
  resolved_incidents: number;
  repeated_incidents: number;
  pending_technician_actions: number;
  verified_resolutions: number;
  hindsight_operations_count: number;
  synthetic_records_count: number;
  recent_incidents: Array<{
    incident_id: string;
    equipment_id: string;
    equipment_name: string;
    severity: string;
    status: string;
    reported_at: string;
    technician_name: string;
    is_repeat_incident: boolean;
    is_synthetic: boolean;
  }>;
  fault_categories: Array<{
    category: string;
    count: number;
    resolved: number;
  }>;
  activity_trends: Array<{
    period: string;
    incidents: number;
    resolved: number;
    repeats: number;
  }>;
  equipment_reliability: Array<{
    equipment_id: string;
    name: string;
    category: string;
    status: string;
    total_incidents: number;
    resolved_incidents: number;
  }>;
}

export interface RepeatFailureIntervention {
  incident_id: string;
  equipment_id: string;
  same_equipment: boolean;
  symptoms: string[];
  intervention: string;
  outcome_succeeded?: boolean | null;
  verification_status: string;
  reported_at: string;
}

export interface RepeatFailureAnalysis {
  equipment_id: string;
  equipment_name: string;
  current_symptoms: string[];
  same_equipment_matches: RepeatFailureIntervention[];
  cross_equipment_matches: RepeatFailureIntervention[];
  failed_interventions: RepeatFailureIntervention[];
  successful_interventions: RepeatFailureIntervention[];
  unverified_interventions: RepeatFailureIntervention[];
  hindsight_memories: RecalledMemoryItem[];
  hindsight_error?: string | null;
  synthesis: string;
  recommended_verification_steps: string[];
}

export interface HealthStatus {
  backend: { status: string; environment: string };
  mongodb: { status: string; detail: string };
  groq: { status: string; model: string };
  hindsight: { status: string; base_url: string; detail?: string };
}
