import { AISummaryResult, PAAssistantResult } from '@caregate/shared';

export interface AIProvider {
  readonly name: string;
  summarizeReport(reportText: string, testName: string): Promise<AISummaryResult>;
  assistPriorAuthorization(
    context: {
      procedure: string;
      clinicalNotes?: string;
      patientHistory?: string;
      prompt: string;
    },
  ): Promise<PAAssistantResult>;
}

export interface AIServiceConfig {
  provider: string;
  openaiApiKey?: string;
  geminiApiKey?: string;
}
