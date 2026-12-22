const DEFAULT_APP_NAME = "ResearchMate";
const DEFAULT_APP_ENV = "development";
const DEFAULT_API_BASE_URL = "http://localhost:8080/api/v1";

export type AppEnvironment = "development" | "staging" | "production";

function normalizeEnv(value: string | undefined): AppEnvironment {
  if (value === "production" || value === "staging") {
    return value;
  }
  return DEFAULT_APP_ENV;
}

export const env = {
  appName: process.env.NEXT_PUBLIC_APP_NAME?.trim() || DEFAULT_APP_NAME,
  appEnv: normalizeEnv(process.env.NEXT_PUBLIC_APP_ENV?.trim()),
  apiBaseUrl: (process.env.NEXT_PUBLIC_API_BASE_URL?.trim() || DEFAULT_API_BASE_URL).replace(
    /\/+$/,
    "",
  ),
  supabaseUrl: process.env.NEXT_PUBLIC_SUPABASE_URL?.trim() || "",
  supabasePublishableKey: process.env.NEXT_PUBLIC_SUPABASE_PUBLISHABLE_KEY?.trim() || "",
} as const;
