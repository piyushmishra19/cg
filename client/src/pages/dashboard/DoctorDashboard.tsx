import { useEffect, useMemo, useState } from 'react';
import { Activity, Calendar, ClipboardList, FlaskConical, Users } from 'lucide-react';
import { QRCodeSVG } from 'qrcode.react';
import { useAuth } from '@/contexts/AuthContext';
import { PageHeader, SectionCard, StatCard } from '@/components/dashboard/PageHeader';
import { DataTable } from '@/components/dashboard/DataTable';
import { StatusBadge } from '@/components/dashboard/StatusBadge';
import { QueryState } from '@/components/dashboard/QueryState';
import { usePortalDashboard } from '@/hooks/usePortalDashboard';
import { getGreeting } from '@/lib/utils';
import { cn } from '@/lib/utils';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { AiAssistantPanel } from '@/components/dashboard/AiAssistantPanel';
import {
  caregateApi,
  type AuthorizationRecord,
  type DiagnosticCatalogItem,
  type DiagnosticOrder,
  type InsurerDirectoryItem,
  type PatientDirectoryItem,
  type ProcedureCatalogItem,
} from '@/services/api';

const stageLabels: Record<string, string> = {
  new: 'New Patient',
  tests_pending: 'Tests Pending',
  reports_pending: 'Reports Pending',
  review: 'Doctor Review',
  treatment: 'Treatment Planning',
  insurance: 'Insurance Pending',
};

const stageColors: Record<string, string> = {
  new: 'border-l-brand-blue',
  tests_pending: 'border-l-warning',
  reports_pending: 'border-l-teal',
  review: 'border-l-brand-blue',
  treatment: 'border-l-success',
  insurance: 'border-l-violet-500',
};

