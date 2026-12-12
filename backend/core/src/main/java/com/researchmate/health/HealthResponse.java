package com.researchmate.health;

/**
 * Response payload for the core service health endpoint.
 */
public record HealthResponse(
        boolean success,
        String service,
        String status) {
}
