import type { PortalDashboard } from '@/hooks/usePortalDashboard';
import type { ApiUser } from '@/lib/roles';
import { http } from '@/services/http';

export interface Paginated<T> {
  items: T[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface TokenPayload {
  token: string;
  user: ApiUser;
}

export interface DiagnosticTest {
  id: string;
  diagnostic_order_id: string;
  test_name: string;
  test_code?: string | null;
  status: string;
  scheduled_at?: string | null;
  completed_at?: string | null;
  report_id?: string | null;
}

export interface DiagnosticOrder {
  id: string;
  order_number: string;
  qr_token: string;
  qr_expires_at?: string | null;
  qr_expired?: boolean;
  checked_in_at?: string | null;
  patient_id: string;
  provider_id: string;
  laboratory_id: string;
  patient_name?: string | null;
  provider_name?: string | null;
  laboratory_name?: string | null;
  status: string;
  priority: string;
  notes?: string | null;
  ordered_at: string;
  tests: DiagnosticTest[];
}

export interface PatientDirectoryItem {
  id: string;
  first_name: string;
  last_name: string;
  email: string;
  coordination_stage: string;
}

export interface DiagnosticCatalogItem {
  test_code: string;
  test_name: string;
  department: string;
}

export interface AuthorizationRecord {
  id: string;
  authorization_number: string;
  patient_id: string;
  provider_id: string;
  insurer_id: string;
  patient_name?: string | null;
  provider_name?: string | null;
  insurer_name?: string | null;
  procedure: string;
  status: string;
  priority: string;
  clinical_notes?: string | null;
  estimated_cost?: number | null;
  submitted_at?: string | null;
  decided_at?: string | null;
  reviewed_at?: string | null;
  decision_notes?: string | null;
  evidence: Array<{
    id: string;
    evidence_type: string;
    description: string;
    source?: string | null;
    report_id?: string | null;
    diagnostic_order_id?: string | null;
  }>;
}

export interface ProcedureCatalogItem {
  code: string;
  name: string;
  typical_cost?: number | null;
}

export interface InsurerDirectoryItem {
  id: string;
  name: string;
  code: string;
}

export interface ReportRecord {
  id: string;
  diagnostic_test_id: string;
  patient_id: string;
  laboratory_id: string;
  file_name: string;
  content_type?: string | null;
  file_size_bytes?: number | null;
  status: string;
  summary?: string | null;
}

export interface NotificationRecord {
  id: string;
  user_id?: string;
  type?: string;
  title: string;
  message: string;
  link?: string | null;
  is_read?: boolean;
  isRead?: boolean;
  created_at?: string;
}

export interface AuditLogRecord {
  id: string;
  user_id?: string | null;
  action: string;
  entity_type: string;
  entity_id?: string | null;
  details?: string | null;
  created_at: string;
}

export interface AiSource {
  title: string;
  source_type: string;
  source_id?: string | null;
  excerpt: string;
  score: number;
  document_id: string;
  chunk_id: string;
}

export interface AiAdvisoryResponse {
  generated_response: string;
  known_facts: string[];
  retrieved_information: string[];
  generated_summary: string;
  sources: AiSource[];
  confidence: string;
  timestamp: string;
  provider: string;
  model: string;
  embedding_provider: string;
  embedding_model: string;
  audit_id: string;
  advisory_notice: string;
  evidence_available: boolean;
  findings?: string[] | null;
  missing_information?: string[] | null;
  follow_up_questions?: string[] | null;
  evidence_found?: string[] | null;
  evidence_missing?: string[] | null;
  questions_for_provider?: string[] | null;
  decision?: string | null;
}

export const caregateApi = {
  health() {
    return http.get<{ status: string; service: string; database: boolean }>('/health');
  },

  auth: {
    login(email: string, password: string) {
      return http.post<TokenPayload>('/auth/login', { email, password });
    },
    register(body: {
      email: string;
      password: string;
      first_name: string;
      last_name: string;
      role: string;
      phone?: string;
    }) {
      return http.post<TokenPayload>('/auth/register', body);
    },
    me() {
      return http.get<ApiUser>('/auth/me');
    },
  },

  dashboard: {
    get() {
      return http.get<PortalDashboard>('/dashboard');
    },
  },

  patients: {
    list(page = 1, pageSize = 50) {
      return http.get<Paginated<PatientDirectoryItem>>(`/patients?page=${page}&page_size=${pageSize}`);
    },
    get(id: string) {
      return http.get<Record<string, unknown>>(`/patients/${id}`);
    },
  },

  catalog: {
    list() {
      return http.get<DiagnosticCatalogItem[]>('/diagnostic-catalog');
    },
  },

  orders: {
    list(page = 1, pageSize = 20) {
      return http.get<Paginated<DiagnosticOrder>>(`/diagnostic-orders?page=${page}&page_size=${pageSize}`);
    },
    get(id: string) {
      return http.get<DiagnosticOrder>(`/diagnostic-orders/${id}`);
    },
    create(body: {
      patient_id: string;
      priority?: string;
      notes?: string;
      tests: Array<{ test_name: string; test_code?: string }>;
    }) {
      return http.post<DiagnosticOrder>('/diagnostic-orders', body);
    },
    lookupQr(token: string) {
      return http.get<DiagnosticOrder>(`/diagnostic-orders/by-qr/${encodeURIComponent(token)}`);
    },
    checkIn(token: string) {
      return http.post<DiagnosticOrder>(`/diagnostic-orders/by-qr/${encodeURIComponent(token)}/check-in`);
    },
  },

  tests: {
    updateStatus(id: string, status: string) {
      return http.patch<DiagnosticTest>(`/diagnostic-tests/${id}/status`, { status });
    },
    uploadReport(id: string, file: File) {
      const form = new FormData();
      form.append('file', file);
      return http.postForm<ReportRecord>(`/diagnostic-tests/${id}/report`, form);
    },
  },

  reports: {
    list(page = 1, pageSize = 20) {
      return http.get<Paginated<ReportRecord>>(`/reports?page=${page}&page_size=${pageSize}`);
    },
    get(id: string) {
      return http.get<ReportRecord>(`/reports/${id}`);
    },
    async download(id: string, fileName: string) {
      const blob = await http.getBlob(`/reports/${id}/file`);
      const url = URL.createObjectURL(blob);
      const link = document.createElement('a');
      link.href = url;
      link.download = fileName;
      link.click();
      URL.revokeObjectURL(url);
    },
  },

  authorizations: {
    list(page = 1, pageSize = 20) {
      return http.get<Paginated<AuthorizationRecord>>(`/authorizations?page=${page}&page_size=${pageSize}`);
    },
    get(id: string) {
      return http.get<AuthorizationRecord>(`/authorizations/${id}`);
    },
    create(body: {
      patient_id: string;
      procedure: string;
      clinical_notes?: string;
      insurer_id?: string;
      priority?: string;
      estimated_cost?: number;
    }) {
      return http.post<AuthorizationRecord>('/authorizations', body);
    },
    update(id: string, body: Record<string, unknown>) {
      return http.patch<AuthorizationRecord>(`/authorizations/${id}`, body);
    },
    attachEvidence(id: string, body: {
      evidence_type: string;
      description: string;
      report_id?: string;
      diagnostic_order_id?: string;
    }) {
      return http.post<AuthorizationRecord>(`/authorizations/${id}/evidence`, body);
    },
    submit(id: string) {
      return http.post<AuthorizationRecord>(`/authorizations/${id}/submit`);
    },
    catalog() {
      return http.get<ProcedureCatalogItem[]>('/authorization-catalog');
    },
  },

  insurers: {
    list() {
      return http.get<InsurerDirectoryItem[]>('/insurers');
    },
  },

  insurerAuth: {
    list(page = 1, pageSize = 20) {
      return http.get<Paginated<AuthorizationRecord>>(`/insurer/authorizations?page=${page}&page_size=${pageSize}`);
    },
    get(id: string) {
      return http.get<AuthorizationRecord>(`/insurer/authorizations/${id}`);
    },
    review(id: string) {
      return http.post<AuthorizationRecord>(`/insurer/authorizations/${id}/review`);
    },
    approve(id: string, notes?: string) {
      return http.post<AuthorizationRecord>(`/insurer/authorizations/${id}/approve`, { notes });
    },
    deny(id: string, reason: string) {
      return http.post<AuthorizationRecord>(`/insurer/authorizations/${id}/deny`, { reason });
    },
    requestInfo(id: string, message: string) {
      return http.post<AuthorizationRecord>(`/insurer/authorizations/${id}/request-info`, { message });
    },
  },

  notifications: {
    list(page = 1, pageSize = 20) {
      return http.get<Paginated<NotificationRecord>>(
        `/notifications?page=${page}&page_size=${pageSize}`,
      );
    },
    markRead(id: string) {
      return http.patch<NotificationRecord>(`/notifications/${id}/read`);
    },
  },

  audit: {
    list(page = 1, pageSize = 50) {
      return http.get<Paginated<AuditLogRecord>>(`/audit-logs?page=${page}&page_size=${pageSize}`);
    },
  },

  ai: {
    status() {
      return http.get<{
        configured_provider: string;
        active_provider: string;
        model: string;
        advisory_only: boolean;
        autonomous_decisions: boolean;
      }>('/ai/status');
    },
    summarizePatient(body: { patient_id?: string; question?: string } = {}) {
      return http.post<AiAdvisoryResponse>('/ai/summarize-patient', body);
    },
    diagnosticAssistant(body: {
      question: string;
      patient_id?: string;
      diagnostic_order_id?: string;
    }) {
      return http.post<AiAdvisoryResponse>('/ai/diagnostic-assistant', body);
    },
    priorAuthorizationAssistant(body: { authorization_id: string; question?: string }) {
      return http.post<AiAdvisoryResponse>('/ai/prior-authorization-assistant', body);
    },
    retrieve(body: { query: string; patient_id?: string; documents?: Array<{ title?: string; content: string }> }) {
      return http.post<AiAdvisoryResponse>('/ai/retrieve', body);
    },
  },
};

