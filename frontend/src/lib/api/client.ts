import axios, { AxiosInstance, AxiosRequestConfig } from "axios";

import { env } from "@/config/env";
import { toApiException } from "@/lib/api/error";
import { API_TIMEOUT_MS, REQUEST_ID_HEADER } from "@/lib/constants/app";
import { ApiResponse } from "@/types/api.types";

function generateRequestId(): string {
  if (typeof crypto !== "undefined" && typeof crypto.randomUUID === "function") {
    return crypto.randomUUID();
  }
  return `req-${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
}

/**
 * Centralized Axios client targeting the Java Spring Boot Core Backend (/api/v1).
 * Uses `withCredentials: true` for HTTP-only session cookies (never stores tokens in localStorage).
 */
export const apiClient: AxiosInstance = axios.create({
  baseURL: env.apiBaseUrl,
  timeout: API_TIMEOUT_MS,
  withCredentials: true,
  headers: {
    "Content-Type": "application/json",
    Accept: "application/json",
  },
});

apiClient.interceptors.request.use((config) => {
  if (!config.headers.has(REQUEST_ID_HEADER)) {
    config.headers.set(REQUEST_ID_HEADER, generateRequestId());
  }
  return config;
});

apiClient.interceptors.response.use(
  (response) => response,
  (error: unknown) => Promise.reject(toApiException(error)),
);

export async function apiRequest<T>(config: AxiosRequestConfig): Promise<T> {
  const response = await apiClient.request<ApiResponse<T>>(config);
  return response.data.data;
}

/**
 * Builds a full SSE endpoint URL against the Java Core Backend base URL.
 */
export function createSseUrl(path: string): string {
  const normalizedPath = path.startsWith("/") ? path : `/${path}`;
  return `${env.apiBaseUrl}${normalizedPath}`;
}
