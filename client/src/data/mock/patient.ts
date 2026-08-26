export interface CareJourneyStep {
  id: string;
  label: string;
  status: 'completed' | 'in_progress' | 'pending';
  date?: string;
  description?: string;
}

export interface PatientTest {
  id: string;
  name: string;
  lab: string;
  status: 'scheduled' | 'in_progress' | 'completed' | 'cancelled';
  orderedDate: string;
  resultDate?: string;
}

export interface PatientNotification {
  id: string;
  title: string;
  message: string;
  time: string;
  read: boolean;
  type: 'info' | 'success' | 'warning';
}

export const patientStats = {
  activeJourneys: 1,
  pendingTests: 2,
  reportsAvailable: 1,
  authorizations: 1,
};

export const careJourneySteps: CareJourneyStep[] = [
  {
    id: '1',
    label: 'Consultation',
    status: 'completed',
    date: '2026-08-10',
    description: 'Initial visit with Dr. Chen',
  },
  {
    id: '2',
    label: 'Tests Ordered',
    status: 'completed',
    date: '2026-08-10',
    description: 'CBC, Lipid Panel, HbA1c',
  },
  {
    id: '3',
    label: 'Diagnostics',
    status: 'in_progress',
    date: '2026-08-15',
    description: 'Lab visit scheduled at Metro Diagnostics',
  },
  {
    id: '4',
    label: 'Reports Ready',
    status: 'pending',
    description: 'Awaiting lab results',
  },
  {
    id: '5',
    label: 'Doctor Review',
    status: 'pending',
    description: 'Follow-up consultation',
  },
  {
    id: '6',
    label: 'Treatment Plan',
    status: 'pending',
    description: 'Personalized care plan',
  },
];

export const patientTests: PatientTest[] = [
  {
    id: 't1',
    name: 'Complete Blood Count (CBC)',
    lab: 'Metro Diagnostics',
    status: 'completed',
    orderedDate: '2026-08-10',
    resultDate: '2026-08-14',
  },
  {
    id: 't2',
    name: 'Lipid Panel',
    lab: 'Metro Diagnostics',
    status: 'in_progress',
    orderedDate: '2026-08-10',
  },
  {
    id: 't3',
    name: 'HbA1c',
    lab: 'Metro Diagnostics',
    status: 'scheduled',
    orderedDate: '2026-08-10',
  },
];

export const patientNotifications: PatientNotification[] = [
  {
    id: 'n1',
    title: 'Report Available',
    message: 'Your CBC results are ready for review.',
    time: '2 hours ago',
    read: false,
    type: 'success',
  },
  {
    id: 'n2',
    title: 'Lab Appointment Reminder',
    message: 'Lipid Panel scheduled for Aug 15 at 9:00 AM.',
    time: '1 day ago',
    read: false,
    type: 'info',
  },
  {
    id: 'n3',
    title: 'Prior Auth Update',
    message: 'MRI authorization is under review by your insurer.',
    time: '3 days ago',
    read: true,
    type: 'warning',
  },
];

export const priorAuthSummary = {
  procedure: 'MRI Lumbar Spine',
  status: 'under_review' as const,
  submittedDate: '2026-08-08',
  insurer: 'HealthFirst Insurance',
  referenceId: 'PA-2026-0847',
};
