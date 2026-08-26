import { useEffect, useState } from 'react';
import { ClipboardList, FlaskConical, QrCode, Timer, Zap } from 'lucide-react';
import { PageHeader, SectionCard, StatCard } from '@/components/dashboard/PageHeader';
import { DataTable } from '@/components/dashboard/DataTable';
import { StatusBadge, mapTestStatus } from '@/components/dashboard/StatusBadge';
import { QueryState } from '@/components/dashboard/QueryState';
import { usePortalDashboard } from '@/hooks/usePortalDashboard';
import { caregateApi, type DiagnosticOrder, type ReportRecord } from '@/services/api';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';

function nextTestStatus(status: string): string | null {
  const map: Record<string, string> = {
    ORDERED: 'CHECKED_IN',
    PENDING: 'CHECKED_IN',
    SCHEDULED: 'CHECKED_IN',
    CHECKED_IN: 'IN_PROGRESS',
    IN_PROGRESS: 'COMPLETED',
  };
  return map[status] ?? null;
}

export function LabDashboard() {
  const { data, isLoading, error, reload } = usePortalDashboard();
  const lab = data?.lab;
  const labStats = lab?.stats ?? { pendingOrders: 0, inProgress: 0, completedToday: 0, urgentOrders: 0 };
  const labOrders = lab?.orders ?? [];
  const labQueues = lab?.queues ?? [];
  const [qrToken, setQrToken] = useState('');
  const [qrMessage, setQrMessage] = useState('');
  const [qrError, setQrError] = useState('');
  const [sessionOrder, setSessionOrder] = useState<DiagnosticOrder | null>(null);
  const [busyId, setBusyId] = useState('');
  const [reports, setReports] = useState<ReportRecord[]>([]);
  const [reportsError, setReportsError] = useState('');

  useEffect(() => {
    void (async () => {
      try {
        const response = await caregateApi.reports.list(1, 20);
        setReports(response.data?.items ?? []);
      } catch (err) {
        setReportsError(err instanceof Error ? err.message : 'Unable to load reports.');
      }
    })();
  }, []);

  const lookupToken = async () => {
    setQrError('');
    setQrMessage('');
    try {
      const response = await caregateApi.orders.lookupQr(qrToken.trim());
      setSessionOrder(response.data ?? null);
      setQrMessage('Session token validated. Assigned tests are shown below.');
    } catch (err) {
      setSessionOrder(null);
      setQrError(err instanceof Error ? err.message : 'Token validation failed');
    }
  };

  const handleCheckIn = async () => {
    setQrError('');
    setQrMessage('');
    try {
      const response = await caregateApi.orders.checkIn(qrToken.trim());
      setSessionOrder(response.data ?? null);
      setQrMessage('Patient checked in from QR session.');
      await reload();
    } catch (err) {
      setQrError(err instanceof Error ? err.message : 'Check-in failed');
    }
  };

  const updateStatus = async (testId: string, status: string) => {
    setBusyId(testId);
    setQrError('');
    try {
      await caregateApi.tests.updateStatus(testId, status);
      if (sessionOrder) {
        const refreshed = await caregateApi.orders.get(sessionOrder.id);
        setSessionOrder(refreshed.data ?? sessionOrder);
      }
      setQrMessage(`Status updated to ${status.replace(/_/g, ' ')}.`);
      await reload();
    } catch (err) {
      setQrError(err instanceof Error ? err.message : 'Status update failed');
    } finally {
      setBusyId('');
    }
  };

  const uploadReport = async (testId: string, file: File) => {
    setBusyId(testId);
    setQrError('');
    try {
      await caregateApi.tests.uploadReport(testId, file);
      if (sessionOrder) {
        const refreshed = await caregateApi.orders.get(sessionOrder.id);
        setSessionOrder(refreshed.data ?? sessionOrder);
      }
      setQrMessage('Report uploaded.');
      await reload();
      const listed = await caregateApi.reports.list(1, 20);
      setReports(listed.data?.items ?? []);
    } catch (err) {
      setQrError(err instanceof Error ? err.message : 'Report upload failed');
    } finally {
      setBusyId('');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Laboratory Dashboard"
        description="Manage test orders, department queues, and patient check-ins"
        action={
          <Button
            className="bg-teal hover:bg-teal/90"
            onClick={() => document.getElementById('checkin')?.scrollIntoView({ behavior: 'smooth' })}
          >
            <QrCode className="mr-2 h-4 w-4" />
            Scan QR Check-in
          </Button>
        }
      />

      <QueryState
        isLoading={isLoading}
        error={error}
        isEmpty={!isLoading && !error && !lab}
        emptyMessage="No laboratory orders are available yet."
      >
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Pending Orders" value={labStats.pendingOrders} icon={ClipboardList} accent="blue" />
        <StatCard label="In Progress" value={labStats.inProgress} icon={Timer} accent="teal" />
        <StatCard label="Completed Today" value={labStats.completedToday} icon={FlaskConical} accent="teal" />
        <StatCard label="Urgent Orders" value={labStats.urgentOrders} icon={Zap} accent="navy" />
      </div>

      <SectionCard id="orders" title="Test Orders" description="Active and pending laboratory orders">
        <DataTable
          data={labOrders}
          keyExtractor={(o) => o.id}
          emptyMessage="No diagnostic orders in the queue."
          columns={[
            { key: 'patient', header: 'Patient', render: (o) => <span className="font-medium">{o.patientName}</span> },
            { key: 'test', header: 'Test', render: (o) => o.testName },
            { key: 'provider', header: 'Ordered By', render: (o) => o.orderedBy },
            {
              key: 'priority',
              header: 'Priority',
              render: (o) => (
                <StatusBadge
                  label={o.priority}
                  variant={o.priority === 'stat' ? 'danger' : o.priority === 'urgent' ? 'warning' : 'neutral'}
                />
              ),
            },
            {
              key: 'status',
              header: 'Status',
              render: (o) => <StatusBadge label={o.status} variant={mapTestStatus(o.status)} />,
            },
            { key: 'checkin', header: 'Check-in', render: (o) => o.checkInTime ?? '—' },
            {
              key: 'open',
              header: 'Session',
              render: (o) => (
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => {
                    setQrToken(o.qrToken);
                    document.getElementById('checkin')?.scrollIntoView({ behavior: 'smooth' });
                  }}
                >
                  Open token
                </Button>
              ),
            },
          ]}
        />
      </SectionCard>

      <SectionCard id="departments" title="Department Queues" description="Real-time queue status by department">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          {labQueues.map((q) => (
            <div key={q.id} className="rounded-xl border bg-card p-4">
              <h3 className="font-semibold text-navy">{q.department}</h3>
              <div className="mt-3 grid grid-cols-3 gap-2 text-center">
                <div>
                  <p className="text-2xl font-bold text-warning">{q.waiting}</p>
                  <p className="text-xs text-muted-foreground">Waiting</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-brand-blue">{q.inProgress}</p>
                  <p className="text-xs text-muted-foreground">Active</p>
                </div>
                <div>
                  <p className="text-2xl font-bold text-teal">{q.completedToday}</p>
                  <p className="text-xs text-muted-foreground">Done</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </SectionCard>

      <SectionCard id="checkin" title="QR Check-in Workflow" description="Scan patient QR to view assigned tests">
        <div className="flex flex-col items-center gap-4 rounded-xl gradient-brand-subtle p-8 text-center">
          <div className="flex h-16 w-16 items-center justify-center rounded-2xl bg-teal/20">
            <QrCode className="h-8 w-8 text-teal" />
          </div>
          <div>
            <p className="font-medium text-navy">Ready for patient check-in</p>
            <p className="mt-1 text-sm text-muted-foreground">
              Enter the session token from a patient QR (no PHI is stored in the code).
            </p>
          </div>
          <div className="flex w-full max-w-md flex-col gap-2 sm:flex-row">
            <Input
              value={qrToken}
              onChange={(e) => setQrToken(e.target.value)}
              placeholder="QR session token"
            />
            <Button variant="outline" className="border-teal text-teal" onClick={() => void lookupToken()} disabled={!qrToken.trim()}>
              Validate
            </Button>
            <Button className="bg-teal hover:bg-teal/90" onClick={() => void handleCheckIn()} disabled={!qrToken.trim()}>
              Check in
            </Button>
          </div>
          {qrMessage && <p className="text-sm text-teal">{qrMessage}</p>}
          {qrError && <p className="text-sm text-destructive">{qrError}</p>}
        </div>
        {sessionOrder && (
          <div className="mt-6 space-y-3 text-left">
            <p className="font-medium text-navy">
              {sessionOrder.patient_name} · {sessionOrder.order_number}
            </p>
            <p className="text-sm text-muted-foreground">
              {sessionOrder.tests.length} assigned test{sessionOrder.tests.length === 1 ? '' : 's'}
            </p>
            <DataTable
              data={sessionOrder.tests}
              keyExtractor={(test) => test.id}
              emptyMessage="No tests assigned to this session."
              columns={[
                { key: 'name', header: 'Test', render: (test) => <span className="font-medium">{test.test_name}</span> },
                {
                  key: 'status',
                  header: 'Status',
                  render: (test) => <StatusBadge label={test.status} variant={mapTestStatus(test.status)} />,
                },
                {
                  key: 'actions',
                  header: 'Update',
                  render: (test) => {
                    const next = nextTestStatus(test.status);
                    return (
                      <div className="flex flex-col gap-2">
                        {next && next !== 'CHECKED_IN' && (
                          <Button
                            size="sm"
                            variant="outline"
                            disabled={busyId === test.id}
                            onClick={() => void updateStatus(test.id, next)}
                          >
                            Mark {next.replace(/_/g, ' ').toLowerCase()}
                          </Button>
                        )}
                        {test.status === 'COMPLETED' && (
                          <Input
                            type="file"
                            accept="application/pdf,image/jpeg,image/png,image/webp"
                            disabled={busyId === test.id}
                            onChange={(event) => {
                              const file = event.target.files?.[0];
                              if (file) void uploadReport(test.id, file);
                            }}
                          />
                        )}
                      </div>
                    );
                  },
                },
              ]}
            />
          </div>
        )}
      </SectionCard>

      <SectionCard id="reports" title="Reports" description="Reports uploaded by this laboratory">
        {reportsError && <p className="mb-3 text-sm text-destructive">{reportsError}</p>}
        <DataTable
          data={reports}
          keyExtractor={(report) => report.id}
          emptyMessage="No reports have been uploaded yet."
          columns={[
            { key: 'file', header: 'File', render: (report) => <span className="font-medium">{report.file_name}</span> },
            { key: 'status', header: 'Status', render: (report) => <StatusBadge label={report.status} variant="info" /> },
            { key: 'summary', header: 'Summary', render: (report) => report.summary ?? '—' },
            {
              key: 'open',
              header: 'File',
              render: (report) => (
                <Button
                  size="sm"
                  variant="outline"
                  onClick={() => void caregateApi.reports.download(report.id, report.file_name)}
                >
                  Download
                </Button>
              ),
            },
          ]}
        />
      </SectionCard>
      </QueryState>
    </div>
  );
}

/** Backward-compatible alias */
export { LabDashboard as DiagnosticDashboard };
