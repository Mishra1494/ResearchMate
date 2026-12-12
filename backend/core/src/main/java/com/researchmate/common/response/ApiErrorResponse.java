package com.researchmate.common.response;

import com.fasterxml.jackson.annotation.JsonProperty;
import com.researchmate.common.exception.ErrorCode;
import java.time.Instant;
import java.util.Collections;
import java.util.Map;

/**
 * Standardized API error response envelope.
 */
public record ApiErrorResponse(
        boolean success,
        Object data,
        ApiErrorDetail error,
        @JsonProperty("request_id") String requestId,
        Instant timestamp) {

    public static ApiErrorResponse of(
            ErrorCode errorCode,
            String message,
            Map<String, Object> details,
            String requestId) {
        Map<String, Object> safeDetails = details != null ? details : Collections.emptyMap();
        String safeMessage = message != null ? message : errorCode.getDefaultMessage();
        return new ApiErrorResponse(
                false,
                null,
                new ApiErrorDetail(errorCode.name(), safeMessage, safeDetails, errorCode.isRetryable()),
                requestId,
                Instant.now());
    }
}
