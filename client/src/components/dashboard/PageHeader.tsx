import { cn } from '@/lib/utils';
import type { LucideIcon } from 'lucide-react';

interface PageHeaderProps {
  title: string;
  description?: string;
  action?: React.ReactNode;
  className?: string;
}

export function PageHeader({ title, description, action, className }: PageHeaderProps) {
  return (
    <div className={cn('flex flex-col gap-1 sm:flex-row sm:items-center sm:justify-between', className)}>
      <div>
        <h1 className="text-2xl font-bold tracking-tight text-navy md:text-3xl">{title}</h1>
        {description && <p className="mt-1 text-muted-foreground">{description}</p>}
      </div>
      {action && <div className="mt-3 sm:mt-0">{action}</div>}
    </div>
  );
}

interface StatCardProps {
  label: string;
  value: string | number;
  icon?: LucideIcon;
  trend?: { value: string; direction: 'up' | 'down' | 'neutral' };
  accent?: 'blue' | 'teal' | 'navy';
  className?: string;
}

const accentStyles = {
  blue: 'bg-brand-blue/10 text-brand-blue',
  teal: 'bg-teal/10 text-teal',
  navy: 'bg-navy/10 text-navy',
};

export function StatCard({ label, value, icon: Icon, trend, accent = 'blue', className }: StatCardProps) {
  return (
    <div className={cn('rounded-xl border bg-card p-5 shadow-sm transition-shadow hover:shadow-md', className)}>
      <div className="flex items-start justify-between">
        <div className="space-y-2">
          <p className="text-sm font-medium text-muted-foreground">{label}</p>
          <p className="text-3xl font-bold tracking-tight text-navy">{value}</p>
          {trend && (
            <p
              className={cn(
                'text-xs font-medium',
                trend.direction === 'up' && 'text-success',
                trend.direction === 'down' && 'text-destructive',
                trend.direction === 'neutral' && 'text-muted-foreground',
              )}
            >
              {trend.value}
            </p>
          )}
        </div>
        {Icon && (
          <div className={cn('flex h-10 w-10 items-center justify-center rounded-lg', accentStyles[accent])}>
            <Icon className="h-5 w-5" />
          </div>
        )}
      </div>
    </div>
  );
}

interface SectionCardProps {
  title: string;
  description?: string;
  children: React.ReactNode;
  id?: string;
  action?: React.ReactNode;
  className?: string;
}

export function SectionCard({ title, description, children, id, action, className }: SectionCardProps) {
  return (
    <section id={id} className={cn('rounded-xl border bg-card shadow-sm', className)}>
      <div className="flex items-start justify-between border-b px-5 py-4">
        <div>
          <h2 className="text-lg font-semibold text-navy">{title}</h2>
          {description && <p className="mt-0.5 text-sm text-muted-foreground">{description}</p>}
        </div>
        {action}
      </div>
      <div className="p-5">{children}</div>
    </section>
  );
}
