import { UserRole } from '@caregate/shared';
import type { AuthUser } from '@/lib/auth';

export const MOCK_USERS: Record<UserRole, AuthUser> = {
  [UserRole.PATIENT]: {
    id: 'usr-patient-001',
    email: 'patient@caregate.demo',
    firstName: 'Sarah',
    lastName: 'Mitchell',
    role: UserRole.PATIENT,
    phone: '+1 (555) 234-5678',
  },
  [UserRole.DOCTOR]: {
    id: 'usr-doctor-001',
    email: 'doctor@caregate.demo',
    firstName: 'James',
    lastName: 'Chen',
    role: UserRole.DOCTOR,
    phone: '+1 (555) 345-6789',
  },
  [UserRole.DIAGNOSTIC_STAFF]: {
    id: 'usr-lab-001',
    email: 'lab@caregate.demo',
    firstName: 'Maria',
    lastName: 'Rodriguez',
    role: UserRole.DIAGNOSTIC_STAFF,
    phone: '+1 (555) 456-7890',
  },
  [UserRole.PAYER_STAFF]: {
    id: 'usr-insurer-001',
    email: 'insurer@caregate.demo',
    firstName: 'David',
    lastName: 'Thompson',
    role: UserRole.PAYER_STAFF,
    phone: '+1 (555) 567-8901',
  },
  [UserRole.ADMIN]: {
    id: 'usr-admin-001',
    email: 'admin@caregate.demo',
    firstName: 'Alex',
    lastName: 'Rivera',
    role: UserRole.ADMIN,
    phone: '+1 (555) 678-9012',
  },
};

export const DEMO_PASSWORD = 'demo1234';
