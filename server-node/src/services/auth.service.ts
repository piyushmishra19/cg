import bcrypt from 'bcryptjs';
import { UserRole } from '@caregate/shared';
import { prisma } from '../utils/prisma';
import { signToken } from '../utils/jwt';
import { AppError } from '../middleware/errorHandler';

const SALT_ROUNDS = 12;

interface RegisterData {
  email: string;
  password: string;
  firstName: string;
  lastName: string;
  role: UserRole;
  phone?: string;
}

export async function registerUser(data: RegisterData) {
  const existing = await prisma.user.findUnique({ where: { email: data.email } });
  if (existing) {
    throw new AppError(409, 'Email already registered');
  }

  const passwordHash = await bcrypt.hash(data.password, SALT_ROUNDS);

  const user = await prisma.user.create({
    data: {
      email: data.email,
      passwordHash,
      firstName: data.firstName,
      lastName: data.lastName,
      role: data.role,
      phone: data.phone,
    },
  });

  await createRoleProfile(user.id, data.role, data.firstName, data.lastName);

  const token = signToken({
    userId: user.id,
    email: user.email,
    role: user.role as UserRole,
  });

  return {
    token,
    user: sanitizeUser(user),
  };
}

export async function loginUser(email: string, password: string) {
  const user = await prisma.user.findUnique({ where: { email } });
  if (!user || !user.isActive) {
    throw new AppError(401, 'Invalid email or password');
  }

  const valid = await bcrypt.compare(password, user.passwordHash);
  if (!valid) {
    throw new AppError(401, 'Invalid email or password');
  }

  const token = signToken({
    userId: user.id,
    email: user.email,
    role: user.role as UserRole,
  });

  return {
    token,
    user: sanitizeUser(user),
  };
}

export async function getUserById(userId: string) {
  const user = await prisma.user.findUnique({ where: { id: userId } });
  if (!user) {
    throw new AppError(404, 'User not found');
  }
  return sanitizeUser(user);
}

async function createRoleProfile(
  userId: string,
  role: UserRole,
  firstName: string,
  lastName: string,
) {
  switch (role) {
    case UserRole.PATIENT:
      await prisma.patient.create({ data: { userId } });
      break;
    case UserRole.DOCTOR:
      await prisma.doctor.create({
        data: {
          userId,
          specialty: 'General Medicine',
        },
      });
      break;
    case UserRole.DIAGNOSTIC_STAFF: {
      const dept = await prisma.diagnosticDepartment.findFirst();
      if (dept) {
        await prisma.diagnosticStaff.create({
          data: { userId, departmentId: dept.id, title: 'Technician' },
        });
      }
      break;
    }
    case UserRole.PAYER_STAFF: {
      const provider = await prisma.insuranceProvider.findFirst();
      if (provider) {
        await prisma.payerStaff.create({
          data: { userId, insuranceProviderId: provider.id, title: 'Reviewer' },
        });
      }
      break;
    }
    case UserRole.ADMIN:
      break;
  }
}

function sanitizeUser(user: {
  id: string;
  email: string;
  firstName: string;
  lastName: string;
  role: string;
  phone: string | null;
  createdAt: Date;
}) {
  return {
    id: user.id,
    email: user.email,
    firstName: user.firstName,
    lastName: user.lastName,
    role: user.role,
    phone: user.phone,
    createdAt: user.createdAt,
  };
}
