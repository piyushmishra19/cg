import { TestOrderStatus } from '@caregate/shared';
import { prisma } from '../utils/prisma';
import { AppError } from '../middleware/errorHandler';
import { env } from '../config/env';
import { logActivity } from './activity.service';
import { createNotification } from './notification.service';
import { aiService } from './ai/AIService';

export async function getDiagnosticDashboard(staffUserId: string) {
  const staff = await prisma.diagnosticStaff.findUnique({
    where: { userId: staffUserId },
    include: { department: true },
  });
  if (!staff) throw new AppError(404, 'Diagnostic staff profile not found');

  const pendingTests = await prisma.testOrder.findMany({
    where: { departmentId: staff.departmentId, status: { in: ['PENDING', 'IN_PROGRESS'] } },
    include: {
      patient: { include: { user: { select: { firstName: true, lastName: true } } } },
      department: true,
    },
    orderBy: { createdAt: 'desc' },
    take: 20,
  });

  const completedToday = await prisma.testOrder.count({
    where: {
      departmentId: staff.departmentId,
      status: 'COMPLETED',
      completedAt: { gte: new Date(new Date().setHours(0, 0, 0, 0)) },
    },
  });

  return { department: staff.department, pendingTests, completedToday };
}

export async function scanQRSession(token: string, departmentId: string, actorId: string) {
  const qrSession = await prisma.qRCodeSession.findUnique({
    where: { token },
    include: {
      diagnosticSession: {
        include: {
          patient: { include: { user: { select: { firstName: true, lastName: true } } } },
          testOrders: {
            where: { departmentId },
            include: { department: true, report: true },
          },
          careJourney: true,
        },
      },
    },
  });

  if (!qrSession) throw new AppError(404, 'Invalid QR code');
  if (new Date() > qrSession.expiresAt) throw new AppError(410, 'QR session expired');
  if (!qrSession.diagnosticSession.isActive) throw new AppError(410, 'Session no longer active');

  await logActivity({
    type: 'CHECK_IN',
    title: `Patient checked in at ${qrSession.diagnosticSession.testOrders[0]?.department?.name ?? 'department'}`,
    patientId: qrSession.diagnosticSession.patientId,
    careJourneyId: qrSession.diagnosticSession.careJourneyId,
    actorId,
    metadata: { departmentId, token },
  });

  return {
    session: qrSession.diagnosticSession,
    tests: qrSession.diagnosticSession.testOrders,
    expiresAt: qrSession.expiresAt,
  };
}

export async function updateTestOrderStatus(
  testOrderId: string,
  status: TestOrderStatus,
  actorId: string,
) {
  const testOrder = await prisma.testOrder.update({
    where: { id: testOrderId },
    data: {
      status,
      completedAt: status === 'COMPLETED' ? new Date() : undefined,
    },
    include: {
      patient: { include: { user: true } },
      department: true,
      doctor: { include: { user: true } },
    },
  });

  await logActivity({
    type: status === 'COMPLETED' ? 'TEST_COMPLETED' : 'STATUS_CHANGE',
    title: `${testOrder.testName} marked as ${status.toLowerCase().replace('_', ' ')}`,
    patientId: testOrder.patientId,
    careJourneyId: testOrder.careJourneyId,
    actorId,
    metadata: { testOrderId, status },
  });

  if (status === 'COMPLETED') {
    await createNotification({
      userId: testOrder.patient.user.id,
      type: 'TEST_COMPLETED',
      title: `${testOrder.testName} completed`,
      message: `Your ${testOrder.testName} test at ${testOrder.department.name} has been completed.`,
      link: '/dashboard/patient',
    });
  }

  return testOrder;
}

export async function getQRSessionPage(sessionId: string) {
  const session = await prisma.diagnosticSession.findUnique({
    where: { id: sessionId },
    include: {
      qrSession: true,
      patient: { include: { user: { select: { firstName: true, lastName: true } } } },
      testOrders: { include: { department: true, report: true } },
      careJourney: {
        include: { doctor: { include: { user: { select: { firstName: true, lastName: true } } } } },
      },
    },
  });

  if (!session?.qrSession) throw new AppError(404, 'Session not found');
  return session;
}

