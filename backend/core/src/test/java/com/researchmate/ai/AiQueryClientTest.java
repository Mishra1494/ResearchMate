package com.researchmate.ai;

import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.assertThatThrownBy;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.header;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.jsonPath;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.method;
import static org.springframework.test.web.client.match.MockRestRequestMatchers.requestTo;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withSuccess;
import static org.springframework.test.web.client.response.MockRestResponseCreators.withUnauthorizedRequest;

import java.util.List;
import java.util.UUID;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import org.springframework.http.HttpHeaders;
import org.springframework.http.HttpMethod;
import org.springframework.http.MediaType;
import org.springframework.test.web.client.MockRestServiceServer;
import org.springframework.web.client.RestClient;
import tools.jackson.databind.ObjectMapper;

class AiQueryClientTest {

    private MockRestServiceServer mockServer;
    private AiQueryClient client;

    @BeforeEach
    void setUp() {
        RestClient.Builder builder = RestClient.builder().baseUrl("http://127.0.0.1:8001");
        this.mockServer = MockRestServiceServer.bindTo(builder).build();
        AiServiceProperties props =
                new AiServiceProperties("http://127.0.0.1:8001", "test-service-token", 3000, 30000);
        this.client = new AiQueryClient(builder.build(), props, new ObjectMapper());
    }

    @Test
    void executeQuerySendsAuthenticatedContractAndParsesCompletedCitations() {
        UUID requestId = UUID.randomUUID();
        UUID paperId = UUID.randomUUID();
        UUID fileId = UUID.randomUUID();
        UUID chunkId = UUID.randomUUID();
        UUID queryId = UUID.randomUUID();

        String responseJson = """
                {
                  "success": true,
                  "data": {
                    "query_id": "%s",
                    "status": "COMPLETED",
                    "answer": {
                      "text": "Attention tiling reduces memory traffic [1].",
                      "evidence_grounded": true
                    },
                    "citations": [
                      {
                        "citation_number": 1,
                        "paper_id": "%s",
                        "paper_file_id": "%s",
                        "source_chunk_id": "%s",
                        "paper_title": "FlashAttention",
                        "page_number": 4,
                        "section": "Method",
                        "evidence_text": "IO-aware tiling minimizes HBM accesses."
                      }
                    ],
                    "retrieval_metadata": {
                      "retrieval_method": "HYBRID",
                      "retrieved_chunks": 6,
                      "reranked_chunks": 4,
                      "context_chunks": 2,
                      "reranking_applied": true,
                      "reranker_fallback_used": true,
                      "execution_time_ms": 45
                    },
                    "model_metadata": {
                      "provider": "openai_compatible",
                      "model": "gpt-4o-mini",
                      "prompt_version": "rag-v1.0"
                    },
                    "created_at": "2026-12-22T10:00:00Z"
                  },
                  "error": null,
                  "request_id": "%s"
                }
                """.formatted(queryId, paperId, fileId, chunkId, requestId);

        mockServer.expect(requestTo("http://127.0.0.1:8001/internal/v1/queries"))
                .andExpect(method(HttpMethod.POST))
                .andExpect(header(HttpHeaders.AUTHORIZATION, "Bearer test-service-token"))
                .andExpect(header("X-Request-ID", requestId.toString()))
                .andExpect(header("X-API-Version", "1"))
                .andExpect(jsonPath("$.scope.paper_ids[0]").value(paperId.toString()))
                .andRespond(withSuccess(responseJson, MediaType.APPLICATION_JSON));

        AiQueryRequest req = new AiQueryRequest(
                requestId,
                UUID.randomUUID(),
                UUID.randomUUID(),
                UUID.randomUUID(),
                UUID.randomUUID(),
                new AiQueryRequest.QueryPayload("How does attention tiling help?", "en"),
                new AiQueryRequest.ScopePayload("WORKSPACE", List.of(paperId), null, null),
                new AiQueryRequest.RetrievalOptionsPayload(10, null, null, null, true, true, false, null),
                new AiQueryRequest.GenerationOptionsPayload(0.2, 1500));

        AiQueryResponse response = client.executeQuery(req);

        assertThat(response.queryId()).isEqualTo(queryId);
        assertThat(response.status()).isEqualTo("COMPLETED");
        assertThat(response.isInsufficientEvidence()).isFalse();
        assertThat(response.citations()).hasSize(1);
        assertThat(response.citations().getFirst().sourceChunkId()).isEqualTo(chunkId);
        assertThat(response.citations().getFirst().pageNumber()).isEqualTo(4);
        mockServer.verify();
    }

