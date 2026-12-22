package com.researchmate.ai;

import com.fasterxml.jackson.annotation.JsonProperty;
import java.time.OffsetDateTime;
import java.util.List;
import java.util.Map;
import java.util.UUID;

/**
 * Internal AI RAG query response payload returned by POST /internal/v1/queries.
 */
public record AiQueryResponse(
        @JsonProperty("query_id") UUID queryId,
        String status,
        @JsonProperty("insufficient_evidence_reason") String insufficientEvidenceReason,
        AnswerData answer,
        List<CitationData> citations,
        @JsonProperty("retrieval_metadata") RetrievalMetadataData retrievalMetadata,
        @JsonProperty("model_metadata") ModelMetadataData modelMetadata,
        @JsonProperty("created_at") OffsetDateTime createdAt) {

    public boolean isInsufficientEvidence() {
        return "INSUFFICIENT_EVIDENCE".equalsIgnoreCase(status);
    }

    public record AnswerData(
            String text,
            @JsonProperty("evidence_grounded") boolean evidenceGrounded) {}

    public record CitationData(
            @JsonProperty("citation_number") int citationNumber,
            @JsonProperty("paper_id") UUID paperId,
            @JsonProperty("paper_file_id") UUID paperFileId,
            @JsonProperty("source_chunk_id") UUID sourceChunkId,
            @JsonProperty("paper_title") String paperTitle,
            @JsonProperty("page_number") Integer pageNumber,
            String section,
            @JsonProperty("evidence_text") String evidenceText) {}

    public record RetrievalMetadataData(
            @JsonProperty("retrieval_method") String retrievalMethod,
            @JsonProperty("retrieved_chunks") int retrievedChunks,
            @JsonProperty("reranked_chunks") int rerankedChunks,
            @JsonProperty("context_chunks") int contextChunks,
            @JsonProperty("reranking_applied") boolean rerankingApplied,
            @JsonProperty("reranker_fallback_used") boolean rerankerFallbackUsed,
            @JsonProperty("rewritten_query") String rewrittenQuery,
            @JsonProperty("execution_time_ms") long executionTimeMs) {}

    public record ModelMetadataData(
            String provider,
            String model,
            @JsonProperty("prompt_version") String promptVersion,
            @JsonProperty("token_usage") Map<String, Integer> tokenUsage) {}
}
