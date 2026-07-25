// @/config/env.ts
import { z } from 'zod';

const envSchema = z.object({
  // Application
  NEXT_PUBLIC_APP_NAME: z.string().default('Lumina'),
  NEXT_PUBLIC_APP_DESCRIPTION: z.string().default('Enterprise AI Data Analyst Platform'),
  NEXT_PUBLIC_APP_URL: z.string().url().default('http://localhost:3000'),
  NEXT_PUBLIC_APP_VERSION: z.string().default('0.1.0'),

  // API Configuration
  NEXT_PUBLIC_API_URL: z.string().url().default('http://localhost:8000'),
  NEXT_PUBLIC_API_VERSION: z.string().default('v1'),
  NEXT_PUBLIC_API_TIMEOUT: z.coerce.number().default(30000),

  // Supabase Configuration
  NEXT_PUBLIC_SUPABASE_URL: z.string().url(),
  NEXT_PUBLIC_SUPABASE_ANON_KEY: z.string().min(1),
  SUPABASE_SERVICE_ROLE_KEY: z.string().min(1).optional(),

  // Authentication
  NEXT_PUBLIC_AUTH_PROVIDER: z.enum(['supabase', 'custom']).default('supabase'),
  NEXT_PUBLIC_AUTH_REDIRECT_URL: z.string().url().default('http://localhost:3000/auth/callback'),

  // Feature Flags
  NEXT_PUBLIC_ENABLE_ANALYTICS: z.coerce.boolean().default(true),
  NEXT_PUBLIC_ENABLE_ERROR_REPORTING: z.coerce.boolean().default(true),
  NEXT_PUBLIC_ENABLE_DEBUG_MODE: z.coerce.boolean().default(false),

  // Analytics
  NEXT_PUBLIC_AXIOM_TOKEN: z.string().optional(),
  NEXT_PUBLIC_AXIOM_DATASET: z.string().optional(),

  // Internationalization
  NEXT_PUBLIC_DEFAULT_LOCALE: z.string().default('en'),
  NEXT_PUBLIC_SUPPORTED_LOCALES: z.string().default('en,es,fr,de'),

  // Limits
  NEXT_PUBLIC_MAX_FILE_SIZE: z.coerce.number().default(10485760),
  NEXT_PUBLIC_MAX_UPLOAD_FILES: z.coerce.number().default(10),
  NEXT_PUBLIC_PAGE_SIZE: z.coerce.number().default(25),

  // Theme
  NEXT_PUBLIC_THEME_DEFAULT: z.enum(['light', 'dark', 'system']).default('system'),
});

export type EnvConfig = z.infer<typeof envSchema>;

let cachedEnv: EnvConfig | null = null;

export function getEnv(): EnvConfig {
  if (cachedEnv) {
    return cachedEnv;
  }

  const parsed = envSchema.safeParse(process.env);

  if (!parsed.success) {
    const errors = parsed.error.flatten().fieldErrors;
    const errorMessage = Object.entries(errors)
      .map(([field, messages]) => `${field}: ${messages.join(', ')}`)
      .join('\n');

    if (process.env.NODE_ENV === 'development') {
      console.error('❌ Invalid environment variables:\n', errorMessage);
    }

    throw new Error(`Invalid environment configuration:\n${errorMessage}`);
  }

  cachedEnv = parsed.data;
  return cachedEnv;
}

export const env = getEnv();

export function isDevelopment(): boolean {
  return process.env.NODE_ENV === 'development';
}

export function isProduction(): boolean {
  return process.env.NODE_ENV === 'production';
}

export function isTest(): boolean {
  return process.env.NODE_ENV === 'test';
}

export function getApiBaseUrl(): string {
  return `${env.NEXT_PUBLIC_API_URL}/api/${env.NEXT_PUBLIC_API_VERSION}`;
}

export function getSupabaseConfig() {
  return {
    url: env.NEXT_PUBLIC_SUPABASE_URL,
    anonKey: env.NEXT_PUBLIC_SUPABASE_ANON_KEY,
    serviceRoleKey: env.SUPABASE_SERVICE_ROLE_KEY,
  };
}