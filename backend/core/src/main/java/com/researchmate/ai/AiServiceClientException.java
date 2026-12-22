package com.researchmate.ai;

/**
 * Controlled exception representing failed internal Core-to-AI HTTP calls.
 */
public class AiServiceClientException extends RuntimeException {

    private final int httpStatus;
    private final String errorCode;
    private final boolean retryable;
    private final String requestId;

    public AiServiceClientException(
            int httpStatus,
            String errorCode,
            String message,
            boolean retryable,
            String requestId) {
        super(message);
        this.httpStatus = httpStatus;
        this.errorCode = errorCode;
        this.retryable = retryable;
        this.requestId = requestId;
    }

    public int getHttpStatus() {
        return httpStatus;
    }

    public String getErrorCode() {
        return errorCode;
    }

    public boolean isRetryable() {
        return retryable;
    }

    public String getRequestId() {
        return requestId;
    }
}
