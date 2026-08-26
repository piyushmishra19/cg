import { cn } from '@/lib/utils';
import type { LucideIcon } from 'lucide-react';

interface TimelineStep {
  id: string;
  label: string;
  status: 'completed' | 'in_progress' | 'pending';
  date?: string;
  description?: string;
}

interface TimelineProps {
  steps: TimelineStep[];
  className?: string;
}

export function Timeline({ steps, className }: TimelineProps) {
  return (
    <div className={cn('space-y-0', className)}>
      {steps.map((step, index) => {
        const isLast = index === steps.length - 1;
        const isCompleted = step.status === 'completed';
        const isActive = step.status === 'in_progress';

        return (
          <div key={step.id} className="flex gap-4">
            <div className="flex flex-col items-center">
              <div
                className={cn(
                  'flex h-8 w-8 shrink-0 items-center justify-center rounded-full border-2 text-xs font-bold',
                  isCompleted && 'border-teal bg-teal text-white',
                  isActive && 'border-brand-blue bg-brand-blue text-white',
                  !isCompleted && !isActive && 'border-muted-foreground/30 bg-muted text-muted-foreground',
                )}
              >
                {isCompleted ? '✓' : index + 1}
              </div>
              {!isLast && (
                <div
                  className={cn(
                    'w-0.5 flex-1 min-h-[2rem]',
                    isCompleted ? 'bg-teal' : 'bg-border',
                  )}
                />
              )}
            </div>
            <div className={cn('pb-6', isLast && 'pb-0')}>
              <p className={cn('font-medium', isActive ? 'text-brand-blue' : 'text-navy')}>
                {step.label}
              </p>
              {step.date && <p className="text-xs text-muted-foreground">{step.date}</p>}
              {step.description && (
                <p className="mt-1 text-sm text-muted-foreground">{step.description}</p>
              )}
            </div>
          </div>
        );
      })}
    </div>
  );
}

interface ActivityItem {
  id: string;
  title: string;
  description?: string;
  time: string;
  icon?: LucideIcon;
  unread?: boolean;
}

interface ActivityFeedProps {
  items: ActivityItem[];
  className?: string;
}

export function ActivityFeed({ items, className }: ActivityFeedProps) {
  return (
    <div className={cn('space-y-3', className)}>
      {items.map((item) => (
        <div
          key={item.id}
          className={cn(
            'flex gap-3 rounded-lg border p-3 transition-colors',
            item.unread ? 'border-teal/30 bg-teal-light/50' : 'bg-card',
          )}
        >
          {item.icon && (
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-brand-blue/10">
              <item.icon className="h-4 w-4 text-brand-blue" />
            </div>
          )}
          <div className="min-w-0 flex-1">
            <div className="flex items-start justify-between gap-2">
              <p className="text-sm font-medium text-navy">{item.title}</p>
              <span className="shrink-0 text-xs text-muted-foreground">{item.time}</span>
            </div>
            {item.description && (
              <p className="mt-0.5 text-sm text-muted-foreground">{item.description}</p>
            )}
          </div>
        </div>
      ))}
    </div>
  );
}
