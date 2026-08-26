import app from './app';
import { env } from './config/env';
import { connectDatabase, disconnectDatabase } from './utils/prisma';

async function main() {
  await connectDatabase();

  const server = app.listen(env.port, () => {
    console.log(`CareGate API running on http://localhost:${env.port}`);
    console.log(`Environment: ${env.nodeEnv}`);
    console.log(`AI Provider: ${env.aiProvider} (mock services for development)`);
  });

  const shutdown = async () => {
    console.log('Shutting down...');
    server.close();
    await disconnectDatabase();
    process.exit(0);
  };

  process.on('SIGINT', shutdown);
  process.on('SIGTERM', shutdown);
}

main().catch((error) => {
  console.error('Failed to start server:', error);
  process.exit(1);
});
