import { UserRole } from '@caregate/shared';
import type { AuthUser } from '@/lib/auth';

export const DEMO_ACCOUNTS: Record<UserRole, string> = {
  [UserRole.PATIENT]: 'patient@caregate.demo',
  [UserRole.DOCTOR]: 'doctor@caregate.demo',
  [UserRole.DIAGNOSTIC_STAFF]: 'lab@caregate.demo',
  [UserRole.PAYER_STAFF]: 'insurer@caregate.demo',
  [UserRole.ADMIN]: 'admin@caregate.demo',
};

export const DEMO_PASSWORD = 'demo1234';

const API_ROLE_TO_FRONTEND: Record<string, UserRole> = {
  PATIENT: UserRole.PATIENT,
  PROVIDER: UserRole.DOCTOR,
  DOCTOR: UserRole.DOCTOR,
  LAB: UserRole.DIAGNOSTIC_STAFF,
  DIAGNOSTIC_STAFF: UserRole.DIAGNOSTIC_STAFF,
  INSURER: UserRole.PAYER_STAFF,
  PAYER_STAFF: UserRole.PAYER_STAFF,
  ADMIN: UserRole.ADMIN,
};

export interface ApiUser {
  id: string;
  email: string;
  first_name?: string;
  last_name?: string;
  firstName?: string;
  lastName?: string;
  phone?: string | null;
  role: { name: string } | string;
}

export function mapApiRole(name: string): UserRole {
  const mapped = API_ROLE_TO_FRONTEND[name.toUpperCase()];
  if (!mapped) {
    throw new Error(`Unknown role: ${name}`);
  }
  return mapped;
}

export function mapApiUser(user: ApiUser): AuthUser {
  const roleName = typeof user.role === 'string' ? user.role : user.role.name;
  return {
    id: user.id,
    email: user.email,
    firstName: user.firstName ?? user.first_name ?? '',
    lastName: user.lastName ?? user.last_name ?? '',
    role: mapApiRole(roleName),
    phone: user.phone,
  };
}