export async function uploadReport(
  testOrderId: string,
  file: { originalname: string; path: string; mimetype: string; size: number },
  actorId: string,
) {
  const testOrder = await prisma.testOrder.findUnique({
    where: { id: testOrderId },
    include: {
      patient: { include: { user: true } },
      department: true,
      doctor: { include: { user: true } },
      report: true,
    },
  });

  if (!testOrder) throw new AppError(404, 'Test order not found');
  if (testOrder.report) throw new AppError(409, 'Report already uploaded');

  const report = await prisma.report.create({
    data: {
      testOrderId,
      patientId: testOrder.patientId,
      departmentId: testOrder.departmentId,
      fileName: file.originalname,
      filePath: file.path,
      fileType: file.mimetype,
      fileSize: file.size,
      status: 'PROCESSING',
    },
  });

  await prisma.testOrder.update({
    where: { id: testOrderId },
    data: { status: 'COMPLETED', completedAt: new Date() },
  });

  await logActivity({
    type: 'REPORT_UPLOADED',
    title: `${testOrder.testName} report uploaded`,
    patientId: testOrder.patientId,
    careJourneyId: testOrder.careJourneyId,
    actorId,
    metadata: { reportId: report.id, testName: testOrder.testName },
  });

  // Generate AI summary (mock)
  const summary = await aiService.summarizeReport('', testOrder.testName);

  await prisma.reportSummary.create({
    data: {
      reportId: report.id,
      keyFindings: summary.keyFindings,
      abnormalValues: summary.abnormalValues,
      observations: summary.observations,
      clinicalSignificance: summary.clinicalSignificance,
      questionsForReview: summary.questionsForReview,
      provider: aiService.getProviderName(),
    },
  });

  await prisma.report.update({
    where: { id: report.id },
    data: { status: 'SUMMARIZED' },
  });

  await logActivity({
    type: 'AI_SUMMARY',
    title: `AI summary generated for ${testOrder.testName}`,
    patientId: testOrder.patientId,
    careJourneyId: testOrder.careJourneyId,
    actorId,
    metadata: { reportId: report.id },
  });

  await createNotification({
    userId: testOrder.patient.user.id,
    type: 'REPORT_READY',
    title: 'Your report is ready',
    message: `${testOrder.testName} report has been uploaded and summarized.`,
    link: '/dashboard/patient',
  });

  await createNotification({
    userId: testOrder.doctor.user.id,
    type: 'DOCTOR_REVIEW',
    title: 'Report pending review',
    message: `${testOrder.testName} report for ${testOrder.patient.user.firstName} ${testOrder.patient.user.lastName} is ready for review.`,
    link: '/dashboard/doctor',
  });

  return prisma.report.findUnique({
    where: { id: report.id },
    include: { summary: true, testOrder: true, department: true },
  });
}

export async function getReportById(reportId: string) {
  const report = await prisma.report.findUnique({
    where: { id: reportId },
    include: {
      summary: true,
      testOrder: true,
      department: true,
      patient: { include: { user: { select: { firstName: true, lastName: true } } } },
    },
  });
  if (!report) throw new AppError(404, 'Report not found');
  return report;
}

export async function markReportReviewed(reportId: string, reviewerId: string) {
  const report = await prisma.report.update({
    where: { id: reportId },
    data: { status: 'REVIEWED', doctorReviewed: true, reviewedAt: new Date(), reviewedBy: reviewerId },
    include: { testOrder: true, summary: true },
  });

  await logActivity({
    type: 'DOCTOR_REVIEW',
    title: `Doctor reviewed ${report.testOrder.testName} report`,
    patientId: report.patientId,
    actorId: reviewerId,
    metadata: { reportId },
  });

  return report;
}