export function DoctorDashboard() {
  const { user } = useAuth();
  const { data, isLoading, error, reload } = usePortalDashboard();
  const provider = data?.provider;
  const doctorStats = provider?.stats ?? { todaysPatients: 0, pendingReports: 0, testsAwaiting: 0, priorAuths: 0 };
  const doctorAppointments = provider?.appointments ?? [];
  const coordinationPatients = provider?.coordinationPatients ?? [];

  const stages = ['new', 'tests_pending', 'reports_pending', 'review', 'treatment', 'insurance'] as const;
  const [patients, setPatients] = useState<PatientDirectoryItem[]>([]);
  const [catalog, setCatalog] = useState<DiagnosticCatalogItem[]>([]);
  const [orders, setOrders] = useState<DiagnosticOrder[]>([]);
  const [patientId, setPatientId] = useState('');
  const [selectedCodes, setSelectedCodes] = useState<string[]>([]);
  const [formMessage, setFormMessage] = useState('');
  const [formError, setFormError] = useState('');
  const [submitting, setSubmitting] = useState(false);
  const [createdOrder, setCreatedOrder] = useState<DiagnosticOrder | null>(null);
  const [auths, setAuths] = useState<AuthorizationRecord[]>([]);
  const [procedures, setProcedures] = useState<ProcedureCatalogItem[]>([]);
  const [insurers, setInsurers] = useState<InsurerDirectoryItem[]>([]);
  const [authPatientId, setAuthPatientId] = useState('');
  const [authProcedure, setAuthProcedure] = useState('');
  const [authNotes, setAuthNotes] = useState('');
  const [authInsurerId, setAuthInsurerId] = useState('');
  const [authEvidenceOrderId, setAuthEvidenceOrderId] = useState('');
  const [authMessage, setAuthMessage] = useState('');
  const [authError, setAuthError] = useState('');
  const [authBusy, setAuthBusy] = useState(false);
  const [assistantOrderId, setAssistantOrderId] = useState('');
  const [assistantQuestion, setAssistantQuestion] = useState('What findings and gaps are in the diagnostic record? Do not diagnose.');
  const [assistantAuthId, setAssistantAuthId] = useState('');

  useEffect(() => {
    void (async () => {
      try {
        const [patientRes, catalogRes, orderRes, authRes, procRes, insurerRes] = await Promise.all([
          caregateApi.patients.list(),
          caregateApi.catalog.list(),
          caregateApi.orders.list(1, 20),
          caregateApi.authorizations.list(1, 20),
          caregateApi.authorizations.catalog(),
          caregateApi.insurers.list(),
        ]);
        setPatients(patientRes.data?.items ?? []);
        setCatalog(catalogRes.data ?? []);
        setOrders(orderRes.data?.items ?? []);
        setAuths(authRes.data?.items ?? []);
        setProcedures(procRes.data ?? []);
        setInsurers(insurerRes.data ?? []);
      } catch (err) {
        setFormError(err instanceof Error ? err.message : 'Unable to load diagnostic workflow data.');
      }
    })();
  }, []);

  const selectedTests = useMemo(
    () => catalog.filter((item) => selectedCodes.includes(item.test_code)),
    [catalog, selectedCodes],
  );

  const createOrder = async () => {
    setFormError('');
    setFormMessage('');
    if (!patientId || selectedTests.length === 0) {
      setFormError('Select a patient and at least one test.');
      return;
    }
    setSubmitting(true);
    try {
      const response = await caregateApi.orders.create({
        patient_id: patientId,
        tests: selectedTests.map((item) => ({ test_name: item.test_name, test_code: item.test_code })),
      });
      const order = response.data;
      if (order) {
        setCreatedOrder(order);
        setOrders((current) => [order, ...current]);
        setFormMessage(`Order ${order.order_number} created. Session token is ready.`);
        setSelectedCodes([]);
        await reload();
      }
    } catch (err) {
      setFormError(err instanceof Error ? err.message : 'Could not create the diagnostic order.');
    } finally {
      setSubmitting(false);
    }
  };

  const createAndSubmitAuth = async () => {
    setAuthError('');
    setAuthMessage('');
    if (!authPatientId || !authProcedure || !authNotes.trim()) {
      setAuthError('Select a patient, procedure, and diagnosis/reason.');
      return;
    }
    setAuthBusy(true);
    try {
      const created = await caregateApi.authorizations.create({
        patient_id: authPatientId,
        procedure: authProcedure,
        clinical_notes: authNotes.trim(),
        insurer_id: authInsurerId || undefined,
        estimated_cost: procedures.find((item) => item.name === authProcedure)?.typical_cost ?? undefined,
      });
      let auth = created.data;
      if (auth && authEvidenceOrderId) {
        const withEvidence = await caregateApi.authorizations.attachEvidence(auth.id, {
          evidence_type: 'DIAGNOSTIC_ORDER',
          description: 'Linked diagnostic order (demo).',
          diagnostic_order_id: authEvidenceOrderId,
        });
        auth = withEvidence.data ?? auth;
      }
      if (auth) {
        const submitted = await caregateApi.authorizations.submit(auth.id);
        auth = submitted.data ?? auth;
        setAuths((current) => [auth as AuthorizationRecord, ...current.filter((item) => item.id !== auth?.id)]);
        setAuthMessage(`${auth.authorization_number} submitted to the insurer.`);
        setAuthNotes('');
        await reload();
      }
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : 'Could not submit the authorization.');
    } finally {
      setAuthBusy(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title={`${getGreeting()}, Dr. ${user?.lastName}`}
        description="Patient coordination and diagnostic workflow overview"
      />

      <QueryState
        isLoading={isLoading}
        error={error}
        isEmpty={!isLoading && !error && !provider}
        emptyMessage="No provider dashboard data is available yet."
      >
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <StatCard label="Today's Patients" value={doctorStats.todaysPatients} icon={Users} accent="blue" />
        <StatCard label="Pending Reports" value={doctorStats.pendingReports} icon={ClipboardList} accent="teal" />
        <StatCard label="Tests Awaiting" value={doctorStats.testsAwaiting} icon={FlaskConical} accent="navy" />
        <StatCard label="Prior Authorizations" value={doctorStats.priorAuths} icon={Activity} accent="teal" />
      </div>

      <div className="grid gap-6 lg:grid-cols-3">
        <SectionCard
          id="schedule"
          title="Today's Schedule"
          description="Upcoming appointments"
          className="lg:col-span-1"
        >
          <div className="space-y-3">
            {doctorAppointments.map((apt) => (
              <div key={apt.id} className="flex items-center gap-3 rounded-lg border p-3">
                <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-teal/10">
                  <Calendar className="h-4 w-4 text-teal" />
                </div>
                <div className="min-w-0 flex-1">
                  <p className="font-medium text-navy">{apt.patientName}</p>
                  <p className="text-xs text-muted-foreground capitalize">
                    {apt.type.replace('_', ' ')} · {apt.time}
                  </p>
                </div>
                <StatusBadge
                  label={apt.status}
                  variant={apt.status === 'confirmed' ? 'success' : 'pending'}
                />
              </div>
            ))}
          </div>
        </SectionCard>

        <SectionCard
          id="coordination"
          title="Coordination Board"
          description="Patients by care stage"
          className="lg:col-span-2"
        >
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {stages.map((stage) => {
              const patients = coordinationPatients.filter((p) => p.stage === stage);
              return (
                <div key={stage} className="rounded-lg bg-muted/50 p-3">
                  <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-muted-foreground">
                    {stageLabels[stage]} ({patients.length})
                  </h3>
                  <div className="space-y-2">
                    {patients.map((p) => (
                      <div
                        key={p.id}
                        className={cn(
                          'rounded-md border-l-4 bg-card p-2.5 shadow-sm',
                          stageColors[stage],
                        )}
                      >
                        <p className="text-sm font-medium text-navy">{p.name}</p>
                        <p className="text-xs text-muted-foreground">
                          Age {p.age} · {p.lastActivity}
                        </p>
                        {p.priority === 'high' && (
                          <StatusBadge label="High priority" variant="danger" className="mt-1" />
                        )}
                      </div>
                    ))}
                  </div>
                </div>
              );
            })}
          </div>
        </SectionCard>
      </div>

      <SectionCard id="patients" title="Active Patients" description="Full patient coordination list">
        <DataTable
          data={coordinationPatients}
          keyExtractor={(p) => p.id}
          emptyMessage="No patients in the coordination board yet."
          columns={[
            { key: 'name', header: 'Patient', render: (p) => <span className="font-medium">{p.name}</span> },
            { key: 'age', header: 'Age', render: (p) => p.age },
            {
              key: 'stage',
              header: 'Stage',
              render: (p) => <StatusBadge label={stageLabels[p.stage]} variant="info" />,
            },
            {
              key: 'priority',
              header: 'Priority',
              render: (p) => (
                <StatusBadge
                  label={p.priority}
                  variant={p.priority === 'high' ? 'danger' : p.priority === 'medium' ? 'warning' : 'neutral'}
                />
              ),
            },
            { key: 'activity', header: 'Last Activity', render: (p) => p.lastActivity },
          ]}
        />
      </SectionCard>

      <SectionCard id="orders" title="Create diagnostic order" description="Select a patient, choose tests, and generate a QR session token">
        <div className="space-y-4">
          <label className="block text-sm font-medium text-navy">
            Patient
            <select
              className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
              value={patientId}
              onChange={(e) => setPatientId(e.target.value)}
            >
              <option value="">Select patient</option>
              {patients.map((patient) => (
                <option key={patient.id} value={patient.id}>
                  {patient.first_name} {patient.last_name}
                </option>
              ))}
            </select>
          </label>
          <div>
            <p className="mb-2 text-sm font-medium text-navy">Tests</p>
            <div className="grid gap-2 sm:grid-cols-2">
              {catalog.map((item) => (
                <label key={item.test_code} className="flex items-center gap-2 rounded-md border px-3 py-2 text-sm">
                  <input
                    type="checkbox"
                    checked={selectedCodes.includes(item.test_code)}
                    onChange={(e) => {
                      setSelectedCodes((current) =>
                        e.target.checked
                          ? [...current, item.test_code]
                          : current.filter((code) => code !== item.test_code),
                      );
                    }}
                  />
                  <span>
                    {item.test_name}
                    <span className="ml-1 text-xs text-muted-foreground">{item.department}</span>
                  </span>
                </label>
              ))}
            </div>
            {catalog.length === 0 && <p className="text-sm text-muted-foreground">No test catalog is available.</p>}
          </div>
          <Button className="bg-teal hover:bg-teal/90" onClick={() => void createOrder()} disabled={submitting}>
            {submitting ? 'Creating…' : 'Create order and generate QR'}
          </Button>
          {formError && <p className="text-sm text-destructive">{formError}</p>}
          {formMessage && <p className="text-sm text-teal">{formMessage}</p>}
          {createdOrder && (
            <div className="flex flex-col items-start gap-3 rounded-xl border bg-muted/40 p-4 sm:flex-row">
              <QRCodeSVG value={createdOrder.qr_token} size={128} />
              <div>
                <p className="font-medium text-navy">{createdOrder.order_number}</p>
                <p className="mt-1 text-xs text-muted-foreground">Session token (no patient data in the QR)</p>
                <Input className="mt-2 font-mono text-xs" readOnly value={createdOrder.qr_token} />
              </div>
            </div>
          )}
        </div>
      </SectionCard>

      <SectionCard id="order-status" title="Diagnostic orders" description="Status of tests and uploaded reports">
        <DataTable
          data={orders}
          keyExtractor={(order) => order.id}
          emptyMessage="No diagnostic orders yet."
          columns={[
            { key: 'number', header: 'Order', render: (order) => <span className="font-medium">{order.order_number}</span> },
            { key: 'patient', header: 'Patient', render: (order) => order.patient_name ?? '—' },
            {
              key: 'tests',
              header: 'Tests',
              render: (order) =>
                order.tests.map((test) => `${test.test_name} (${test.status.replace(/_/g, ' ')})`).join(', ') || '—',
            },
            {
              key: 'status',
              header: 'Order status',
              render: (order) => <StatusBadge label={order.status} variant="info" />,
            },
            {
              key: 'reports',
              header: 'Reports',
              render: (order) => {
                const ready = order.tests.filter((test) => test.report_id);
                if (ready.length === 0) return '—';
                return (
                  <div className="flex flex-col gap-1">
                    {ready.map((test) => (
                      <Button
                        key={test.id}
                        variant="outline"
                        size="sm"
                        onClick={() => void caregateApi.reports.download(test.report_id as string, `${test.test_name}.pdf`)}
                      >
                        {test.test_name}
                      </Button>
                    ))}
                  </div>
                );
              },
            },
          ]}
        />
      </SectionCard>

      <SectionCard id="prior-auth" title="Prior authorization" description="Create, submit, and track insurer decisions">
        <div className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="block text-sm font-medium text-navy">
              Patient
              <select
                className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
                value={authPatientId}
                onChange={(e) => setAuthPatientId(e.target.value)}
              >
                <option value="">Select patient</option>
                {patients.map((patient) => (
                  <option key={patient.id} value={patient.id}>
                    {patient.first_name} {patient.last_name}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm font-medium text-navy">
              Procedure / service
              <select
                className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
                value={authProcedure}
                onChange={(e) => setAuthProcedure(e.target.value)}
              >
                <option value="">Select procedure</option>
                {procedures.map((item) => (
                  <option key={item.code} value={item.name}>
                    {item.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm font-medium text-navy">
              Insurer
              <select
                className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
                value={authInsurerId}
                onChange={(e) => setAuthInsurerId(e.target.value)}
              >
                <option value="">Patient primary insurer</option>
                {insurers.map((insurer) => (
                  <option key={insurer.id} value={insurer.id}>
                    {insurer.name}
                  </option>
                ))}
              </select>
            </label>
            <label className="block text-sm font-medium text-navy">
              Attach diagnostic order
              <select
                className="mt-1 flex h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
                value={authEvidenceOrderId}
                onChange={(e) => setAuthEvidenceOrderId(e.target.value)}
              >
                <option value="">None</option>
                {orders
                  .filter((order) => !authPatientId || order.patient_id === authPatientId)
                  .map((order) => (
                    <option key={order.id} value={order.id}>
                      {order.order_number} · {order.patient_name}
                    </option>
                  ))}
              </select>
            </label>
          </div>
          <label className="block text-sm font-medium text-navy">
            Diagnosis / reason
            <textarea
              className="mt-1 min-h-20 w-full rounded-md border border-input bg-background px-3 py-2 text-sm"
              value={authNotes}
              onChange={(e) => setAuthNotes(e.target.value)}
              placeholder="Clinical reason for this request"
            />
          </label>
          <Button className="bg-teal hover:bg-teal/90" onClick={() => void createAndSubmitAuth()} disabled={authBusy}>
            {authBusy ? 'Submitting…' : 'Create and submit authorization'}
          </Button>
          {authError && <p className="text-sm text-destructive">{authError}</p>}
          {authMessage && <p className="text-sm text-teal">{authMessage}</p>}
          <DataTable
            data={auths}
            keyExtractor={(item) => item.id}
            emptyMessage="No prior authorizations yet."
            columns={[
              { key: 'ref', header: 'Reference', render: (item) => <span className="font-mono text-xs">{item.authorization_number}</span> },
              { key: 'patient', header: 'Patient', render: (item) => item.patient_name ?? '—' },
              { key: 'procedure', header: 'Procedure', render: (item) => item.procedure },
              {
                key: 'status',
                header: 'Status',
                render: (item) => <StatusBadge label={item.status} variant="info" />,
              },
              {
                key: 'decision',
                header: 'Decision',
                render: (item) => item.decision_notes ?? '—',
              },
              {
                key: 'evidence',
                header: 'Evidence',
                render: (item) =>
                  item.evidence?.length
                    ? `${item.evidence.length} attached`
                    : '—',
              },
            ]}
          />
        </div>
      </SectionCard>

      <SectionCard id="ai-assist" title="CareGate AI" description="Advisory tools only. Outputs require clinician review and never approve coverage.">
        <div className="grid gap-8 lg:grid-cols-2">
          <AiAssistantPanel
            title="AI Summary"
            description="Timeline summary for the selected patient."
            actionLabel="AI Summary"
            disabled={!patientId}
            extra={
              <p className="text-xs text-muted-foreground">
                Uses the patient selected in the diagnostic order form.
              </p>
            }
            onRun={async () => {
              const response = await caregateApi.ai.summarizePatient({
                patient_id: patientId,
                question: 'Summarize this demo patient coordination timeline.',
              });
              return response.data;
            }}
          />
          <AiAssistantPanel
            title="Diagnostic Assistant"
            description="Findings, missing information, and follow-up questions from demo reports. Not a diagnosis."
            actionLabel="Diagnostic Assistant"
            disabled={!assistantOrderId && !patientId}
            extra={
              <div className="space-y-2">
                <select
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
                  value={assistantOrderId}
                  onChange={(e) => setAssistantOrderId(e.target.value)}
                >
                  <option value="">Select diagnostic order (optional)</option>
                  {orders.map((order) => (
                    <option key={order.id} value={order.id}>
                      {order.order_number} · {order.patient_name}
                    </option>
                  ))}
                </select>
                <Input
                  value={assistantQuestion}
                  onChange={(e) => setAssistantQuestion(e.target.value)}
                  placeholder="Question for the diagnostic assistant"
                />
              </div>
            }
            onRun={async () => {
              const response = await caregateApi.ai.diagnosticAssistant({
                question: assistantQuestion,
                patient_id: patientId || undefined,
                diagnostic_order_id: assistantOrderId || undefined,
              });
              return response.data;
            }}
          />
        </div>
        <div className="mt-8">
          <AiAssistantPanel
            title="Authorization Evidence Assistant"
            description="Compares requested procedures with demo evidence. Never approves or denies coverage."
            actionLabel="Authorization Evidence Assistant"
            disabled={!assistantAuthId}
            extra={
              <select
                className="flex h-10 w-full rounded-md border border-input bg-background px-3 text-sm"
                value={assistantAuthId}
                onChange={(e) => setAssistantAuthId(e.target.value)}
              >
                <option value="">Select authorization</option>
                {auths.map((item) => (
                  <option key={item.id} value={item.id}>
                    {item.authorization_number} · {item.procedure}
                  </option>
                ))}
              </select>
            }
            onRun={async () => {
              const response = await caregateApi.ai.priorAuthorizationAssistant({
                authorization_id: assistantAuthId,
                question: 'List evidence found and missing. Do not approve or deny.',
              });
              return response.data;
            }}
          />
        </div>
      </SectionCard>
      </QueryState>
    </div>
  );
}

/** Provider dashboard alias */
export { DoctorDashboard as ProviderDashboard };
