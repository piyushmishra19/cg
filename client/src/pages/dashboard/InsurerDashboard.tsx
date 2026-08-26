import { useState } from 'react';
import { BarChart3, CheckCircle, Clock, FileText, XCircle } from 'lucide-react';
import { PageHeader, SectionCard, StatCard } from '@/components/dashboard/PageHeader';
import { DataTable } from '@/components/dashboard/DataTable';
import { StatusBadge, mapTestStatus } from '@/components/dashboard/StatusBadge';
import { QueryState } from '@/components/dashboard/QueryState';
import { usePortalDashboard } from '@/hooks/usePortalDashboard';
import { formatDate } from '@/lib/utils';
import { caregateApi, type AuthorizationRecord } from '@/services/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { AiAssistantPanel } from '@/components/dashboard/AiAssistantPanel';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';

export function InsurerDashboard() {
  const { data, isLoading, error, reload } = usePortalDashboard();
  const insurer = data?.insurer;
  const insurerStats = insurer?.stats ?? {
    pendingReview: 0,
    approvedToday: 0,
    deniedToday: 0,
    avgTurnaround: '—',
    approvalRate: '—',
  };
  const priorAuthRequests = insurer?.requests ?? [];
  const authTrend = insurer?.authTrend ?? [];
  const [selected, setSelected] = useState<AuthorizationRecord | null>(null);
  const [decisionNotes, setDecisionNotes] = useState('');
  const [actionError, setActionError] = useState('');
  const [actionMessage, setActionMessage] = useState('');
  const [busy, setBusy] = useState(false);

  const openRequest = async (authorizationId?: string) => {
    if (!authorizationId) return;
    setActionError('');
    setActionMessage('');
    try {
      const response = await caregateApi.insurerAuth.get(authorizationId);
      setSelected(response.data ?? null);
      setDecisionNotes('');
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Unable to open authorization.');
    }
  };

  const runDecision = async (action: 'approve' | 'deny' | 'request') => {
    if (!selected) return;
    setActionError('');
    setActionMessage('');
    if ((action === 'deny' || action === 'request') && !decisionNotes.trim()) {
      setActionError(action === 'deny' ? 'A denial reason is required.' : 'Describe the documentation needed.');
      return;
    }
    setBusy(true);
    try {
      const response =
        action === 'approve'
          ? await caregateApi.insurerAuth.approve(selected.id, decisionNotes || undefined)
          : action === 'deny'
            ? await caregateApi.insurerAuth.deny(selected.id, decisionNotes.trim())
            : await caregateApi.insurerAuth.requestInfo(selected.id, decisionNotes.trim());
      setSelected(response.data ?? selected);
      setActionMessage(`Status updated to ${response.data?.status.replace(/_/g, ' ')}.`);
      await reload();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : 'Decision failed.');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Authorization Review"
        description="Review and process prior authorization requests"
      />

      <QueryState
        isLoading={isLoading}
        error={error}
        isEmpty={!isLoading && !error && !insurer}
        emptyMessage="No authorization data is available yet."
      >
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        <StatCard label="Pending Review" value={insurerStats.pendingReview} icon={Clock} accent="blue" />
        <StatCard label="Approved Today" value={insurerStats.approvedToday} icon={CheckCircle} accent="teal" />
        <StatCard label="Denied Today" value={insurerStats.deniedToday} icon={XCircle} accent="navy" />
        <StatCard label="Avg Turnaround" value={insurerStats.avgTurnaround} icon={BarChart3} accent="teal" />
        <StatCard label="Approval Rate" value={insurerStats.approvalRate} icon={FileText} accent="blue" />
      </div>

      <SectionCard id="queue" title="Authorization Queue" description="Prior authorization requests awaiting action">
        <DataTable
          data={priorAuthRequests}
          keyExtractor={(r) => r.authorizationId ?? r.id}
          emptyMessage="No prior authorization requests found."
          columns={[
            { key: 'id', header: 'Reference', render: (r) => <span className="font-mono text-xs">{r.id}</span> },
            { key: 'patient', header: 'Patient', render: (r) => <span className="font-medium">{r.patientName}</span> },
            { key: 'provider', header: 'Provider', render: (r) => r.provider },
            { key: 'procedure', header: 'Procedure', render: (r) => r.procedure },
            {
              key: 'status',
              header: 'Status',
              render: (r) => <StatusBadge label={r.status} variant={mapTestStatus(r.status)} />,
            },
            {
              key: 'urgency',
              header: 'Urgency',
              render: (r) => (
                <StatusBadge label={r.urgency} variant={r.urgency === 'urgent' ? 'warning' : 'neutral'} />
              ),
            },
            {
              key: 'amount',
              header: 'Est. Cost',
              render: (r) => `$${r.amount.toLocaleString()}`,
            },
            { key: 'date', header: 'Submitted', render: (r) => formatDate(r.submittedDate) },
            {
              key: 'open',
              header: '',
              render: (r) => (
                <Button size="sm" variant="outline" onClick={() => void openRequest(r.authorizationId)}>
                  Review
                </Button>
              ),
            },
          ]}
        />
        {selected && (
          <div className="mt-6 space-y-3 rounded-xl border bg-muted/40 p-4">
            <p className="font-medium text-navy">
              {selected.authorization_number} · {selected.procedure}
            </p>
            <p className="text-sm text-muted-foreground">
              {selected.patient_name} · Dr. {selected.provider_name} · {selected.insurer_name}
            </p>
            <StatusBadge label={selected.status} variant={mapTestStatus(selected.status.toLowerCase())} />
            <p className="text-sm">{selected.clinical_notes || 'No clinical notes provided.'}</p>
            {selected.evidence?.length > 0 && (
              <ul className="list-disc pl-5 text-sm text-muted-foreground">
                {selected.evidence.map((item) => (
                  <li key={item.id}>
                    {item.evidence_type}: {item.description}
                  </li>
                ))}
              </ul>
            )}
            <Input
              value={decisionNotes}
              onChange={(e) => setDecisionNotes(e.target.value)}
              placeholder="Decision note, denial reason, or documentation request"
            />
            <div className="flex flex-wrap gap-2">
              <Button className="bg-teal hover:bg-teal/90" disabled={busy} onClick={() => void runDecision('approve')}>
                Approve
              </Button>
              <Button variant="destructive" disabled={busy} onClick={() => void runDecision('deny')}>
                Deny
              </Button>
              <Button variant="outline" disabled={busy} onClick={() => void runDecision('request')}>
                Request documentation
              </Button>
            </div>
            {actionMessage && <p className="text-sm text-teal">{actionMessage}</p>}
            {actionError && <p className="text-sm text-destructive">{actionError}</p>}
            <AiAssistantPanel
              title="Authorization Evidence Assistant"
              description="Advisory evidence review only. Does not approve or deny this request."
              actionLabel="Authorization Evidence Assistant"
              onRun={async () => {
                const response = await caregateApi.ai.priorAuthorizationAssistant({
                  authorization_id: selected.id,
                  question: 'List evidence found and missing for this demo authorization. Do not approve or deny.',
                });
                return response.data;
              }}
            />
          </div>
        )}
      </SectionCard>

      <SectionCard id="analytics" title="Authorization Trends" description="Monthly approval and denial volume">
        <div className="h-72">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={authTrend} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
              <CartesianGrid strokeDasharray="3 3" className="stroke-border" />
              <XAxis dataKey="month" tick={{ fontSize: 12 }} />
              <YAxis tick={{ fontSize: 12 }} />
              <Tooltip />
              <Legend />
              <Bar dataKey="approved" name="Approved" fill="hsl(174 72% 40%)" radius={[4, 4, 0, 0]} />
              <Bar dataKey="denied" name="Denied" fill="hsl(0 84% 60%)" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </SectionCard>

      <SectionCard id="policies" title="Policies" description="Coverage context for authorization review">
        <p className="text-sm text-muted-foreground">
          Policy language is attached to patient insurance records and reviewed with each authorization
          (including the evidence assistant). There is no standalone <code className="text-xs">GET /api/policies</code> list
          in this release.
        </p>
      </SectionCard>
      </QueryState>
    </div>
  );
}

/** Backward-compatible alias */
export { InsurerDashboard as PayerDashboard };
