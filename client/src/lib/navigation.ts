import {
  Activity,
  Bell,
  ClipboardList,
  FileText,
  FlaskConical,
  LayoutDashboard,
  Settings,
  Shield,
  Stethoscope,
  Users,
  type LucideIcon,
} from 'lucide-react';
import { UserRole } from '@caregate/shared';

export interface NavItem {
  label: string;
  href: string;
  icon: LucideIcon;
}

export interface RoleConfig {
  label: string;
  shortLabel: string;
  description: string;
  dashboardPath: string;
  navItems: NavItem[];
}

export const ROLE_CONFIG: Record<UserRole, RoleConfig> = {
  [UserRole.PATIENT]: {
    label: 'Patient',
    shortLabel: 'Patient Portal',
    description: 'Track your care journey, tests, and authorizations',
    dashboardPath: '/dashboard/patient',
    navItems: [
      { label: 'Dashboard', href: '/dashboard/patient', icon: LayoutDashboard },
      { label: 'Care Journey', href: '/dashboard/patient#journey', icon: Activity },
      { label: 'My Tests', href: '/dashboard/patient#tests', icon: FlaskConical },
      { label: 'Documents', href: '/dashboard/patient#documents', icon: FileText },
      { label: 'Notifications', href: '/dashboard/patient#notifications', icon: Bell },
    ],
  },
  [UserRole.DOCTOR]: {
    label: 'Provider',
    shortLabel: 'Provider Portal',
    description: 'Coordinate patient care and diagnostic workflows',
    dashboardPath: '/dashboard/doctor',
    navItems: [
      { label: 'Dashboard', href: '/dashboard/doctor', icon: LayoutDashboard },
      { label: 'Patients', href: '/dashboard/doctor#patients', icon: Users },
      { label: 'Coordination', href: '/dashboard/doctor#coordination', icon: Activity },
      { label: 'Prior Auth', href: '/dashboard/doctor#prior-auth', icon: ClipboardList },
      { label: 'Schedule', href: '/dashboard/doctor#schedule', icon: Stethoscope },
    ],
  },
  [UserRole.DIAGNOSTIC_STAFF]: {
    label: 'Laboratory',
    shortLabel: 'Lab Portal',
    description: 'Manage test orders, queues, and report uploads',
    dashboardPath: '/dashboard/lab',
    navItems: [
      { label: 'Dashboard', href: '/dashboard/lab', icon: LayoutDashboard },
      { label: 'Test Orders', href: '/dashboard/lab#orders', icon: ClipboardList },
      { label: 'Departments', href: '/dashboard/lab#departments', icon: FlaskConical },
      { label: 'QR Check-in', href: '/dashboard/lab#checkin', icon: Activity },
      { label: 'Reports', href: '/dashboard/lab#reports', icon: FileText },
    ],
  },
  [UserRole.PAYER_STAFF]: {
    label: 'Insurer',
    shortLabel: 'Insurer Portal',
    description: 'Review and process prior authorization requests',
    dashboardPath: '/dashboard/insurer',
    navItems: [
      { label: 'Dashboard', href: '/dashboard/insurer', icon: LayoutDashboard },
      { label: 'Auth Queue', href: '/dashboard/insurer#queue', icon: ClipboardList },
      { label: 'Analytics', href: '/dashboard/insurer#analytics', icon: Activity },
      { label: 'Policies', href: '/dashboard/insurer#policies', icon: FileText },
    ],
  },
  [UserRole.ADMIN]: {
    label: 'Admin',
    shortLabel: 'Admin Portal',
    description: 'Platform analytics, users, and system health',
    dashboardPath: '/dashboard/admin',
    navItems: [
      { label: 'Dashboard', href: '/dashboard/admin', icon: LayoutDashboard },
      { label: 'Users', href: '/dashboard/admin#users', icon: Users },
      { label: 'Analytics', href: '/dashboard/admin#analytics', icon: Activity },
      { label: 'Security', href: '/dashboard/admin#security', icon: Shield },
      { label: 'Settings', href: '/dashboard/admin#settings', icon: Settings },
    ],
  },
};

export const ROLE_SELECTION_ORDER: UserRole[] = [
  UserRole.PATIENT,
  UserRole.DOCTOR,
  UserRole.DIAGNOSTIC_STAFF,
  UserRole.PAYER_STAFF,
  UserRole.ADMIN,
];

export function getRoleIcon(role: UserRole): LucideIcon {
  switch (role) {
    case UserRole.PATIENT:
      return Users;
    case UserRole.DOCTOR:
      return Stethoscope;
    case UserRole.DIAGNOSTIC_STAFF:
      return FlaskConical;
    case UserRole.PAYER_STAFF:
      return Shield;
    case UserRole.ADMIN:
      return Settings;
    default:
      return LayoutDashboard;
  }
}
