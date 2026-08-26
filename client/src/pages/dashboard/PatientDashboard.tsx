import { useEffect, useState } from 'react';
import {
  Activity,
  Bell,
  ClipboardList,
  FlaskConical,
  Heart,
  QrCode,
} from 'lucide-react';
import { QRCodeSVG } from 'qrcode.react';
import { useAuth } from '@/contexts/AuthContext';
import { PageHeader, SectionCard, StatCard } from '@/components/dashboard/PageHeader';
import { Timeline, ActivityFeed } from '@/components/dashboard/Timeline';
import { DataTable } from '@/components/dashboard/DataTable';
import { QueryState } from '@/components/dashboard/QueryState';
import { StatusBadge, mapTestStatus } from '@/components/dashboard/StatusBadge';
import { AiAssistantPanel } from '@/components/dashboard/AiAssistantPanel';
import { usePortalDashboard } from '@/hooks/usePortalDashboard';
import { getGreeting, formatDate } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { caregateApi, type AuthorizationRecord, type NotificationRecord } from '@/services/api';

export function PatientDashboard() {
  const { user } = useAuth();
  const { data, isLoading, error } = usePortalDashboard();
  const patient = data?.patient;
  const patientStats = patient?.stats ?? { activeJourneys: 0, pendingTests: 0, reportsAvailable: 0, authorizations: 0 };
  const careJourneySteps = patient?.careJourneySteps ?? [];
  const patientNotifications = patient?.notifications ?? [];
  const patientTests = patient?.tests ?? [];
  const priorAuthSummary = patient?.priorAuthSummary;
  const [downloadError, setDownloadError] = useState('');
  const [authorizations, setAuthorizations] = useState<AuthorizationRecord[]>([]);
  const [authLoadError, setAuthLoadError] = useState('');
  const [apiNotifications, setApiNotifications] = useState<NotificationRecord[]>([]);

  useEffect(() => {
    void (async () => {
      try {
        const response = await caregateApi.authorizations.list(1, 20);
        setAuthorizations(response.data?.items ?? []);
      } catch (err) {
        setAuthLoadError(err instanceof Error ? err.message : 'Unable to load authorizations.');
      }
    })();
  }, []);

  useEffect(() => {
    void (async () => {
      try {
        const response = await caregateApi.notifications.list(1, 50);
        setApiNotifications(response.data?.items ?? []);
      } catch {
        setApiNotifications([]);
      }
    })();
  }, []);

  const notificationFeed =
    apiNotifications.length > 0
      ? apiNotifications.map((item) => ({
          id: item.id,
          title: item.title,
          description: item.message,
          time: item.created_at ?? '',
          icon: Bell,
          unread: !(item.isRead ?? item.is_read),
        }))
      : patientNotifications.map((n) => ({
          id: n.id,
          title: n.title,
          description: n.message,
          time: n.time,
          icon: Bell,
          unread: !n.read,
        }));

  const downloadReport = async (reportId: string, name: string) => {
    setDownloadError('');
    try {
      await caregateApi.reports.download(reportId, `${name}.pdf`);
    } catch (err) {
      setDownloadError(err instanceof Error ? err.message : 'Report download failed.');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title={`${getGreeting()}, ${user?.firstName}`}
        description="Your care journey at a glance"
      />

      <QueryState
        isLoading={isLoading}
        error={error}
        isEmpty={!isLoading && !error && !patient}
        emptyMessage="No patient record is linked to this account yet."
      >
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Active Care Journeys" value={patientStats.activeJourneys} icon={Heart} accent="teal" />
        <StatCard label="Pending Tests" value={patientStats.pendingTests} icon={FlaskConical} accent="blue" />
        <StatCard label="Reports Available" value={patientStats.reportsAvailable} icon={ClipboardList} accent="teal" />
        <StatCard label="Authorizations" value={patientStats.authorizations} icon={Activity} accent="navy" />
      </div>

      <SectionCard id="ai-summary" title="AI Summary" description="Advisory coordination summary from your demo records. Not a diagnosis.">
        <AiAssistantPanel
          title="Patient timeline"
          description="Uses visits, orders, reports, and authorizations already in CareGate."
          actionLabel="Generate AI Summary"
          onRun={async () => {
            const response = await caregateApi.ai.summarizePatient({
              question: 'Summarize my demo care coordination timeline.',
            });
            return response.data;
          }}
        />
      </SectionCard>

      <div className="grid gap-6 lg:grid-cols-3">
        <SectionCard
          id="journey"
          title="My Care Journey"
          description="Track your progress through coordinated care"
          className="lg:col-span-2"
        >
          <Timeline steps={careJourneySteps} />
        </SectionCard>

        <SectionCard id="notifications" title="Notifications" description="Recent updates">
          <ActivityFeed items={notificationFeed} />
        </SectionCard>
      </div>

      {patient?.qrToken && (
        <SectionCard id="qr" title="Active diagnostic session" description="Show this QR at the laboratory. It contains only a session token.">
          <div className="flex flex-col items-start gap-4 sm:flex-row sm:items-center">
            <div className="rounded-xl border bg-white p-3">
              <QRCodeSVG value={patient.qrToken} size={140} />
            </div>
            <div className="min-w-0 flex-1">
              <p className="flex items-center gap-2 font-medium text-navy">
                <QrCode className="h-4 w-4 text-teal" />
                Session token
              </p>
              <Input className="mt-2 font-mono text-xs" readOnly value={patient.qrToken} />
              <p className="mt-2 text-sm text-muted-foreground">
                Present this code so the lab can retrieve your assigned tests. No medical details are stored in the QR.
              </p>
            </div>
          </div>
        </SectionCard>
      )}

      <SectionCard id="tests" title="My Tests" description="Ordered diagnostics and results">
        <DataTable
          data={patientTests}
          keyExtractor={(t) => t.id}
          emptyMessage="No tests have been ordered yet."
          columns={[
            { key: 'name', header: 'Test', render: (t) => <span className="font-medium">{t.name}</span> },
            { key: 'lab', header: 'Laboratory', render: (t) => t.lab },
            {
              key: 'status',
              header: 'Status',
              render: (t) => <StatusBadge label={t.status} variant={mapTestStatus(t.status)} />,
            },
            { key: 'ordered', header: 'Ordered', render: (t) => formatDate(t.orderedDate) },
            {
              key: 'result',
              header: 'Report',
              render: (t) =>
                t.reportId ? (
                  <Button variant="outline" size="sm" onClick={() => void downloadReport(t.reportId as string, t.name)}>
                    View report
                  </Button>
                ) : t.resultDate ? (
                  formatDate(t.resultDate)
                ) : (
                  '—'
                ),
            },
          ]}
        />
        {downloadError && <p className="mt-3 text-sm text-destructive">{downloadError}</p>}
      </SectionCard>

      {(priorAuthSummary || authorizations.length > 0) && (
      <SectionCard id="documents" title="Prior Authorization" description="Insurance authorization status">
        {priorAuthSummary && (
        <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <p className="font-medium text-navy">{priorAuthSummary.procedure}</p>
            <p className="text-sm text-muted-foreground">
              {priorAuthSummary.insurer} · Ref {priorAuthSummary.referenceId}
            </p>
            <p className="mt-1 text-xs text-muted-foreground">
              Submitted {formatDate(priorAuthSummary.submittedDate ?? '')}
            </p>
          </div>
          <StatusBadge label={priorAuthSummary.status.replace('_', ' ')} variant="info" />
        </div>
        )}
        {authLoadError && <p className="mt-3 text-sm text-destructive">{authLoadError}</p>}
        {authorizations.length > 0 && (
          <div className="mt-4">
            <DataTable
              data={authorizations}
              keyExtractor={(item) => item.id}
              emptyMessage="No authorizations found."
              columns={[
                { key: 'ref', header: 'Reference', render: (item) => <span className="font-mono text-xs">{item.authorization_number}</span> },
                { key: 'procedure', header: 'Procedure', render: (item) => item.procedure },
                {
                  key: 'status',
                  header: 'Status',
                  render: (item) => <StatusBadge label={item.status} variant={mapTestStatus(item.status.toLowerCase())} />,
                },
                {
                  key: 'decision',
                  header: 'Update',
                  render: (item) => item.decision_notes ?? '—',
                },
              ]}
            />
          </div>
        )}
      </SectionCard>
      )}
      </QueryState>
    </div>
  );
}
