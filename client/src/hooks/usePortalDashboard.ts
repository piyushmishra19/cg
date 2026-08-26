import { useCallback, useEffect, useState } from 'react';
import { caregateApi } from '@/services/api';

export interface PortalDashboard {
  role: string;
  patient?: {
    stats: {
      activeJourneys: number;
      pendingTests: number;
      reportsAvailable: number;
      authorizations: number;
    };
    careJourneySteps: Array<{
      id: string;
      label: string;
      status: 'completed' | 'in_progress' | 'pending';
      date?: string;
      description?: string;
    }>;
    tests: Array<{
      id: string;
      name: string;
      lab: string;
      status: string;
      orderedDate: string;
      resultDate?: string;
      reportId?: string | null;
      orderId?: string | null;
      qrToken?: string | null;
    }>;
    notifications: Array<{
      id: string;
      title: string;
      message: string;
      time: string;
      read: boolean;
      type: 'info' | 'success' | 'warning';
    }>;
    priorAuthSummary?: {
      procedure: string;
      status: string;
      submittedDate?: string;
      insurer: string;
      referenceId: string;
    } | null;
    qrToken?: string | null;
  };
  provider?: {
    stats: {
      todaysPatients: number;
      pendingReports: number;
      testsAwaiting: number;
      priorAuths: number;
    };
    appointments: Array<{
      id: string;
      patientName: string;
      time: string;
      type: 'follow_up' | 'new_patient' | 'review';
      status: 'confirmed' | 'pending';
    }>;
    coordinationPatients: Array<{
      id: string;
      name: string;
      age: number;
      stage: 'new' | 'tests_pending' | 'reports_pending' | 'review' | 'treatment' | 'insurance';
      lastActivity: string;
      priority: 'low' | 'medium' | 'high';
      testsPending?: number;
    }>;
  };
  lab?: {
    stats: {
      pendingOrders: number;
      inProgress: number;
      completedToday: number;
      urgentOrders: number;
    };
    orders: Array<{
      id: string;
      patientName: string;
      testName: string;
      orderedBy: string;
      status: string;
      checkInTime?: string;
      priority: 'routine' | 'urgent' | 'stat';
      qrToken: string;
    }>;
    queues: Array<{
      id: string;
      department: string;
      waiting: number;
      inProgress: number;
      completedToday: number;
    }>;
  };
  insurer?: {
    stats: {
      pendingReview: number;
      approvedToday: number;
      deniedToday: number;
      avgTurnaround: string;
      approvalRate: string;
    };
    requests: Array<{
      id: string;
      authorizationId?: string;
      patientName: string;
      provider: string;
      procedure: string;
      status: string;
      submittedDate: string;
      urgency: 'standard' | 'urgent';
      amount: number;
    }>;
    authTrend: Array<{ month: string; approved: number; denied: number }>;
  };
  admin?: {
    stats: Array<{ label: string; value: string | number; change: string; trend: 'up' | 'down' | 'neutral' }>;
    monthlyGrowth: Array<{ month: string; users: number }>;
    userDistribution: Array<{ role: string; count: number; percentage: number }>;
    platformHealth: {
      uptime: string;
      apiLatency: string;
      activeUsers: number;
      errorRate: string;
    };
    recentActivity: Array<{
      id: string;
      action: string;
      user: string;
      timestamp: string;
      type: string;
    }>;
  };
}

export function usePortalDashboard() {
  const [data, setData] = useState<PortalDashboard | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState('');

  const reload = useCallback(async () => {
    setIsLoading(true);
    setError('');
    try {
      const response = await caregateApi.dashboard.get();
      setData(response.data ?? null);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void reload();
  }, [reload]);

  return { data, isLoading, error, reload };
}
