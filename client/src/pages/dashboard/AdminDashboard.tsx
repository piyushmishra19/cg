import { useEffect, useState } from 'react';
import { Activity, Server, Shield, TrendingUp, Users } from 'lucide-react';
import { PageHeader, SectionCard, StatCard } from '@/components/dashboard/PageHeader';
import { ActivityFeed } from '@/components/dashboard/Timeline';
import { QueryState } from '@/components/dashboard/QueryState';
import { usePortalDashboard } from '@/hooks/usePortalDashboard';
import { caregateApi } from '@/services/api';
import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

export function AdminDashboard() {
  const { data, isLoading, error } = usePortalDashboard();
  const admin = data?.admin;
  const adminStats = admin?.stats ?? [];
  const monthlyGrowth = admin?.monthlyGrowth ?? [];
  const userDistribution = admin?.userDistribution ?? [];
  const platformHealth = admin?.platformHealth ?? { uptime: '—', apiLatency: '—', activeUsers: 0, errorRate: '—' };
  const recentActivity = admin?.recentActivity ?? [];
  const [aiStatus, setAiStatus] = useState<string>('—');
  const [auditItems, setAuditItems] = useState<Array<{ id: string; title: string; description: string; time: string }>>([]);
  const [auditError, setAuditError] = useState('');

  useEffect(() => {
    void (async () => {
      try {
        const response = await caregateApi.ai.status();
        const payload = response.data;
        setAiStatus(
          payload
            ? `${payload.active_provider}/${payload.model}${payload.advisory_only ? ' · advisory only' : ''}`
            : 'unavailable',
        );
      } catch (err) {
        setAiStatus(err instanceof Error ? err.message : 'unavailable');
      }
    })();
  }, []);

  useEffect(() => {
    void (async () => {
      try {
        const response = await caregateApi.audit.list(1, 20);
        setAuditItems(
          (response.data?.items ?? []).map((item) => ({
            id: item.id,
            title: item.action.replace(/_/g, ' '),
            description: `${item.entity_type}${item.entity_id ? ` · ${item.entity_id}` : ''}`,
            time: item.created_at,
          })),
        );
      } catch (err) {
        setAuditError(err instanceof Error ? err.message : 'Unable to load audit logs.');
      }
    })();
  }, []);
  return (
    <div className="space-y-6">
      <PageHeader
        title="Admin Overview"
        description="Platform analytics, user metrics, and system health"
      />

      <QueryState
        isLoading={isLoading}
        error={error}
        isEmpty={!isLoading && !error && !admin}
        emptyMessage="No admin analytics are available yet."
      >
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {adminStats.map((stat, i) => (
          <StatCard
            key={stat.label}
            label={stat.label}
            value={stat.value}
            icon={[Users, Activity, TrendingUp, Server, Shield, Activity][i]}
            accent={i % 2 === 0 ? 'blue' : 'teal'}
            trend={
              stat.change && stat.change !== '—'
                ? { value: stat.change, direction: stat.trend as 'up' | 'down' | 'neutral' }
                : undefined
            }
          />
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <SectionCard id="analytics" title="User Growth" description="Monthly active users" className="lg:col-span-2">
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={monthlyGrowth} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="growthGradient" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="5%" stopColor="hsl(174 72% 40%)" stopOpacity={0.3} />
                    <stop offset="95%" stopColor="hsl(174 72% 40%)" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
                <XAxis dataKey="month" tick={{ fontSize: 12 }} />
                <YAxis tick={{ fontSize: 12 }} />
                <Tooltip />
                <Area
                  type="monotone"
                  dataKey="users"
                  stroke="hsl(174 72% 40%)"
                  fill="url(#growthGradient)"
                  strokeWidth={2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </SectionCard>

        <SectionCard id="users" title="User Distribution" description="By role">
          <div className="space-y-4">
            {userDistribution.map((item) => (
              <div key={item.role}>
                <div className="flex justify-between text-sm">
                  <span className="font-medium text-navy">{item.role}</span>
                  <span className="text-muted-foreground">{item.count.toLocaleString()}</span>
                </div>
                <div className="mt-1.5 h-2 overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-brand-blue to-teal"
                    style={{ width: `${Math.max(item.percentage, 2)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </SectionCard>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <SectionCard id="security" title="Platform Health" description="System performance metrics">
          <div className="grid grid-cols-2 gap-4">
            {Object.entries(platformHealth).map(([key, value]) => (
              <div key={key} className="rounded-lg border bg-muted/30 p-4">
                <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">
                  {key.replace(/([A-Z])/g, ' $1').trim()}
                </p>
                <p className="mt-1 text-2xl font-bold text-navy">{value}</p>
              </div>
            ))}
            <div className="rounded-lg border bg-muted/30 p-4">
              <p className="text-xs font-medium uppercase tracking-wide text-muted-foreground">AI layer</p>
              <p className="mt-1 text-sm font-bold text-navy">{aiStatus}</p>
            </div>
          </div>
        </SectionCard>

        <SectionCard id="settings" title="Recent Activity" description="Audit log from the CareGate API">
          {auditError && <p className="mb-3 text-sm text-destructive">{auditError}</p>}
          <ActivityFeed
            items={
              auditItems.length > 0
                ? auditItems
                : recentActivity.map((a) => ({
                    id: a.id,
                    title: a.action,
                    description: a.user,
                    time: a.timestamp,
                  }))
            }
          />
        </SectionCard>
      </div>
      </QueryState>
    </div>
  );
}
