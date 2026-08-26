import { useState, type ReactNode } from 'react';
import { Button } from '@/components/ui/button';
import type { AiAdvisoryResponse, AiSource } from '@/services/api';

function SourceList({ sources }: { sources: AiSource[] }) {
  if (!sources.length) {
    return <p className="text-sm text-muted-foreground">No source documents were retrieved.</p>;
  }
  return (
    <ul className="space-y-2">
      {sources.map((source) => (
        <li key={source.chunk_id} className="rounded-md border bg-muted/30 p-3 text-sm">
          <p className="font-medium text-navy">{source.title}</p>
          <p className="text-xs text-muted-foreground">
            {source.source_type}
            {source.source_id ? ` · ${source.source_id}` : ''} · score {source.score}
          </p>
          <p className="mt-1 text-muted-foreground">{source.excerpt}</p>
        </li>
      ))}
    </ul>
  );
}

export function AiAssistantPanel({
  title,
  description,
  actionLabel,
  disabled,
  onRun,
  extra,
}: {
  title: string;
  description: string;
  actionLabel: string;
  disabled?: boolean;
  onRun: () => Promise<AiAdvisoryResponse | null | undefined>;
  extra?: ReactNode;
}) {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');
  const [result, setResult] = useState<AiAdvisoryResponse | null>(null);

  const run = async () => {
    setBusy(true);
    setError('');
    try {
      const data = await onRun();
      setResult(data ?? null);
    } catch (err) {
      setResult(null);
      setError(err instanceof Error ? err.message : 'AI request failed');
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-3">
      <div>
        <p className="font-medium text-navy">{title}</p>
        <p className="text-sm text-muted-foreground">{description}</p>
      </div>
      {extra}
      <Button
        type="button"
        className="bg-teal hover:bg-teal/90"
        onClick={() => void run()}
        disabled={disabled || busy}
      >
        {busy ? 'Reviewing…' : actionLabel}
      </Button>
      {error && <p className="text-sm text-destructive">{error}</p>}
      {result && (
        <div className="space-y-3 rounded-xl border bg-card p-4">
          <p className="text-xs text-muted-foreground">{result.advisory_notice}</p>
          <p className="text-sm text-navy">{result.generated_response}</p>
          {result.known_facts?.length > 0 && (
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Known facts</p>
              <ul className="mt-1 list-disc pl-5 text-sm text-muted-foreground">
                {result.known_facts.slice(0, 8).map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          )}
          {result.findings && result.findings.length > 0 && (
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Findings (from records)</p>
              <ul className="mt-1 list-disc pl-5 text-sm text-muted-foreground">
                {result.findings.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          )}
          {result.missing_information && result.missing_information.length > 0 && (
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Missing information</p>
              <ul className="mt-1 list-disc pl-5 text-sm text-muted-foreground">
                {result.missing_information.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          )}
          {result.evidence_found && (
            <p className="text-sm text-muted-foreground">
              Evidence hints found: {result.evidence_found.length ? result.evidence_found.join(', ') : 'none'}
            </p>
          )}
          {result.evidence_missing && result.evidence_missing.length > 0 && (
            <p className="text-sm text-muted-foreground">Possible gaps: {result.evidence_missing.join(', ')}</p>
          )}
          {result.follow_up_questions && result.follow_up_questions.length > 0 && (
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Follow-up questions</p>
              <ul className="mt-1 list-disc pl-5 text-sm text-muted-foreground">
                {result.follow_up_questions.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          )}
          {result.questions_for_provider && result.questions_for_provider.length > 0 && (
            <div>
              <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">Questions for the provider</p>
              <ul className="mt-1 list-disc pl-5 text-sm text-muted-foreground">
                {result.questions_for_provider.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </div>
          )}
          <SourceList sources={result.sources ?? []} />
          <p className="text-xs text-muted-foreground">
            Confidence {result.confidence} · {result.provider}/{result.model} · audit {result.audit_id} · {result.timestamp}
          </p>
        </div>
      )}
    </div>
  );
}
