export enum UserRole {
  PATIENT = 'PATIENT',
  DOCTOR = 'DOCTOR',
  DIAGNOSTIC_STAFF = 'DIAGNOSTIC_STAFF',
  PAYER_STAFF = 'PAYER_STAFF',
  ADMIN = 'ADMIN',
}

export enum CareJourneyStep {
  CONSULTATION = 'CONSULTATION',
  TESTS_ORDERED = 'TESTS_ORDERED',
  DIAGNOSTICS = 'DIAGNOSTICS',
  REPORTS_READY = 'REPORTS_READY',
  DOCTOR_REVIEW = 'DOCTOR_REVIEW',
  TREATMENT = 'TREATMENT',
}

export enum StepStatus {
  COMPLETED = 'COMPLETED',
  IN_PROGRESS = 'IN_PROGRESS',
  PENDING = 'PENDING',
  BLOCKED = 'BLOCKED',
}

export enum TestOrderStatus {
  PENDING = 'PENDING',
  IN_PROGRESS = 'IN_PROGRESS',
  COMPLETED = 'COMPLETED',
  CANCELLED = 'CANCELLED',
}

export enum ReportStatus {
  UPLOADED = 'UPLOADED',
  PROCESSING = 'PROCESSING',
  SUMMARIZED = 'SUMMARIZED',
  REVIEWED = 'REVIEWED',
}

export enum PriorAuthStatus {
  DRAFT = 'DRAFT',
  PREPARING = 'PREPARING',
  VALIDATION_REQUIRED = 'VALIDATION_REQUIRED',
  READY_TO_SUBMIT = 'READY_TO_SUBMIT',
  SUBMITTED = 'SUBMITTED',
  UNDER_REVIEW = 'UNDER_REVIEW',
  APPROVED = 'APPROVED',
  DENIED = 'DENIED',
  APPEAL_REQUIRED = 'APPEAL_REQUIRED',
}

export enum CoordinationStage {
  NEW_PATIENT = 'NEW_PATIENT',
  TESTS_PENDING = 'TESTS_PENDING',
  REPORTS_PENDING = 'REPORTS_PENDING',
  DOCTOR_REVIEW = 'DOCTOR_REVIEW',
  TREATMENT_PLANNING = 'TREATMENT_PLANNING',
  INSURANCE_PENDING = 'INSURANCE_PENDING',
  COMPLETED = 'COMPLETED',
}

export enum NotificationType {
  REPORT_READY = 'REPORT_READY',
  DOCTOR_REVIEW = 'DOCTOR_REVIEW',
  PA_SUBMITTED = 'PA_SUBMITTED',
  PA_DOCUMENTATION_REQUIRED = 'PA_DOCUMENTATION_REQUIRED',
  PA_APPROVED = 'PA_APPROVED',
  PA_DENIED = 'PA_DENIED',
  TEST_COMPLETED = 'TEST_COMPLETED',
  GENERAL = 'GENERAL',
}

export enum ActivityType {
  CONSULTATION = 'CONSULTATION',
  TEST_ORDERED = 'TEST_ORDERED',
  CHECK_IN = 'CHECK_IN',
  TEST_COMPLETED = 'TEST_COMPLETED',
  REPORT_UPLOADED = 'REPORT_UPLOADED',
  AI_SUMMARY = 'AI_SUMMARY',
  DOCTOR_REVIEW = 'DOCTOR_REVIEW',
  PA_CREATED = 'PA_CREATED',
  PA_SUBMITTED = 'PA_SUBMITTED',
  PA_APPROVED = 'PA_APPROVED',
  PA_DENIED = 'PA_DENIED',
  STATUS_CHANGE = 'STATUS_CHANGE',
}

export interface ApiResponse<T = unknown> {
  success: boolean;
  data?: T;
  error?: string;
  message?: string;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
  totalPages: number;
}

export interface JwtPayload {
  userId: string;
  email: string;
  role: UserRole;
}

export interface AISummaryResult {
  keyFindings: string[];
  abnormalValues: string[];
  observations: string[];
  clinicalSignificance: string;
  questionsForReview: string[];
  disclaimer: string;
}

export interface PAAssistantResult {
  clinicalSummary: string;
  medicalNecessity: string;
  supportingEvidence: string[];
  requiredDocuments: string[];
  missingInformation: string[];
  recommendedNextStep: string;
  disclaimer: string;
}
