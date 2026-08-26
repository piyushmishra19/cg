import { AISummaryResult, PAAssistantResult } from '@caregate/shared';
import { env } from '../../config/env';
import { MockAIProvider } from './MockAIProvider';
import { AIProvider } from './types';

class AIService {
  private provider: AIProvider;

  constructor() {
    this.provider = this.createProvider();
  }

  private createProvider(): AIProvider {
    switch (env.aiProvider) {
      case 'openai':
        // Future: return new OpenAIProvider(env.openaiApiKey!)
        console.warn('[AIService] OpenAI provider not yet implemented, using mock');
        return new MockAIProvider();
      case 'gemini':
        // Future: return new GeminiProvider(env.geminiApiKey!)
        console.warn('[AIService] Gemini provider not yet implemented, using mock');
        return new MockAIProvider();
      case 'mock':
      default:
        return new MockAIProvider();
    }
  }

  getProviderName(): string {
    return this.provider.name;
  }

  async summarizeReport(reportText: string, testName: string): Promise<AISummaryResult> {
    return this.provider.summarizeReport(reportText, testName);
  }

  async assistPriorAuthorization(context: {
    procedure: string;
    clinicalNotes?: string;
    patientHistory?: string;
    prompt: string;
  }): Promise<PAAssistantResult> {
    return this.provider.assistPriorAuthorization(context);
  }
}

export const aiService = new AIService();
