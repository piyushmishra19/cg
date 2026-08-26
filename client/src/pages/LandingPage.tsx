import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Brain,
  CheckCircle2,
  ClipboardList,
  FileText,
  Heart,
  QrCode,
  Shield,
  Stethoscope,
  Users,
  Workflow,
} from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Badge } from '@/components/ui/badge';
import { Navbar } from '@/components/layout/Navbar';
import { Footer } from '@/components/layout/Footer';

const workflowSteps = [
  { icon: Stethoscope, label: 'Doctor consultation' },
  { icon: ClipboardList, label: 'Tests prescribed' },
  { icon: QrCode, label: 'Single QR generated' },
  { icon: Users, label: 'Department scans QR' },
  { icon: FileText, label: 'Reports uploaded' },
  { icon: Brain, label: 'AI summarizes findings' },
  { icon: Heart, label: 'Treatment & authorization' },
];

const stakeholderBenefits = [
  {
    role: 'Patients',
    benefits: [
      'One QR for all diagnostic visits',
      'Unified care timeline',
      'Real-time status updates',
      'Transparent authorization tracking',
    ],
  },
  {
    role: 'Doctors',
    benefits: [
      'Patient coordination board',
      'Aggregated reports with AI summaries',
      'Streamlined PA workflow',
      'Complete patient visibility',
    ],
  },
  {
    role: 'Diagnostics',
    benefits: [
      'QR-based test assignment',
      'Department-specific test lists',
      'Direct report upload',
      'Reduced coordination overhead',
    ],
  },
  {
    role: 'Payers',
    benefits: [
      'Structured authorization packages',
      'Clinical documentation review',
      'Status tracking dashboard',
      'Appeal workflow support',
    ],
  },
];

