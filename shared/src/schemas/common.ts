import { z } from 'zod';
import {
  CareJourneyStep,
  CoordinationStage,
  PriorAuthStatus,
  StepStatus,
  TestOrderStatus,
} from '../types';

export const paginationSchema = z.object({
  page: z.coerce.number().int().min(1).default(1),
  pageSize: z.coerce.number().int().min(1).max(100).default(20),
});

export const createCareJourneySchema = z.object({
  patientId: z.string().uuid(),
  doctorId: z.string().uuid(),
  title: z.string().min(1).max(200),
  description: z.string().optional(),
});

export const createTestOrderSchema = z.object({
  careJourneyId: z.string().uuid(),
  patientId: z.string().uuid(),
  testName: z.string().min(1).max(200),
  departmentId: z.string().uuid(),
  scheduledDate: z.string().datetime().optional(),
  notes: z.string().optional(),
});

export const updateTestOrderStatusSchema = z.object({
  status: z.nativeEnum(TestOrderStatus),
});

export const createDiagnosticSessionSchema = z.object({
  careJourneyId: z.string().uuid(),
  patientId: z.string().uuid(),
  testOrderIds: z.array(z.string().uuid()).min(1),
});

export const scanQRSchema = z.object({
  departmentId: z.string().uuid(),
});

export const createPriorAuthSchema = z.object({
  patientId: z.string().uuid(),
  doctorId: z.string().uuid(),
  careJourneyId: z.string().uuid().optional(),
  procedure: z.string().min(1).max(300),
  insuranceProviderId: z.string().uuid(),
  clinicalNotes: z.string().optional(),
  priority: z.enum(['LOW', 'NORMAL', 'HIGH', 'URGENT']).default('NORMAL'),
});

export const updatePriorAuthStatusSchema = z.object({
  status: z.nativeEnum(PriorAuthStatus),
  notes: z.string().optional(),
});

export const updateCoordinationStageSchema = z.object({
  stage: z.nativeEnum(CoordinationStage),
});

export const updateCareJourneyStepSchema = z.object({
  step: z.nativeEnum(CareJourneyStep),
  status: z.nativeEnum(StepStatus),
});

export const paAssistantSchema = z.object({
  priorAuthorizationId: z.string().uuid(),
  prompt: z.string().min(1).max(2000),
});

export type PaginationInput = z.infer<typeof paginationSchema>;
export type CreateCareJourneyInput = z.infer<typeof createCareJourneySchema>;
export type CreateTestOrderInput = z.infer<typeof createTestOrderSchema>;
export type CreateDiagnosticSessionInput = z.infer<typeof createDiagnosticSessionSchema>;
export type CreatePriorAuthInput = z.infer<typeof createPriorAuthSchema>;
