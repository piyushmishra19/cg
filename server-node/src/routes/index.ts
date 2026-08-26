import { Router } from 'express';
import authRoutes from './auth.routes';

const router = Router();

router.get('/health', (_req, res) => {
  res.json({
    success: true,
    data: {
      status: 'healthy',
      service: 'CareGate API',
      version: '0.1.0',
      timestamp: new Date().toISOString(),
    },
  });
});

router.use('/auth', authRoutes);

export default router;
