import { UserRole } from '@caregate/shared';
import { prisma } from '../utils/prisma';
import { AppError } from '../middleware/errorHandler';
import { getPatientTimeline } from './activity.service';

export async function getPatientByUserId(userId: string) {
  const patient = await prisma.patient.findUnique({
    where: { userId },
    include: {
      user: { select: { id: true, email: true, firstName: true, lastName: true, phone: true } },
      insurance: { include: { insuranceProvider: true } },
    },
  });
  if (!patient) throw new AppError(404, 'Patient profile not found');
  return patient;
}

export async function getPatientById(patientId: string, requesterRole: UserRole, requesterId: string) {
  const patient = await prisma.patient.findUnique({
    where: { id: patientId },
    include: {
      user: { select: { id: true, email: true, firstName: true, lastName: true, phone: true } },
      insurance: { include: { insuranceProvider: true } },
      careJourneys: {
        where: { isActive: true },
        include: {
          doctor: { include: { user: { select: { firstName: true, lastName: true } } } },
          steps: { orderBy: { step: 'asc' } },
        },
      },
      testOrders: {
        include: {
          department: true,
          report: { include: { summary: true } },
        },
        orderBy: { createdAt: 'desc' },
      },
      priorAuthorizations: {
        include: { insuranceProvider: true },
        orderBy: { createdAt: 'desc' },
      },
    },
  });

  if (!patient) throw new AppError(404, 'Patient not found');

  if (requesterRole === UserRole.PATIENT && patient.userId !== requesterId) {
    throw new AppError(403, 'Access denied');
  }

  return patient;
}

export async function getPatientDashboard(userId: string) {
  const patient = await getPatientByUserId(userId);

  const [careJourneys, testOrders, reports, authorizations, appointments, timeline] =
    await Promise.all([
      prisma.careJourney.findMany({
        where: { patientId: patient.id, isActive: true },
        include: {
          doctor: { include: { user: { select: { firstName: true, lastName: true } } } },
          steps: { orderBy: { step: 'asc' } },
        },
      }),
      prisma.testOrder.findMany({
        where: { patientId: patient.id },
        include: { department: true, report: true },
        orderBy: { createdAt: 'desc' },
      }),
      prisma.report.findMany({
        where: { patientId: patient.id },
        include: { testOrder: true, department: true, summary: true },
        orderBy: { uploadedAt: 'desc' },
      }),
      prisma.priorAuthorization.findMany({
        where: { patientId: patient.id },
        include: { insuranceProvider: true },
        orderBy: { createdAt: 'desc' },
      }),
      prisma.appointment.findMany({
        where: { patientId: patient.id, scheduledAt: { gte: new Date() } },
        include: { doctor: { include: { user: { select: { firstName: true, lastName: true } } } } },
        orderBy: { scheduledAt: 'asc' },
        take: 5,
      }),
      getPatientTimeline(patient.id),
    ]);

  const activeJourneys = careJourneys.length;
  const pendingTests = testOrders.filter((t) => t.status === 'PENDING' || t.status === 'IN_PROGRESS').length;
  const reportsAvailable = reports.filter((r) => r.status !== 'REVIEWED').length;
  const activeAuthorizations = authorizations.filter(
    (a) => !['APPROVED', 'DENIED'].includes(a.status),
  ).length;

  return {
    patient,
    stats: { activeJourneys, pendingTests, reportsAvailable, activeAuthorizations },
    careJourneys,
    testOrders,
    reports,
    authorizations,
    appointments,
    timeline,
  };
}
