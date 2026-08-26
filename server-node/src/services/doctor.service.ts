import { CoordinationStage, UserRole } from '@caregate/shared';
import { prisma } from '../utils/prisma';
import { AppError } from '../middleware/errorHandler';
import { getCareJourneyTimeline } from './activity.service';

export async function getDoctorDashboard(doctorUserId: string) {
  const doctor = await prisma.doctor.findUnique({ where: { userId: doctorUserId } });
  if (!doctor) throw new AppError(404, 'Doctor profile not found');

  const today = new Date();
  today.setHours(0, 0, 0, 0);
  const tomorrow = new Date(today);
  tomorrow.setDate(tomorrow.getDate() + 1);

  const [patients, todayAppointments, pendingReports, pendingTests, authorizations, alerts] =
    await Promise.all([
      prisma.patient.findMany({
        where: {
          OR: [
            { careJourneys: { some: { doctorId: doctor.id, isActive: true } } },
            { testOrders: { some: { doctorId: doctor.id } } },
          ],
        },
        include: {
          user: { select: { firstName: true, lastName: true, email: true } },
          careJourneys: {
            where: { doctorId: doctor.id, isActive: true },
            take: 1,
            include: { steps: true },
          },
          testOrders: {
            where: { doctorId: doctor.id, status: { in: ['PENDING', 'IN_PROGRESS'] } },
          },
          priorAuthorizations: {
            where: { doctorId: doctor.id, status: { notIn: ['APPROVED', 'DENIED'] } },
          },
        },
      }),
      prisma.appointment.findMany({
        where: { doctorId: doctor.id, scheduledAt: { gte: today, lt: tomorrow } },
        include: {
          patient: { include: { user: { select: { firstName: true, lastName: true } } } },
        },
        orderBy: { scheduledAt: 'asc' },
      }),
      prisma.report.findMany({
        where: {
          testOrder: { doctorId: doctor.id },
          doctorReviewed: false,
          status: 'SUMMARIZED',
        },
        include: {
          patient: { include: { user: { select: { firstName: true, lastName: true } } } },
          testOrder: true,
          summary: true,
        },
        take: 10,
      }),
      prisma.testOrder.findMany({
        where: { doctorId: doctor.id, status: { in: ['PENDING', 'IN_PROGRESS'] } },
        include: {
          patient: { include: { user: { select: { firstName: true, lastName: true } } } },
          department: true,
        },
        take: 10,
      }),
      prisma.priorAuthorization.findMany({
        where: { doctorId: doctor.id },
        include: {
          patient: { include: { user: { select: { firstName: true, lastName: true } } } },
          insuranceProvider: true,
        },
        orderBy: { updatedAt: 'desc' },
        take: 10,
      }),
      prisma.notification.findMany({
        where: { userId: doctorUserId, isRead: false },
        orderBy: { createdAt: 'desc' },
        take: 5,
      }),
    ]);

  const coordinationBoard = Object.values(CoordinationStage).reduce(
    (acc, stage) => {
      acc[stage] = patients.filter((p) => p.coordinationStage === stage);
      return acc;
    },
    {} as Record<CoordinationStage, typeof patients>,
  );

  return {
    stats: {
      todayPatients: todayAppointments.length,
      pendingReports: pendingReports.length,
      pendingTests: pendingTests.length,
      activeAuthorizations: authorizations.filter((a) => !['APPROVED', 'DENIED'].includes(a.status)).length,
    },
    todayAppointments,
    pendingReports,
    pendingTests,
    authorizations,
    alerts,
    coordinationBoard,
  };
}

export async function updatePatientStage(
  patientId: string,
  stage: CoordinationStage,
  actorId: string,
) {
  const patient = await prisma.patient.update({
    where: { id: patientId },
    data: { coordinationStage: stage },
    include: { user: { select: { firstName: true, lastName: true } } },
  });

  const { logActivity } = await import('./activity.service');
  await logActivity({
    type: 'STATUS_CHANGE',
    title: `Patient moved to ${stage.replace(/_/g, ' ').toLowerCase()}`,
    patientId,
    actorId,
    metadata: { stage },
  });

  return patient;
}

export async function getCareJourneyById(id: string) {
  const journey = await prisma.careJourney.findUnique({
    where: { id },
    include: {
      patient: { include: { user: { select: { firstName: true, lastName: true } } } },
      doctor: { include: { user: { select: { firstName: true, lastName: true } } } },
      steps: { orderBy: { step: 'asc' } },
      testOrders: { include: { department: true, report: { include: { summary: true } } } },
      diagnosticSessions: { include: { qrSession: true } },
      priorAuthorizations: { include: { insuranceProvider: true } },
    },
  });

  if (!journey) throw new AppError(404, 'Care journey not found');

  const timeline = await getCareJourneyTimeline(id);
  return { ...journey, timeline };
}
