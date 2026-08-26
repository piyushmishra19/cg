import { useState } from 'react';
import { Link, Navigate, useNavigate, useLocation } from 'react-router-dom';
import { Activity, ArrowRight, Loader2 } from 'lucide-react';
import { Button } from '@/components/ui/button';
import { Input } from '@/components/ui/input';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { useAuth, getDashboardPath } from '@/contexts/AuthContext';

export function LoginPage() {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);
  const { login, isAuthenticated, user } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  const from = (location.state as { from?: { pathname: string } })?.from?.pathname;

  if (isAuthenticated && user) {
    const destination = from && from !== '/login' ? from : getDashboardPath(user.role);
    return <Navigate to={destination} replace />;
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError('');
    setIsSubmitting(true);

    try {
      await login(email, password);
      navigate(from ?? '/dashboard');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Login failed');
    } finally {
      setIsSubmitting(false);
    }
  };

  const demoAccounts = [
    { label: 'Patient', email: 'patient@caregate.demo' },
    { label: 'Provider', email: 'doctor@caregate.demo' },
    { label: 'Laboratory', email: 'lab@caregate.demo' },
    { label: 'Insurer', email: 'insurer@caregate.demo' },
    { label: 'Admin', email: 'admin@caregate.demo' },
  ];

  return (
    <div className="flex min-h-screen">
      <div className="hidden w-1/2 gradient-brand lg:flex lg:flex-col lg:justify-between lg:p-12">
        <Link to="/" className="inline-flex items-center gap-2.5 text-white">
          <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-white/20">
            <Activity className="h-5 w-5" />
          </div>
          <span className="text-2xl font-semibold">CareGate</span>
        </Link>
        <div>
          <h2 className="text-3xl font-bold text-white">Healthcare coordination, finally connected.</h2>
          <p className="mt-4 max-w-md text-white/80">
            Smart diagnostic coordination and AI-powered prior authorization — unified in one
            professional platform.
          </p>
        </div>
        <p className="text-sm text-white/50">Demo accounts connect to the CareGate API</p>
      </div>

      <div className="flex flex-1 items-center justify-center px-4 py-12">
        <div className="w-full max-w-md">
          <div className="mb-8 text-center lg:hidden">
            <Link to="/" className="inline-flex items-center gap-2.5">
              <div className="flex h-10 w-10 items-center justify-center rounded-lg bg-teal">
                <Activity className="h-5 w-5 text-white" />
              </div>
              <span className="text-2xl font-semibold text-navy">CareGate</span>
            </Link>
          </div>

          <Card className="border-0 shadow-lg lg:border">
            <CardHeader>
              <CardTitle className="text-navy">Sign in</CardTitle>
              <CardDescription>Sign in with a demo account to use live backend data</CardDescription>
            </CardHeader>
            <CardContent>
              <form onSubmit={handleSubmit} className="space-y-4">
                {error && (
                  <div className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">
                    {error}
                  </div>
                )}

                <div className="space-y-2">
                  <label htmlFor="email" className="text-sm font-medium">
                    Email
                  </label>
                  <Input
                    id="email"
                    type="email"
                    placeholder="you@caregate.demo"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                  />
                </div>

                <div className="space-y-2">
                  <label htmlFor="password" className="text-sm font-medium">
                    Password
                  </label>
                  <Input
                    id="password"
                    type="password"
                    placeholder="demo1234"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                  />
                </div>

                <Button type="submit" className="w-full bg-brand-blue hover:bg-brand-blue/90" disabled={isSubmitting}>
                  {isSubmitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Signing in...
                    </>
                  ) : (
                    'Sign in'
                  )}
                </Button>
              </form>

              <div className="mt-6">
                <p className="mb-3 text-center text-xs font-medium uppercase tracking-wide text-muted-foreground">
                  Quick demo (password: demo1234)
                </p>
                <div className="flex flex-wrap justify-center gap-2">
                  {demoAccounts.map((account) => (
                    <Button
                      key={account.email}
                      type="button"
                      variant="outline"
                      size="sm"
                      onClick={() => {
                        setEmail(account.email);
                        setPassword('demo1234');
                      }}
                    >
                      {account.label}
                    </Button>
                  ))}
                </div>
              </div>

              <div className="mt-6 rounded-lg gradient-brand-subtle p-4">
                <p className="text-sm font-medium text-navy">Or explore by role</p>
                <p className="mt-1 text-xs text-muted-foreground">
                  Jump directly into any portal without credentials
                </p>
                <Button variant="outline" className="mt-3 w-full border-teal text-teal hover:bg-teal hover:text-white" asChild>
                  <Link to="/select-role">
                    Select role
                    <ArrowRight className="ml-2 h-4 w-4" />
                  </Link>
                </Button>
              </div>
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
