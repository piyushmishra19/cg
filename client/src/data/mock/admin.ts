export interface SystemMetric {
  label: string;
  value: string | number;
  change: string;
  trend: 'up' | 'down' | 'neutral';
}

export interface RecentActivity {
  id: string;
  action: string;
  user: string;
  timestamp: string;
  type: 'user' | 'system' | 'security';
}

export const adminStats: SystemMetric[] = [
  { label: 'Total Patients', value: '2,847', change: '+12%', trend: 'up' },
  { label: 'Active Care Journeys', value: 342, change: '+8%', trend: 'up' },
  { label: 'Pending Tests', value: 89, change: '-5%', trend: 'down' },
  { label: 'Reports Processed', value: '1,204', change: '+15%', trend: 'up' },
  { label: 'Active Authorizations', value: 67, change: '+3%', trend: 'up' },
  { label: 'Approval Rate', value: '87%', change: '+2%', trend: 'up' },
];

export const platformHealth = {
  uptime: '99.97%',
  apiLatency: '124ms',
  activeUsers: 156,
  errorRate: '0.03%',
};

export const recentActivity: RecentActivity[] = [
  {
    id: '1',
    action: 'New patient registered',
    user: 'Sarah Mitchell',
    timestamp: '10 min ago',
    type: 'user',
  },
  {
    id: '2',
    action: 'Prior auth approved',
    user: 'System (PA-2026-0839)',
    timestamp: '25 min ago',
    type: 'system',
  },
  {
    id: '3',
    action: 'Lab report uploaded',
    user: 'Maria Rodriguez',
    timestamp: '1 hour ago',
    type: 'user',
  },
  {
    id: '4',
    action: 'Failed login attempt blocked',
    user: 'Security Monitor',
    timestamp: '2 hours ago',
    type: 'security',
  },
  {
    id: '5',
    action: 'Doctor review completed',
    user: 'Dr. James Chen',
    timestamp: '3 hours ago',
    type: 'user',
  },
];

export const userDistribution = [
  { role: 'Patients', count: 2450, percentage: 72 },
  { role: 'Providers', count: 186, percentage: 5 },
  { role: 'Lab Staff', count: 94, percentage: 3 },
  { role: 'Insurers', count: 42, percentage: 1 },
  { role: 'Admins', count: 12, percentage: 0.4 },
];

export const monthlyGrowth = [
  { month: 'Mar', users: 2100 },
  { month: 'Apr', users: 2280 },
  { month: 'May', users: 2450 },
  { month: 'Jun', users: 2590 },
  { month: 'Jul', users: 2720 },
  { month: 'Aug', users: 2847 },
];
