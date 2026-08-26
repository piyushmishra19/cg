export interface LabOrder {
  id: string;
  patientName: string;
  testName: string;
  orderedBy: string;
  status: 'pending' | 'in_progress' | 'completed' | 'urgent';
  checkInTime?: string;
  priority: 'routine' | 'urgent' | 'stat';
}

export interface LabQueueItem {
  id: string;
  department: string;
  waiting: number;
  inProgress: number;
  completedToday: number;
}

export const labStats = {
  pendingOrders: 18,
  inProgress: 7,
  completedToday: 24,
  urgentOrders: 3,
};

export const labOrders: LabOrder[] = [
  {
    id: 'lo1',
    patientName: 'Sarah Mitchell',
    testName: 'Lipid Panel',
    orderedBy: 'Dr. James Chen',
    status: 'in_progress',
    checkInTime: '8:45 AM',
    priority: 'routine',
  },
  {
    id: 'lo2',
    patientName: 'Emily Watson',
    testName: 'Thyroid Panel (TSH, T3, T4)',
    orderedBy: 'Dr. James Chen',
    status: 'pending',
    priority: 'routine',
  },
  {
    id: 'lo3',
    patientName: 'Robert Kim',
    testName: 'Cardiac Enzymes',
    orderedBy: 'Dr. Anita Patel',
    status: 'urgent',
    checkInTime: '9:10 AM',
    priority: 'stat',
  },
  {
    id: 'lo4',
    patientName: 'Michael Torres',
    testName: 'Chest X-Ray',
    orderedBy: 'Dr. James Chen',
    status: 'completed',
    checkInTime: '7:30 AM',
    priority: 'urgent',
  },
  {
    id: 'lo5',
    patientName: 'David Nguyen',
    testName: 'Urinalysis',
    orderedBy: 'Dr. Anita Patel',
    status: 'pending',
    priority: 'routine',
  },
];

export const labQueues: LabQueueItem[] = [
  { id: 'q1', department: 'Hematology', waiting: 4, inProgress: 2, completedToday: 8 },
  { id: 'q2', department: 'Chemistry', waiting: 6, inProgress: 3, completedToday: 10 },
  { id: 'q3', department: 'Radiology', waiting: 3, inProgress: 1, completedToday: 4 },
  { id: 'q4', department: 'Microbiology', waiting: 2, inProgress: 1, completedToday: 2 },
];
