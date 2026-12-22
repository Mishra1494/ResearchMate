package com.researchmate.ai;

import com.fasterxml.jackson.annotation.JsonInclude;
import com.fasterxml.jackson.annotation.JsonProperty;
import java.util.List;
import java.util.UUID;

/**
 * Internal Core-to-AI RAG query request aligned with 01-core-ai-service-api.md Section 6.2.
 */
@JsonInclude(JsonInclude.Include.NON_NULL)
public record AiQueryRequest(
        @JsonProperty("request_id") UUID requestId,
        @JsonProperty("user_id") UUID userId,
        @JsonProperty("workspace_id") UUID workspaceId,
        @JsonProperty("conversation_id") UUID conversationId,
        @JsonProperty("core_message_id") UUID coreMessageId,
        QueryPayload query,
        ScopePayload scope,
        @JsonProperty("retrieval_options") RetrievalOptionsPayload retrievalOptions,
        @JsonProperty("generation_options") GenerationOptionsPayload generationOptions) {

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record QueryPayload(String text, String language) {}

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record ScopePayload(
            String type,
            @JsonProperty("paper_ids") List<UUID> paperIds,
            @JsonProperty("paper_file_ids") List<UUID> paperFileIds,
            @JsonProperty("section_title") String sectionTitle) {}

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record RetrievalOptionsPayload(
            @JsonProperty("top_k") Integer topK,
            @JsonProperty("vector_top_k") Integer vectorTopK,
            @JsonProperty("keyword_top_k") Integer keywordTopK,
            @JsonProperty("rrf_k") Integer rrfK,
            @JsonProperty("use_hybrid_search") Boolean useHybridSearch,
            @JsonProperty("use_reranking") Boolean useReranking,
            @JsonProperty("use_query_rewriting") Boolean useQueryRewriting,
            @JsonProperty("min_similarity") Double minSimilarity) {}

    @JsonInclude(JsonInclude.Include.NON_NULL)
    public record GenerationOptionsPayload(
            Double temperature,
            @JsonProperty("max_tokens") Integer maxTokens) {}
}
