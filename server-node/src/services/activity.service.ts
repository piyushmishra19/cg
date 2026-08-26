import { ActivityType, Prisma } from '@prisma/client';
import { prisma } from '../utils/prisma';

interface LogActivityInput {
  type: ActivityType;
  title: string;
  description?: string;
  patientId?: string;
  careJourneyId?: string;
  priorAuthorizationId?: string;
  actorId?: string;
  metadata?: Prisma.InputJsonValue;
}

export async function logActivity(input: LogActivityInput) {
  return prisma.activityLog.create({ data: input });
}

export async function getPatientTimeline(patientId: string, limit = 50) {
  return prisma.activityLog.findMany({
    where: { patientId },
    orderBy: { createdAt: 'desc' },
    take: limit,
    include: {
      actor: { select: { firstName: true, lastName: true, role: true } },
    },
  });
}

export async function getCareJourneyTimeline(careJourneyId: string, limit = 50) {
  return prisma.activityLog.findMany({
    where: { careJourneyId },
    orderBy: { createdAt: 'desc' },
    take: limit,
    include: {
      actor: { select: { firstName: true, lastName: true, role: true } },
    },
  });
}
