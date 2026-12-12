package com.researchmate.common.exception;

import org.springframework.http.HttpStatus;

/**
 * Core application error codes aligned with the API error-handling specification.
 */
public enum ErrorCode {
    VALIDATION_FAILED(HttpStatus.BAD_REQUEST, false, "Please correct the invalid fields."),
    INVALID_REQUEST(HttpStatus.BAD_REQUEST, false, "Malformed or unreadable request."),
    RESOURCE_NOT_FOUND(HttpStatus.NOT_FOUND, false, "The requested resource was not found."),
    INTERNAL_SERVER_ERROR(HttpStatus.INTERNAL_SERVER_ERROR, false, "An unexpected error occurred.");

    private final HttpStatus httpStatus;
    private final boolean retryable;
    private final String defaultMessage;

    ErrorCode(HttpStatus httpStatus, boolean retryable, String defaultMessage) {
        this.httpStatus = httpStatus;
        this.retryable = retryable;
        this.defaultMessage = defaultMessage;
    }

    public HttpStatus getHttpStatus() {
        return httpStatus;
    }

    public boolean isRetryable() {
        return retryable;
    }

    public String getDefaultMessage() {
        return defaultMessage;
    }
}
