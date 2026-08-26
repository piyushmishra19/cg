import bcrypt from 'bcryptjs';
import {
  PrismaClient,
  UserRole,
  CareJourneyStep,
  StepStatus,
  PriorAuthStatus,
  ActivityType,
  NotificationType,
} from '@prisma/client';

const prisma = new PrismaClient();
const DEMO_PASSWORD = 'demo1234';

async function main() {
  console.log('Seeding CareGate database...');

  // Clear existing data (development only)
  await prisma.activityLog.deleteMany();
  await prisma.notification.deleteMany();
  await prisma.authorizationDocument.deleteMany();
  await prisma.reportSummary.deleteMany();
  await prisma.report.deleteMany();
  await prisma.qRCodeSession.deleteMany();
  await prisma.testOrder.deleteMany();
  await prisma.diagnosticSession.deleteMany();
  await prisma.careJourneyStepStatus.deleteMany();
  await prisma.priorAuthorization.deleteMany();
  await prisma.appointment.deleteMany();
  await prisma.careJourney.deleteMany();
  await prisma.patientInsurance.deleteMany();
  await prisma.payerStaff.deleteMany();
  await prisma.diagnosticStaff.deleteMany();
  await prisma.doctor.deleteMany();
  await prisma.patient.deleteMany();
  await prisma.user.deleteMany();
  await prisma.diagnosticDepartment.deleteMany();
  await prisma.insuranceProvider.deleteMany();

  const passwordHash = await bcrypt.hash(DEMO_PASSWORD, 12);

  // Departments
  const pathology = await prisma.diagnosticDepartment.create({
    data: { name: 'Pathology', code: 'PATH', location: 'Building A, Floor 2' },
  });
  const radiology = await prisma.diagnosticDepartment.create({
    data: { name: 'Radiology', code: 'RAD', location: 'Building B, Floor 1' },
  });
  const cardiology = await prisma.diagnosticDepartment.create({
    data: { name: 'Cardiology', code: 'CARD', location: 'Building A, Floor 3' },
  });

  // Insurance
  const abcInsurance = await prisma.insuranceProvider.create({
    data: { name: 'ABC Insurance', code: 'ABC', phone: '1-800-ABC-INS' },
  });

  // Demo users
  const demoUsers = [
    { email: 'patient@caregate.demo', firstName: 'Demo', lastName: 'Patient', role: UserRole.PATIENT },
    { email: 'doctor@caregate.demo', firstName: 'Priya', lastName: 'Mehta', role: UserRole.DOCTOR },
    { email: 'diagnostic@caregate.demo', firstName: 'Raj', lastName: 'Kumar', role: UserRole.DIAGNOSTIC_STAFF },
    { email: 'payer@caregate.demo', firstName: 'Sneha', lastName: 'Patel', role: UserRole.PAYER_STAFF },
    { email: 'admin@caregate.demo', firstName: 'Admin', lastName: 'User', role: UserRole.ADMIN },
  ];

  for (const u of demoUsers) {
    await prisma.user.create({
      data: { ...u, passwordHash },
    });
  }

  // Aarav Sharma demo patient
  const aaravUser = await prisma.user.create({
    data: {
      email: 'aarav.sharma@demo.caregate',
      passwordHash,
      firstName: 'Aarav',
      lastName: 'Sharma',
      role: UserRole.PATIENT,
      phone: '+91 98765 43210',
    },
  });

  const doctorUser = await prisma.user.findUnique({ where: { email: 'doctor@caregate.demo' } });
  const diagnosticUser = await prisma.user.findUnique({ where: { email: 'diagnostic@caregate.demo' } });
  const payerUser = await prisma.user.findUnique({ where: { email: 'payer@caregate.demo' } });
  const patientDemoUser = await prisma.user.findUnique({ where: { email: 'patient@caregate.demo' } });

  if (!doctorUser || !diagnosticUser || !payerUser || !patientDemoUser) {
    throw new Error('Demo users not created');
  }

  const doctor = await prisma.doctor.create({
    data: {
      userId: doctorUser.id,
      specialty: 'Neurology',
      licenseNumber: 'MCI-12345',
      hospital: 'City General Hospital',
    },
  });

  await prisma.patient.create({ data: { userId: patientDemoUser.id } });

  const aaravPatient = await prisma.patient.create({
    data: {
      userId: aaravUser.id,
      dateOfBirth: new Date('1990-05-15'),
      gender: 'Male',
      bloodGroup: 'B+',
      medicalHistory: 'Migraine history, no major surgeries',
      currentMedications: 'Sumatriptan 50mg as needed',
      allergies: 'Penicillin',
      coordinationStage: 'INSURANCE_PENDING',
    },
  });

  await prisma.diagnosticStaff.create({
    data: { userId: diagnosticUser.id, departmentId: pathology.id, title: 'Lab Technician' },
  });

  await prisma.payerStaff.create({
    data: { userId: payerUser.id, insuranceProviderId: abcInsurance.id, title: 'Authorization Reviewer' },
  });

  await prisma.patientInsurance.create({
    data: {
      patientId: aaravPatient.id,
      insuranceProviderId: abcInsurance.id,
      policyNumber: 'POL-2024-78901',
      groupNumber: 'GRP-456',
      isPrimary: true,
    },
  });

  const careJourney = await prisma.careJourney.create({
    data: {
      patientId: aaravPatient.id,
      doctorId: doctor.id,
      title: 'Neurological Evaluation — Aarav Sharma',
      description: 'Evaluation for persistent headaches with recommended imaging and labs',
    },
  });

  const steps = [
    CareJourneyStep.CONSULTATION,
    CareJourneyStep.TESTS_ORDERED,
    CareJourneyStep.DIAGNOSTICS,
    CareJourneyStep.REPORTS_READY,
    CareJourneyStep.DOCTOR_REVIEW,
    CareJourneyStep.TREATMENT,
  ];

  const stepStatuses: StepStatus[] = [
    StepStatus.COMPLETED,
    StepStatus.COMPLETED,
    StepStatus.COMPLETED,
    StepStatus.COMPLETED,
    StepStatus.COMPLETED,
    StepStatus.IN_PROGRESS,
  ];

  for (let i = 0; i < steps.length; i++) {
    await prisma.careJourneyStepStatus.create({
      data: {
        careJourneyId: careJourney.id,
        step: steps[i],
        status: stepStatuses[i],
        completedAt: stepStatuses[i] === StepStatus.COMPLETED ? new Date() : undefined,
      },
    });
  }

  console.log('Seed complete. Demo password for all accounts: demo1234');
  console.log('Aarav Sharma demo patient: aarav.sharma@demo.caregate');
}

main()
  .catch((e) => {
    console.error(e);
    process.exit(1);
  })
  .finally(async () => {
    await prisma.$disconnect();
  });
