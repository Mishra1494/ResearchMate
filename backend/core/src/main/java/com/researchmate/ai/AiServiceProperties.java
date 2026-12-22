package com.researchmate.ai;

import org.springframework.boot.context.properties.ConfigurationProperties;

/**
 * Configuration properties for internal Core-to-AI REST calls.
 */
@ConfigurationProperties(prefix = "ai.service")
public record AiServiceProperties(
        String baseUrl,
        String token,
        int connectTimeoutMs,
        int readTimeoutMs) {

    public AiServiceProperties {
        if (baseUrl == null || baseUrl.isBlank()) {
            baseUrl = "http://127.0.0.1:8001";
        }
        if (connectTimeoutMs <= 0) {
            connectTimeoutMs = 5000;
        }
        if (readTimeoutMs <= 0) {
            readTimeoutMs = 90000;
        }
    }
}
