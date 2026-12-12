package com.researchmate.common.response;

import com.fasterxml.jackson.annotation.JsonProperty;

/**
 * Standardized API success response envelope.
 */
public record ApiResponse<T>(
        boolean success,
        T data,
        ApiErrorDetail error,
        @JsonProperty("request_id") String requestId) {

    public static <T> ApiResponse<T> ok(T data, String requestId) {
        return new ApiResponse<>(true, data, null, requestId);
    }
}
