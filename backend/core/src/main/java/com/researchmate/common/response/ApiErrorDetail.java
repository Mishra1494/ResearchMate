package com.researchmate.common.response;

import java.util.Map;

/**
 * Structured error payload following the ResearchMate error contract.
 */
public record ApiErrorDetail(
        String code,
        String message,
        Map<String, Object> details,
        boolean retryable) {
}