export function LandingPage() {
  return (
    <div className="flex min-h-screen flex-col">
      <Navbar transparent />

      {/* Hero */}
      <section className="relative overflow-hidden border-b bg-gradient-to-b from-accent/50 to-background">
        <div className="container mx-auto px-4 py-20 md:px-6 md:py-28">
          <div className="mx-auto max-w-3xl text-center">
            <Badge variant="secondary" className="mb-6 animate-fade-in">
              Healthcare Coordination Platform
            </Badge>
            <h1 className="animate-fade-in-up text-balance text-4xl font-bold tracking-tight text-foreground md:text-5xl lg:text-6xl">
              Healthcare coordination,{' '}
              <span className="text-primary">finally connected.</span>
            </h1>
            <p className="mx-auto mt-6 max-w-2xl animate-fade-in-up text-lg text-muted-foreground [animation-delay:100ms]">
              CareGate connects patients, providers, diagnostics, and payers into one intelligent
              healthcare workflow.
            </p>
            <div className="mt-10 flex flex-col items-center justify-center gap-4 sm:flex-row">
              <Button size="lg" asChild className="animate-fade-in-up [animation-delay:200ms]">
                <Link to="/register">
                  Get Started
                  <ArrowRight className="ml-1 h-4 w-4" />
                </Link>
              </Button>
              <Button
                size="lg"
                variant="outline"
                asChild
                className="animate-fade-in-up [animation-delay:200ms]"
              >
                <a href="#how-it-works">See How It Works</a>
              </Button>
            </div>
          </div>

          {/* Workflow preview */}
          <div className="mx-auto mt-16 max-w-4xl">
            <Card className="overflow-hidden border-primary/10 shadow-lg">
              <CardContent className="p-6 md:p-8">
                <div className="flex flex-wrap items-center justify-center gap-3 md:gap-4">
                  {workflowSteps.map((step, i) => (
                    <div key={step.label} className="flex items-center gap-3">
                      <div className="flex flex-col items-center gap-2">
                        <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-primary/10">
                          <step.icon className="h-5 w-5 text-primary" />
                        </div>
                        <span className="max-w-[80px] text-center text-xs text-muted-foreground">
                          {step.label}
                        </span>
                      </div>
                      {i < workflowSteps.length - 1 && (
                        <ArrowRight className="hidden h-4 w-4 text-muted-foreground/50 sm:block" />
                      )}
                    </div>
                  ))}
                </div>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* Problem */}
      <section id="problem" className="py-20 md:py-28">
        <div className="container mx-auto px-4 md:px-6">
          <div className="mx-auto max-w-3xl text-center">
            <h2 className="text-3xl font-bold tracking-tight md:text-4xl">
              Healthcare is fragmented
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              A single patient journey touches multiple departments, systems, and stakeholders.
              Information gets lost between consultations, diagnostics, and insurance.
            </p>
          </div>

          <div className="mx-auto mt-12 grid max-w-5xl gap-6 md:grid-cols-3">
            {[
              {
                title: 'Scattered information',
                description:
                  'Test orders, reports, and authorizations live in separate systems with no unified view.',
              },
              {
                title: 'Coordination delays',
                description:
                  'Patients wait between departments while staff manually track test status and report availability.',
              },
              {
                title: 'Authorization friction',
                description:
                  'Prior authorization requires assembling clinical data from multiple sources, slowing treatment.',
              },
            ].map((item) => (
              <Card key={item.title}>
                <CardHeader>
                  <CardTitle className="text-lg">{item.title}</CardTitle>
                </CardHeader>
                <CardContent>
                  <p className="text-sm text-muted-foreground">{item.description}</p>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* How It Works */}
      <section id="how-it-works" className="border-y bg-muted/30 py-20 md:py-28">
        <div className="container mx-auto px-4 md:px-6">
          <div className="mx-auto max-w-3xl text-center">
            <h2 className="text-3xl font-bold tracking-tight md:text-4xl">How CareGate works</h2>
            <p className="mt-4 text-lg text-muted-foreground">
              One platform coordinates the entire care journey from consultation to authorization.
            </p>
          </div>

          <div className="mx-auto mt-12 grid max-w-5xl gap-8 md:grid-cols-2">
            <Card>
              <CardHeader>
                <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                  <Workflow className="h-5 w-5 text-primary" />
                </div>
                <CardTitle>Healthcare Coordination</CardTitle>
                <CardDescription>
                  Connect consultations, diagnostics, and treatment into one coordinated workflow.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ul className="space-y-2">
                  {[
                    'Unified patient care timeline',
                    'Cross-department test coordination',
                    'Real-time status tracking',
                    'Activity logging for audit',
                  ].map((item) => (
                    <li key={item} className="flex items-start gap-2 text-sm">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" />
                      {item}
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                  <QrCode className="h-5 w-5 text-primary" />
                </div>
                <CardTitle>Diagnostic Coordination</CardTitle>
                <CardDescription>
                  One QR code coordinates all prescribed tests across departments.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ul className="space-y-2">
                  {[
                    'Single QR for multiple tests',
                    'Department-specific test views',
                    'Secure session-based access',
                    'Automatic report attachment',
                  ].map((item) => (
                    <li key={item} className="flex items-start gap-2 text-sm">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" />
                      {item}
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                  <Brain className="h-5 w-5 text-primary" />
                </div>
                <CardTitle>AI-Powered Prior Authorization</CardTitle>
                <CardDescription>
                  AI assists with clinical summaries and PA packages — human review required.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ul className="space-y-2">
                  {[
                    'Clinical summary generation',
                    'Medical necessity drafts',
                    'Documentation checklists',
                    'Appeal support assistance',
                  ].map((item) => (
                    <li key={item} className="flex items-start gap-2 text-sm">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" />
                      {item}
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>

            <Card>
              <CardHeader>
                <div className="mb-2 flex h-10 w-10 items-center justify-center rounded-lg bg-primary/10">
                  <Shield className="h-5 w-5 text-primary" />
                </div>
                <CardTitle>Unified Patient Timeline</CardTitle>
                <CardDescription>
                  Every event logged — consultations, tests, reports, and authorizations.
                </CardDescription>
              </CardHeader>
              <CardContent>
                <ul className="space-y-2">
                  {[
                    'Chronological activity feed',
                    'Status indicators at every step',
                    'Notification center',
                    'Role-based access control',
                  ].map((item) => (
                    <li key={item} className="flex items-start gap-2 text-sm">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-success" />
                      {item}
                    </li>
                  ))}
                </ul>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="py-20 md:py-28">
        <div className="container mx-auto px-4 md:px-6">
          <div className="mx-auto max-w-3xl text-center">
            <h2 className="text-3xl font-bold tracking-tight md:text-4xl">
              Built for every stakeholder
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              Role-specific dashboards designed for how healthcare teams actually work.
            </p>
          </div>

          <div className="mx-auto mt-12 grid max-w-5xl gap-6 md:grid-cols-2">
            {stakeholderBenefits.map((group) => (
              <Card key={group.role}>
                <CardHeader>
                  <CardTitle>{group.role}</CardTitle>
                </CardHeader>
                <CardContent>
                  <ul className="space-y-2">
                    {group.benefits.map((benefit) => (
                      <li key={benefit} className="flex items-start gap-2 text-sm">
                        <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
                        {benefit}
                      </li>
                    ))}
                  </ul>
                </CardContent>
              </Card>
            ))}
          </div>
        </div>
      </section>

      {/* Security */}
      <section id="security" className="border-y bg-muted/30 py-20 md:py-28">
        <div className="container mx-auto px-4 md:px-6">
          <div className="mx-auto max-w-3xl text-center">
            <div className="mx-auto mb-6 flex h-14 w-14 items-center justify-center rounded-2xl bg-primary/10">
              <Shield className="h-7 w-7 text-primary" />
            </div>
            <h2 className="text-3xl font-bold tracking-tight md:text-4xl">
              Security & privacy by design
            </h2>
            <p className="mt-4 text-lg text-muted-foreground">
              CareGate follows healthcare security best practices. QR codes contain session
              references only — no medical data embedded.
            </p>
          </div>

          <div className="mx-auto mt-12 grid max-w-4xl gap-6 md:grid-cols-3">
            {[
              { title: 'Role-based access', desc: 'Users see only data relevant to their role.' },
              { title: 'Secure sessions', desc: 'JWT authentication with expiring QR sessions.' },
              { title: 'Audit logging', desc: 'Every action tracked in the activity timeline.' },
            ].map((item) => (
              <div key={item.title} className="text-center">
                <h3 className="font-semibold">{item.title}</h3>
                <p className="mt-2 text-sm text-muted-foreground">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* CTA */}
      <section className="py-20 md:py-28">
        <div className="container mx-auto px-4 md:px-6">
          <Card className="mx-auto max-w-3xl border-primary/20 bg-primary/[0.02]">
            <CardContent className="flex flex-col items-center p-8 text-center md:p-12">
              <h2 className="text-2xl font-bold md:text-3xl">
                Ready to coordinate healthcare?
              </h2>
              <p className="mt-3 max-w-lg text-muted-foreground">
                Start with our demo environment. Explore the complete patient journey from
                consultation to authorization approval.
              </p>
              <div className="mt-8 flex flex-col gap-3 sm:flex-row">
                <Button size="lg" asChild>
                  <Link to="/register">Get Started</Link>
                </Button>
                <Button size="lg" variant="outline" asChild>
                  <Link to="/login">Sign in to Demo</Link>
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </section>

      <Footer />
    </div>
  );
}
