package com.researchmate.health;

import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.ResponseEntity;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Exposes the public health check endpoint for ResearchMate Core.
 */
@RestController
@RequestMapping("/api/v1/health")
public class HealthController {

    private final String serviceName;

    public HealthController(@Value("${spring.application.name:researchmate-core}") String serviceName) {
        this.serviceName = serviceName;
    }

    @GetMapping
    public ResponseEntity<HealthResponse> health() {
        return ResponseEntity.ok(new HealthResponse(true, serviceName, "UP"));
    }
}
