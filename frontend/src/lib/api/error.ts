import axios from "axios";

import { ApiErrorResponse, ApiException } from "@/types/api.types";

function isApiErrorResponse(payload: unknown): payload is ApiErrorResponse {
  if (typeof payload !== "object" || payload === null) {
    return false;
  }
  const record = payload as Record<string, unknown>;
  if (record.success !== false || typeof record.error !== "object" || record.error === null) {
    return false;
  }
  const errorObj = record.error as Record<string, unknown>;
  return typeof errorObj.code === "string" && typeof errorObj.message === "string";
}

export function toApiException(error: unknown): ApiException {
  if (error instanceof ApiException) {
    return error;
  }

  if (axios.isAxiosError(error)) {
    const status = error.response?.status ?? 0;
    const responseData = error.response?.data;

    if (isApiErrorResponse(responseData)) {
      return new ApiException({
        status,
        code: responseData.error.code,
        message: responseData.error.message,
        details: responseData.error.details,
        requestId: responseData.request_id,
        retryable: responseData.error.retryable,
        timestamp: responseData.timestamp,
      });
    }

    if (error.code === "ECONNABORTED") {
      return new ApiException({
        status: status || 504,
        code: "REQUEST_TIMEOUT",
        message: "The request timed out. Please try again.",
        retryable: true,
      });
    }

    if (!error.response) {
      return new ApiException({
        status: 0,
        code: "NETWORK_ERROR",
        message: "Unable to reach the server. Please check your connection.",
        retryable: true,
      });
    }

    return new ApiException({
      status,
      code: "API_REQUEST_FAILED",
      message: error.message || "An unexpected API error occurred.",
      retryable: status >= 500,
    });
  }

  if (error instanceof Error) {
    return new ApiException({
      status: 0,
      code: "UNEXPECTED_CLIENT_ERROR",
      message: error.message || "An unexpected error occurred.",
      retryable: false,
    });
  }

  return new ApiException({
    status: 0,
    code: "UNEXPECTED_CLIENT_ERROR",
    message: "An unexpected error occurred.",
    retryable: false,
  });
}
