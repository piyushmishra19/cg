import { cn } from '@/lib/utils';

type StatusVariant =
  | 'success'
  | 'warning'
  | 'danger'
  | 'info'
  | 'neutral'
  | 'teal'
  | 'pending'
  | 'active';

const variantStyles: Record<StatusVariant, string> = {
  success: 'bg-success/10 text-success border-success/20',
  warning: 'bg-warning/10 text-warning border-warning/20',
  danger: 'bg-destructive/10 text-destructive border-destructive/20',
  info: 'bg-brand-blue/10 text-brand-blue border-brand-blue/20',
  neutral: 'bg-muted text-muted-foreground border-border',
  teal: 'bg-teal/10 text-teal border-teal/20',
  pending: 'bg-warning/10 text-warning border-warning/20',
  active: 'bg-teal/10 text-teal border-teal/20',
};

interface StatusBadgeProps {
  label: string;
  variant?: StatusVariant;
  className?: string;
}

export function StatusBadge({ label, variant = 'neutral', className }: StatusBadgeProps) {
  return (
    <span
      className={cn(
        'inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-medium capitalize',
        variantStyles[variant],
        className,
      )}
    >
      {label.replace(/_/g, ' ')}
    </span>
  );
}

export function mapTestStatus(status: string): StatusVariant {
  switch (status) {
    case 'completed':
    case 'approved':
    case 'report_available':
    case 'REPORT_AVAILABLE':
      return 'success';
    case 'in_progress':
    case 'IN_PROGRESS':
    case 'checked_in':
    case 'CHECKED_IN':
    case 'under_review':
    case 'submitted':
      return 'info';
    case 'scheduled':
    case 'pending':
    case 'ordered':
    case 'ORDERED':
    case 'PENDING':
      return 'pending';
    case 'urgent':
    case 'stat':
    case 'documentation_required':
      return 'warning';
    case 'cancelled':
    case 'denied':
      return 'danger';
    default:
      return 'neutral';
  }
}