    @Test
    void executeQueryHandlesInsufficientEvidenceHttp200() {
        UUID requestId = UUID.randomUUID();
        UUID queryId = UUID.randomUUID();
        UUID paperId = UUID.randomUUID();

        String responseJson = """
                {
                  "success": true,
                  "data": {
                    "query_id": "%s",
                    "status": "INSUFFICIENT_EVIDENCE",
                    "insufficient_evidence_reason": "NO_RELEVANT_CHUNKS",
                    "answer": {
                      "text": "Insufficient supporting evidence was found.",
                      "evidence_grounded": false
                    },
                    "citations": [],
                    "retrieval_metadata": {
                      "retrieval_method": "HYBRID",
                      "retrieved_chunks": 0,
                      "reranked_chunks": 0,
                      "context_chunks": 0,
                      "reranking_applied": false,
                      "reranker_fallback_used": false,
                      "execution_time_ms": 12
                    },
                    "model_metadata": {
                      "prompt_version": "rag-v1.0"
                    },
                    "created_at": "2026-12-22T10:00:00Z"
                  },
                  "error": null,
                  "request_id": "%s"
                }
                """.formatted(queryId, requestId);

        mockServer.expect(requestTo("http://127.0.0.1:8001/internal/v1/queries"))
                .andRespond(withSuccess(responseJson, MediaType.APPLICATION_JSON));

        AiQueryRequest req = new AiQueryRequest(
                requestId,
                UUID.randomUUID(),
                UUID.randomUUID(),
                UUID.randomUUID(),
                UUID.randomUUID(),
                new AiQueryRequest.QueryPayload("Missing topic", "en"),
                new AiQueryRequest.ScopePayload("SELECTED_PAPERS", List.of(paperId), null, null),
                null,
                null);

        AiQueryResponse response = client.executeQuery(req);
        assertThat(response.isInsufficientEvidence()).isTrue();
        assertThat(response.citations()).isEmpty();
        mockServer.verify();
    }

    @Test
    void executeQueryMapsUnauthorizedServiceError() {
        UUID requestId = UUID.randomUUID();
        UUID paperId = UUID.randomUUID();
        String errJson = """
                {
                  "success": false,
                  "data": null,
                  "error": {
                    "code": "UNAUTHORIZED_SERVICE",
                    "message": "Invalid internal service credentials.",
                    "details": {},
                    "retryable": false
                  },
                  "request_id": "%s",
                  "timestamp": "2026-12-22T10:00:00Z"
                }
                """.formatted(requestId);

        mockServer.expect(requestTo("http://127.0.0.1:8001/internal/v1/queries"))
                .andRespond(withUnauthorizedRequest().body(errJson).contentType(MediaType.APPLICATION_JSON));

        AiQueryRequest req = new AiQueryRequest(
                requestId,
                UUID.randomUUID(),
                UUID.randomUUID(),
                UUID.randomUUID(),
                UUID.randomUUID(),
                new AiQueryRequest.QueryPayload("Test", "en"),
                new AiQueryRequest.ScopePayload("WORKSPACE", List.of(paperId), null, null),
                null,
                null);

        assertThatThrownBy(() -> client.executeQuery(req))
                .isInstanceOf(AiServiceClientException.class)
                .satisfies(ex -> {
                    AiServiceClientException clientEx = (AiServiceClientException) ex;
                    assertThat(clientEx.getHttpStatus()).isEqualTo(401);
                    assertThat(clientEx.getErrorCode()).isEqualTo("UNAUTHORIZED_SERVICE");
                    assertThat(clientEx.isRetryable()).isFalse();
                });
        mockServer.verify();
    }
}
