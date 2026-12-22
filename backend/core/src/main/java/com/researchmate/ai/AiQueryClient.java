package com.researchmate.ai;

import com.researchmate.common.response.ApiErrorResponse;
import com.researchmate.common.response.ApiResponse;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.http.client.ClientHttpResponse;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import tools.jackson.databind.ObjectMapper;

/**
 * Authenticated internal REST client communicating with Python AI /internal/v1/queries.
 */
@Component
public class AiQueryClient {

    private static final ParameterizedTypeReference<ApiResponse<AiQueryResponse>> RESPONSE_TYPE =
            new ParameterizedTypeReference<>() {};

    private final RestClient restClient;
    private final AiServiceProperties properties;
    private final ObjectMapper objectMapper;

    public AiQueryClient(
            RestClient aiRestClient,
            AiServiceProperties properties,
            ObjectMapper objectMapper) {
        this.restClient = aiRestClient;
        this.properties = properties;
        this.objectMapper = objectMapper;
    }

    /**
     * Execute a synchronous RAG query against the Python AI service.
     */
    public AiQueryResponse executeQuery(AiQueryRequest request) {
        String token = properties.token();
        if (token == null || token.isBlank()) {
            throw new AiServiceClientException(
                    503,
                    "AI_SERVICE_UNAVAILABLE",
                    "Internal AI service token is not configured.",
                    false,
                    request.requestId().toString());
        }

        ApiResponse<AiQueryResponse> envelope = restClient.post()
                .uri("/internal/v1/queries")
                .contentType(MediaType.APPLICATION_JSON)
                .header(HttpHeaders.AUTHORIZATION, "Bearer " + token)
                .header("X-Request-ID", request.requestId().toString())
                .header("X-API-Version", "1")
                .body(request)
                .retrieve()
                .onStatus(HttpStatusCode::isError, (req, res) -> handleErrorResponse(res, request))
                .body(RESPONSE_TYPE);

        if (envelope == null || !envelope.success() || envelope.data() == null) {
            throw new AiServiceClientException(
                    502,
                    "INTERNAL_AI_ERROR",
                    "Python AI service returned an empty or unsuccessful response envelope.",
                    false,
                    request.requestId().toString());
        }
        return envelope.data();
    }

    private void handleErrorResponse(ClientHttpResponse response, AiQueryRequest request)
            throws IOException {
        int rawStatus = response.getStatusCode().value();
        String body = new String(response.getBody().readAllBytes(), StandardCharsets.UTF_8);
        try {
            ApiErrorResponse parsed = objectMapper.readValue(body, ApiErrorResponse.class);
            if (parsed != null && parsed.error() != null) {
                throw new AiServiceClientException(
                        rawStatus,
                        parsed.error().code(),
                        parsed.error().message(),
                        parsed.error().retryable(),
                        parsed.requestId() != null
                                ? parsed.requestId()
                                : request.requestId().toString());
            }
        } catch (AiServiceClientException ex) {
            throw ex;
        } catch (Exception ignored) {
            // Fall through to generic mapped error below when upstream body is non-JSON.
        }
        throw new AiServiceClientException(
                rawStatus,
                "AI_SERVICE_ERROR",
                "Python AI service returned HTTP " + rawStatus + ".",
                rawStatus >= 500 || rawStatus == 429,
                request.requestId().toString());
    }
}
