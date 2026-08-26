import { UserRole } from '@caregate/shared';
import { ROLE_CONFIG } from '@/lib/navigation';

export interface AuthUser {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  role: UserRole;
  phone?: string | null;
}

export function getDashboardPath(role: UserRole): string {
  return ROLE_CONFIG[role]?.dashboardPath ?? '/dashboard';
}

export const ROLE_LABELS: Record<UserRole, string> = {
  [UserRole.PATIENT]: 'Patient',
  [UserRole.DOCTOR]: 'Provider',
  [UserRole.DIAGNOSTIC_STAFF]: 'Laboratory',
  [UserRole.PAYER_STAFF]: 'Insurer',
  [UserRole.ADMIN]: 'Administrator',
};
