package com.researchmate;

import org.springframework.boot.SpringApplication;
import org.springframework.boot.autoconfigure.SpringBootApplication;
import org.springframework.boot.context.properties.ConfigurationPropertiesScan;

/**
 * Entry point for the ResearchMate Core Backend service.
 */
@SpringBootApplication
@ConfigurationPropertiesScan
public class ResearchMateApplication {

    public static void main(String[] args) {
        SpringApplication.run(ResearchMateApplication.class, args);
    }
}
