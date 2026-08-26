import { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Activity, ArrowRight, FlaskConical, Settings, Shield, Stethoscope, Users } from 'lucide-react';
import { UserRole } from '@caregate/shared';
import { Button } from '@/components/ui/button';
import { useAuth, getDashboardPath } from '@/contexts/AuthContext';
import { ROLE_CONFIG, ROLE_SELECTION_ORDER } from '@/lib/navigation';
import { cn } from '@/lib/utils';

const roleAccent: Record<UserRole, string> = {
  [UserRole.PATIENT]: 'from-brand-blue to-brand-blue/80',
  [UserRole.DOCTOR]: 'from-teal to-teal/80',
  [UserRole.DIAGNOSTIC_STAFF]: 'from-indigo-500 to-indigo-600',
  [UserRole.PAYER_STAFF]: 'from-violet-500 to-violet-600',
  [UserRole.ADMIN]: 'from-navy to-navy-light',
};

const roleIcons: Record<UserRole, typeof Users> = {
  [UserRole.PATIENT]: Users,
  [UserRole.DOCTOR]: Stethoscope,
  [UserRole.DIAGNOSTIC_STAFF]: FlaskConical,
  [UserRole.PAYER_STAFF]: Shield,
  [UserRole.ADMIN]: Settings,
};

export function RoleSelectionPage() {
  const { loginAsRole, isAuthenticated, user } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState('');
  const [pendingRole, setPendingRole] = useState<UserRole | null>(null);

  const handleSelectRole = async (role: UserRole) => {
    setError('');
    setPendingRole(role);
    try {
      await loginAsRole(role);
      navigate(getDashboardPath(role));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not sign in to this portal');
    } finally {
      setPendingRole(null);
    }
  };

  return (
    <div className="min-h-screen bg-background">
      <div className="gradient-brand px-4 py-12 text-white">
        <div className="mx-auto max-w-4xl text-center">
          <Link to="/" className="mb-8 inline-flex items-center gap-2.5">
            <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-white/20 backdrop-blur">
              <Activity className="h-5 w-5" />
            </div>
            <span className="text-2xl font-semibold">CareGate</span>
          </Link>
          <h1 className="text-3xl font-bold tracking-tight md:text-4xl">Select Your Portal</h1>
          <p className="mx-auto mt-3 max-w-xl text-white/80">
            Choose a role to explore CareGate. Demo accounts load synthetic data from the API.
          </p>
          {error && <p className="mt-4 text-sm text-red-200">{error}</p>}
          {isAuthenticated && user && (
            <p className="mt-4 text-sm text-white/60">
              Currently signed in as {user.firstName} {user.lastName} ({ROLE_CONFIG[user.role].label})
            </p>
          )}
        </div>
      </div>

      <div className="mx-auto max-w-5xl px-4 py-10">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {ROLE_SELECTION_ORDER.map((role) => {
            const config = ROLE_CONFIG[role];
            const Icon = roleIcons[role];

            return (
              <button
                key={role}
                disabled={pendingRole !== null}
                onClick={() => void handleSelectRole(role)}
                className="group rounded-xl border bg-card p-6 text-left shadow-sm transition-all hover:border-teal hover:shadow-md focus:outline-none focus:ring-2 focus:ring-teal focus:ring-offset-2"
              >
                <div
                  className={cn(
                    'mb-4 flex h-12 w-12 items-center justify-center rounded-xl bg-gradient-to-br text-white',
                    roleAccent[role],
                  )}
                >
                  <Icon className="h-6 w-6" />
                </div>
                <h2 className="text-lg font-semibold text-navy">{config.label}</h2>
                <p className="mt-1 text-sm text-muted-foreground">{config.description}</p>
                <div className="mt-4 flex items-center gap-1 text-sm font-medium text-teal opacity-0 transition-opacity group-hover:opacity-100">
                  Enter portal
                  <ArrowRight className="h-4 w-4" />
                </div>
              </button>
            );
          })}
        </div>

        <div className="mt-10 text-center">
          <p className="text-sm text-muted-foreground">
            Prefer email login?{' '}
            <Link to="/login" className="font-medium text-brand-blue hover:underline">
              Sign in with demo credentials
            </Link>
          </p>
          <Button variant="outline" className="mt-4" asChild>
            <Link to="/">Back to home</Link>
          </Button>
        </div>
      </div>
    </div>
  );
}
