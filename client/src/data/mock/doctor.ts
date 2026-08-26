export interface CoordinationPatient {
  id: string;
  name: string;
  age: number;
  stage: 'new' | 'tests_pending' | 'reports_pending' | 'review' | 'treatment' | 'insurance';
  lastActivity: string;
  priority: 'low' | 'medium' | 'high';
  testsPending?: number;
}

export interface DoctorAppointment {
  id: string;
  patientName: string;
  time: string;
  type: 'follow_up' | 'new_patient' | 'review';
  status: 'confirmed' | 'pending';
}

export const doctorStats = {
  todaysPatients: 8,
  pendingReports: 5,
  testsAwaiting: 12,
  priorAuths: 3,
};

export const coordinationPatients: CoordinationPatient[] = [
  {
    id: 'p1',
    name: 'Sarah Mitchell',
    age: 42,
    stage: 'reports_pending',
    lastActivity: '2h ago',
    priority: 'high',
    testsPending: 2,
  },
  {
    id: 'p2',
    name: 'Robert Kim',
    age: 58,
    stage: 'review',
    lastActivity: '4h ago',
    priority: 'medium',
  },
  {
    id: 'p3',
    name: 'Emily Watson',
    age: 35,
    stage: 'tests_pending',
    lastActivity: '1d ago',
    priority: 'medium',
    testsPending: 3,
  },
  {
    id: 'p4',
    name: 'Michael Torres',
    age: 67,
    stage: 'insurance',
    lastActivity: '1d ago',
    priority: 'high',
  },
  {
    id: 'p5',
    name: 'Lisa Park',
    age: 29,
    stage: 'new',
    lastActivity: '2d ago',
    priority: 'low',
  },
  {
    id: 'p6',
    name: 'David Nguyen',
    age: 51,
    stage: 'treatment',
    lastActivity: '3d ago',
    priority: 'low',
  },
];

export const doctorAppointments: DoctorAppointment[] = [
  { id: 'a1', patientName: 'Sarah Mitchell', time: '9:00 AM', type: 'review', status: 'confirmed' },
  { id: 'a2', patientName: 'Robert Kim', time: '10:30 AM', type: 'follow_up', status: 'confirmed' },
  { id: 'a3', patientName: 'Emily Watson', time: '11:15 AM', type: 'new_patient', status: 'pending' },
  { id: 'a4', patientName: 'Michael Torres', time: '2:00 PM', type: 'review', status: 'confirmed' },
  { id: 'a5', patientName: 'Lisa Park', time: '3:30 PM', type: 'new_patient', status: 'confirmed' },
];

export const stageLabels: Record<CoordinationPatient['stage'], string> = {
  new: 'New Patient',
  tests_pending: 'Tests Pending',
  reports_pending: 'Reports Pending',
  review: 'Doctor Review',
  treatment: 'Treatment Planning',
  insurance: 'Insurance Pending',
};
