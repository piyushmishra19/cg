import { AISummaryResult, PAAssistantResult } from '@caregate/shared';
import { AIProvider } from './types';

const DISCLAIMER =
  'AI-generated summary. For clinician review only. Not a diagnosis.';

export class MockAIProvider implements AIProvider {
  readonly name = 'mock';

  async summarizeReport(reportText: string, testName: string): Promise<AISummaryResult> {
    // Simulate processing delay
    await new Promise((resolve) => setTimeout(resolve, 500));

    const isPathology = /cbc|lft|blood|pathology/i.test(testName);
    const isRadiology = /mri|ct|x-ray|radiology/i.test(testName);
    const isCardiology = /ecg|echo|cardiology/i.test(testName);

    if (isPathology) {
      return {
        keyFindings: [
          'Hemoglobin within normal range (14.2 g/dL)',
          'White blood cell count slightly elevated (11,200/µL)',
          'Platelet count normal (245,000/µL)',
        ],
        abnormalValues: [
          'WBC: 11,200/µL (reference: 4,000–10,000/µL) — mildly elevated',
        ],
        observations: [
          'No significant anemia detected',
          'Mild leukocytosis noted, may suggest inflammatory process',
        ],
        clinicalSignificance:
          'Mild leukocytosis may correlate with ongoing clinical symptoms. Recommend correlation with physical examination findings.',
        questionsForReview: [
          'Does the patient have signs of infection or inflammation?',
          'Should repeat CBC be ordered if symptoms persist?',
        ],
        disclaimer: DISCLAIMER,
      };
    }

    if (isRadiology) {
      return {
        keyFindings: [
          'Brain parenchyma appears normal in signal intensity',
          'No mass lesion or abnormal enhancement identified',
          'Ventricular system normal in size and configuration',
        ],
        abnormalValues: [],
        observations: [
          'Small nonspecific white matter hyperintensities in bilateral frontal regions',
          'No midline shift or herniation',
        ],
        clinicalSignificance:
          'Nonspecific white matter changes are common and may be age-related or vascular in origin. No acute intracranial pathology identified.',
        questionsForReview: [
          'Are white matter changes consistent with patient age and history?',
          'Is follow-up imaging warranted based on clinical presentation?',
        ],
        disclaimer: DISCLAIMER,
      };
    }

    if (isCardiology) {
      return {
        keyFindings: [
          'Normal sinus rhythm at 72 bpm',
          'PR interval within normal limits',
          'No ST-segment elevation or depression',
        ],
        abnormalValues: [],
        observations: [
          'Normal axis',
          'No significant arrhythmias detected during recording',
        ],
        clinicalSignificance:
          'ECG findings are within normal limits. No acute cardiac abnormalities identified on this tracing.',
        questionsForReview: [
          'Do clinical symptoms warrant extended cardiac monitoring?',
          'Any medication adjustments needed based on current presentation?',
        ],
        disclaimer: DISCLAIMER,
      };
    }

    return {
      keyFindings: [`Report processed for ${testName}`, 'Analysis based on uploaded document content'],
      abnormalValues: reportText.length > 100 ? ['See full report for detailed values'] : [],
      observations: ['Automated mock analysis — connect real AI provider for production use'],
      clinicalSignificance: 'Mock summary generated for development purposes.',
      questionsForReview: ['Please review the full report manually'],
      disclaimer: DISCLAIMER,
    };
  }

  async assistPriorAuthorization(context: {
    procedure: string;
    clinicalNotes?: string;
    patientHistory?: string;
    prompt: string;
  }): Promise<PAAssistantResult> {
    await new Promise((resolve) => setTimeout(resolve, 800));

    return {
      clinicalSummary: `Patient presents with clinical findings warranting ${context.procedure}. ${context.clinicalNotes ?? 'Clinical notes to be reviewed.'} Prior conservative management has been attempted without adequate response.`,
      medicalNecessity: `${context.procedure} is medically necessary based on documented clinical presentation, failed conservative treatment, and alignment with standard clinical guidelines for this condition. The requested procedure is the appropriate next step in the diagnostic/treatment pathway.`,
      supportingEvidence: [
        'Clinical examination findings documented in patient record',
        'Diagnostic test results supporting medical necessity',
        'Treatment history and response to prior interventions',
        'Relevant imaging/lab reports attached',
      ],
      requiredDocuments: [
        'Completed prior authorization form',
        'Clinical notes from ordering physician',
        'Relevant diagnostic reports (MRI, lab results)',
        'Treatment history documentation',
        'Insurance card copy',
      ],
      missingInformation: [
        'Specific ICD-10 diagnosis codes',
        'CPT procedure codes confirmation',
        'Date of most recent clinical evaluation',
      ],
      recommendedNextStep:
        'Review and complete missing information, attach supporting documents, then submit for payer review. Human approval required before submission.',
      disclaimer:
        'AI-generated draft. For administrative assistance only. A qualified clinician must review and approve before submission.',
    };
  }
}
