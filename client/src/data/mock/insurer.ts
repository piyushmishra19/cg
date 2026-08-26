export interface PriorAuthRequest {
  id: string;
  patientName: string;
  provider: string;
  procedure: string;
  status: 'submitted' | 'under_review' | 'approved' | 'denied' | 'documentation_required';
  submittedDate: string;
  urgency: 'standard' | 'urgent';
  amount: number;
}

export const insurerStats = {
  pendingReview: 14,
  approvedToday: 8,
  deniedToday: 2,
  avgTurnaround: '1.8 days',
  approvalRate: '87%',
};

export const priorAuthRequests: PriorAuthRequest[] = [
  {
    id: 'PA-2026-0847',
    patientName: 'Michael Torres',
    provider: 'Dr. James Chen',
    procedure: 'MRI Lumbar Spine',
    status: 'under_review',
    submittedDate: '2026-08-08',
    urgency: 'standard',
    amount: 2400,
  },
  {
    id: 'PA-2026-0851',
    patientName: 'Sarah Mitchell',
    provider: 'Dr. James Chen',
    procedure: 'Physical Therapy (12 sessions)',
    status: 'documentation_required',
    submittedDate: '2026-08-12',
    urgency: 'standard',
    amount: 1800,
  },
  {
    id: 'PA-2026-0855',
    patientName: 'Robert Kim',
    provider: 'Dr. Anita Patel',
    procedure: 'Cardiac Catheterization',
    status: 'submitted',
    submittedDate: '2026-08-14',
    urgency: 'urgent',
    amount: 8500,
  },
  {
    id: 'PA-2026-0839',
    patientName: 'Emily Watson',
    provider: 'Dr. James Chen',
    procedure: 'CT Abdomen with Contrast',
    status: 'approved',
    submittedDate: '2026-08-05',
    urgency: 'standard',
    amount: 1200,
  },
  {
    id: 'PA-2026-0842',
    patientName: 'Lisa Park',
    provider: 'Dr. Anita Patel',
    procedure: 'Specialist Referral — Endocrinology',
    status: 'denied',
    submittedDate: '2026-08-06',
    urgency: 'standard',
    amount: 350,
  },
];

export const authTrend = [
  { month: 'Mar', approved: 142, denied: 18 },
  { month: 'Apr', approved: 156, denied: 22 },
  { month: 'May', approved: 168, denied: 15 },
  { month: 'Jun', approved: 175, denied: 20 },
  { month: 'Jul', approved: 189, denied: 17 },
  { month: 'Aug', approved: 98, denied: 9 },
];
