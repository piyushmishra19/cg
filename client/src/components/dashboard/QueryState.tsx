import type { ReactNode } from 'react';

interface QueryStateProps {
  isLoading: boolean;
  error?: string;
  isEmpty?: boolean;
  emptyMessage?: string;
  children: ReactNode;
}

export function QueryState({
  isLoading,
  error,
  isEmpty,
  emptyMessage = 'No records yet.',
  children,
}: QueryStateProps) {
  if (isLoading) {
    return (
      <div className="flex items-center gap-3 rounded-lg border bg-card p-6 text-sm text-muted-foreground">
        <div className="h-5 w-5 animate-spin rounded-full border-2 border-teal border-t-transparent" />
        Loading...
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-md bg-destructive/10 px-3 py-2 text-sm text-destructive">{error}</div>
    );
  }

  if (isEmpty) {
    return (
      <div className="rounded-lg border border-dashed p-8 text-center text-sm text-muted-foreground">
        {emptyMessage}
      </div>
    );
  }

  return <>{children}</>;
}
