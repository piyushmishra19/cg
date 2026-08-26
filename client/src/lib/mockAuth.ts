import { UserRole } from '@caregate/shared';
import type { AuthUser } from '@/lib/auth';
import { MOCK_USERS } from '@/data/mock/users';
import { ROLE_CONFIG } from '@/lib/navigation';

const SESSION_KEY = 'caregate_mock_session';

export function getDashboardPath(role: UserRole): string {
  return ROLE_CONFIG[role]?.dashboardPath ?? '/dashboard';
}

export function saveMockSession(user: AuthUser): void {
  localStorage.setItem(SESSION_KEY, JSON.stringify(user));
}

export function loadMockSession(): AuthUser | null {
  try {
    const raw = localStorage.getItem(SESSION_KEY);
    if (!raw) return null;
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
}

export function clearMockSession(): void {
  localStorage.removeItem(SESSION_KEY);
}

export function mockLoginByEmail(email: string): AuthUser | null {
  const normalized = email.toLowerCase().trim();
  const roleMap: Record<string, UserRole> = {
    'patient@caregate.demo': UserRole.PATIENT,
    'doctor@caregate.demo': UserRole.DOCTOR,
    'lab@caregate.demo': UserRole.DIAGNOSTIC_STAFF,
    'diagnostic@caregate.demo': UserRole.DIAGNOSTIC_STAFF,
    'insurer@caregate.demo': UserRole.PAYER_STAFF,
    'payer@caregate.demo': UserRole.PAYER_STAFF,
    'admin@caregate.demo': UserRole.ADMIN,
  };

  const role = roleMap[normalized];
  if (!role) return null;

  return MOCK_USERS[role];
}

export function mockLoginByRole(role: UserRole): AuthUser {
  return MOCK_USERS[role];
}
