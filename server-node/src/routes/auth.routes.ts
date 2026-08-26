import { Router, Response, NextFunction } from 'express';
import { loginSchema, registerSchema, forgotPasswordSchema } from '@caregate/shared';
import { registerUser, loginUser, getUserById } from '../services/auth.service';
import { authenticate, AuthRequest } from '../middleware/auth';

const router = Router();

router.post('/register', async (req, res: Response, next: NextFunction) => {
  try {
    const data = registerSchema.parse(req.body);
    const result = await registerUser(data);
    res.status(201).json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

router.post('/login', async (req, res: Response, next: NextFunction) => {
  try {
    const data = loginSchema.parse(req.body);
    const result = await loginUser(data.email, data.password);
    res.json({ success: true, data: result });
  } catch (error) {
    next(error);
  }
});

router.post('/forgot-password', async (req, res: Response, next: NextFunction) => {
  try {
    forgotPasswordSchema.parse(req.body);
    // MVP: mock password reset — no email integration
    res.json({
      success: true,
      message: 'If an account exists with this email, password reset instructions have been sent.',
    });
  } catch (error) {
    next(error);
  }
});

router.get('/me', authenticate, async (req: AuthRequest, res: Response, next: NextFunction) => {
  try {
    const user = await getUserById(req.user!.userId);
    res.json({ success: true, data: user });
  } catch (error) {
    next(error);
  }
});

export default router;
