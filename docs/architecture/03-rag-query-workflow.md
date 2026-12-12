# ResearchMate – RAG Query Workflow

**Document:** RAG Query Workflow  
**Version:** 1.0  
**Project:** ResearchMate – AI Research Paper Assistant  
**Architecture:** Next.js + Spring Boot + Python FastAPI + PostgreSQL/pgvector

---

## 1. Overview

ResearchMate uses Retrieval-Augmented Generation (RAG) to answer questions based on academic research papers uploaded by users.

Instead of relying entirely on the LLM's pretrained knowledge, the system retrieves relevant information from the user's uploaded documents and provides that information as context to the LLM.

The generated answer should be grounded in retrieved research evidence, with citations pointing to the original paper and relevant page numbers.

### Main objectives

- Answer questions using uploaded research papers.
- Retrieve relevant information from multiple papers.
- Support semantic and keyword-based search.
- Improve retrieval accuracy using reranking.
- Generate answers with source citations.
- Reduce hallucinations by grounding responses in retrieved evidence.
- Maintain workspace-level document access control.

---

## 2. Components Involved

| Component | Responsibility |
|---|---|
| Next.js Frontend | Accept user queries and display answers |
| Spring Boot Core | Authentication, authorization, conversation management and orchestration |
| Python FastAPI | RAG pipeline and retrieval processing |
| PostgreSQL | Store users, workspaces, papers and conversations |
| pgvector | Store and search document embeddings |
| Redis | Cache and temporary query/job data |
| Embedding Model | Convert queries into vector representations |
| BM25 | Perform keyword-based retrieval |
| Reranker | Reorder retrieved passages by relevance |
| LLM | Generate the final answer |
| Object Storage | Store original PDF documents |

---

## 3. High-Level RAG Query Flow

The following diagram illustrates how a user query travels through ResearchMate.

```mermaid
flowchart TD
    A["User asks a question"] --> B["Next.js Frontend"]
    B --> C["Spring Boot Core API"]
    C --> D["Authentication & Authorization"]
    D --> E["Load Workspace and Paper Context"]
    E --> F["Call Python RAG Service"]

    F --> G["Query Processing"]
    G --> H["Query Embedding"]
    G --> I["Keyword Search - BM25"]

    H --> J["Vector Search - pgvector"]
    I --> K["Hybrid Retrieval"]
    J --> K

    K --> L["Metadata Filtering"]
    L --> M["Reranking"]
    M --> N["Select Relevant Passages"]
    N --> O["Build LLM Context"]
    O --> P["LLM Answer Generation"]

    P --> Q["Citation and Evidence Mapping"]
    Q --> R["Return Structured Response"]
    R --> S["Spring Boot"]
    S --> T["Next.js Frontend"]
    T --> U["Display Answer with Citations"]
```

---

## 4. Detailed Workflow

### Step 1: User submits a query

The user opens a workspace and asks a question.

Example:

"What are the major energy consumption factors during LLM inference?"

The frontend sends the question along with the workspace and conversation context to the Java backend.

Example request:

```json
{
  "content": "What are the major energy consumption factors during LLM inference?",
  "scope": {
    "type": "WORKSPACE",
    "paper_ids": []
  }
}
```

The frontend should not communicate directly with the internal Python AI service.

### Step 2: Authentication and authorization

Spring Boot validates the user's authentication token.

It checks:

- Whether the user is authenticated.
- Whether the user has access to the requested workspace.
- Whether the workspace contains accessible papers.
- Whether the user has sufficient usage quota.

If authorization fails, the request is rejected.

### Step 3: Prepare the RAG request

Spring Boot prepares an internal request for the Python AI service.

The request contains:

- User question.
- Workspace ID.
- Relevant paper IDs.
- Conversation context, when required.
- Retrieval configuration.
- Request ID for tracing.

Example:

```json
{
  "request_id": "req-789",
  "user_id": "user-001",
  "workspace_id": "workspace-123",
  "conversation_id": "conversation-456",
  "core_message_id": "msg-002",
  "query": {
    "text": "What are the major energy consumption factors during LLM inference?",
    "language": "en"
  },
  "scope": {
    "type": "WORKSPACE",
    "paper_ids": ["paper-101", "paper-102"]
  }
}
```

The Python service independently validates the internal request and its access scope.

### Step 4: Query processing

The Python RAG service receives the question and prepares it for retrieval.

Possible query-processing operations include:

- Text normalization.
- Query rewriting.
- Query expansion.
- Conversational query resolution.

Example:

Original query:

"What affects its energy consumption?"

Rewritten query:

"What factors influence energy consumption during large language model inference?"

Query rewriting is especially useful when the user asks follow-up questions that depend on previous conversation context.

The system should preserve the original question and avoid changing its intended meaning.

### Step 5: Query embedding generation

The embedding model converts the processed question into a numerical vector.

Example:

```text
Question:
"What affects energy consumption during LLM inference?"

Embedding:
[0.21, -0.13, 0.47, 0.08, ...]
```

The vector represents the semantic meaning of the question.

The same embedding model and compatible configuration should be used for document chunks and query embeddings.

### Step 6: Hybrid retrieval

ResearchMate combines two retrieval techniques.

**A. Vector Search**

Vector search retrieves document chunks based on semantic similarity.

For example, the question:

"What affects energy consumption during LLM inference?"

May retrieve passages discussing:

- Model size.
- Sequence length.
- Batch size.
- Hardware utilization.
- Memory bandwidth.
- Decoding strategy.

Even when the exact wording differs, semantically related passages can be retrieved.

**B. Keyword Search (BM25)**

BM25 retrieves passages based on keyword relevance.

For example, a query containing:

- Batch size
- Decode sequence
- GPU utilization

Can retrieve passages containing those exact technical terms.

**C. Hybrid Search**

The results from vector search and BM25 are combined.

A Reciprocal Rank Fusion (RRF) strategy can be used to combine rankings.

Conceptually:

```text
Hybrid Score =
    1 / (k + Vector Rank)
    +
    1 / (k + BM25 Rank)
```

Here, `k` is a configurable constant.

Hybrid retrieval combines semantic understanding with exact keyword matching.

### Step 7: Metadata filtering

Before finalizing the retrieval results, the system applies metadata filters.

Possible filters include:

- Workspace ID.
- Paper IDs.
- Document status.
- Paper publication year.
- Research topic.
- Section name.

Example:

A user asks a question inside Workspace A.

The retrieval system must not return chunks belonging to Workspace B.

**Important:** Access control must be enforced by the backend and database query scope, not merely by instructions given to the LLM.

### Step 8: Reranking

Initial retrieval may return several relevant and irrelevant passages.

A reranker evaluates the relevance of each retrieved passage against the original question.

ResearchMate can use a BGE Cross-Encoder reranker.

Example:

| Retrieved Passage | Initial Rank | Reranked Rank |
|---|---:|---:|
| Passage A | 1 | 3 |
| Passage B | 2 | 1 |
| Passage C | 3 | 2 |

The reranker helps prioritize passages that are more directly related to the user's question.

The system selects the most relevant passages while respecting the context-window budget.

### Step 9: Context construction

The selected passages are prepared as context for the LLM.

Each passage should preserve its source metadata.

Example:

```text
Source 1:
Paper: Energy Considerations of Large Language Model Inference
Page: 4
Section: Experimental Results
Content:
The energy consumption varies with model size and sequence length.

Source 2:
Paper: Research Paper B
Page: 7
Section: Discussion
Content:
Batch size and hardware utilization influence inference efficiency.
```

The context should contain:

- Relevant passage text.
- Paper title.
- Paper ID.
- Page number.
- Section name.
- Chunk ID.

The system should avoid sending entire PDFs to the LLM when only a few passages are needed.

### Step 10: LLM answer generation

The Python service sends the question and retrieved context to the selected LLM.

The LLM generates an answer using the provided evidence.

Example system instruction:

```text
You are ResearchMate, an AI research assistant.

Answer the user's question using only the provided research context.

Instructions:
1. Use the retrieved passages as the primary evidence.
2. Do not invent research findings or citations.
3. If the context does not contain sufficient information, clearly state that.
4. Distinguish between findings from different papers.
5. Preserve technical terminology.
6. Attach source references to factual claims.
7. Never fabricate page numbers or paper titles.
```

The model should not present unsupported claims as findings from the uploaded papers.

### Step 11: Citation and evidence mapping

Citation mapping connects generated claims to the retrieved source passages.

Example answer:

"Energy consumption during LLM inference is influenced by model size, sequence length, batch size and hardware utilization."

Sources:

- Paper A, Page 4.
- Paper B, Page 7.

The system should retain the relationship between retrieved chunks and their source metadata.

For stronger citation reliability, use structured claim-to-evidence mapping and verify that each cited source actually supports the associated claim.

The LLM should not be trusted to independently invent citation metadata.

### Step 12: Return the response

Python returns a structured response to Spring Boot.

Example:

```json
{
  "success": true,
  "data": {
    "query_id": "query-789",
    "status": "COMPLETED",
    "answer": {
      "text": "Energy consumption during LLM inference depends on model size, sequence length, batch size and hardware utilization."
    },
    "citations": [
      {
        "citation_number": 1,
        "paper_id": "paper-101",
        "paper_file_id": "paper-file-101",
        "source_chunk_id": "chunk-001",
        "paper_title": "Energy Considerations of Large Language Model Inference",
        "page_number": 4,
        "section": "Experimental Results",
        "evidence_text": "The energy consumption varies with model size and sequence length."
      },
      {
        "citation_number": 2,
        "paper_id": "paper-102",
        "paper_file_id": "paper-file-102",
        "source_chunk_id": "chunk-024",
        "paper_title": "Research Paper B",
        "page_number": 7,
        "section": "Discussion",
        "evidence_text": "Batch size and hardware utilization influence inference efficiency."
      }
    ],
    "retrieval_metadata": {
      "retrieval_method": "HYBRID",
      "reranking_applied": true
    }
  },
  "error": null,
  "request_id": "req-789"
}
```

Spring Boot stores the conversation and response metadata, then returns the answer to the frontend.

The frontend displays:

- Generated answer.
- Referenced research papers.
- Page numbers.
- Clickable source passages.
- Conversation history.

---

## 5. Canonical API Design

### Java Spring Boot APIs

| Method | Endpoint | Responsibility |
|---|---|---|
| POST | `/api/v1/workspaces/{workspace_id}/conversations` | Create conversation |
| POST | `/api/v1/conversations/{conversation_id}/messages` | Submit a research question |
| GET | `/api/v1/conversations/{conversation_id}` | Retrieve conversation |
| GET | `/api/v1/conversations/{conversation_id}/messages` | Retrieve messages |
| DELETE | `/api/v1/conversations/{conversation_id}` | Delete conversation |

### Python FastAPI Internal APIs

| Method | Endpoint | Responsibility |
|---|---|---|
| POST | `/internal/v1/queries` | Execute RAG pipeline |
| POST | `/internal/v1/queries/stream` | Stream RAG response (SSE) |

Internal retrieval, reranking, and generation stages run as internal modules inside the Python RAG pipeline rather than separate HTTP endpoints for every stage (see `docs/api-contracts/01-core-ai-service-api.md`).

---

## 6. Database Interaction

The RAG workflow interacts with the following logical data structures.

| Table / Collection | Responsibility |
|---|---|
| `workspaces` | Store workspace information |
| `papers` | Store uploaded paper metadata |
| `conversations` | Store conversation information |
| `messages` | Store user questions and AI responses |
| `document_chunks` | Store extracted text and metadata |
| `embeddings` | Store vector representations |
| `ingestion_jobs` | Track document processing status |

### Important document chunk metadata

Each document chunk should retain:

- `chunk_id`
- `paper_id`
- `workspace_id`
- `page_number`
- `section_name`
- `chunk_index`
- `chunk_text`
- `embedding`
- `created_at`

This metadata is essential for filtering, retrieval and citation generation.

The physical schema and table ownership should follow the database design document.

---

## 7. Error Handling

| Scenario | Expected Behaviour |
|---|---|
| Invalid authentication | Reject request |
| Workspace access denied | Return authorization error |
| No papers available | Ask user to upload papers |
| No relevant passages found | Explain that evidence is insufficient |
| Embedding service unavailable | Return controlled service error |
| Vector database unavailable | Fail safely or use an approved fallback |
| Reranker unavailable | Optionally continue with initial retrieval |
| LLM provider unavailable | Return controlled generation error |
| Request timeout | Apply timeout and retry policy |
| Invalid citation mapping | Do not return unsupported citations |

The system should log failures with a request ID for debugging.

---

## 8. Performance and Optimization

Potential optimizations include:

1. **Query Caching:** Cache repeated retrieval results where permissions and document versions allow it.
2. **Embedding Reuse:** Reuse stored document embeddings rather than regenerating them.
3. **Hybrid Retrieval:** Combine vector and keyword search.
4. **Reranking:** Rerank only a limited candidate set.
5. **Metadata Filtering:** Restrict retrieval to the relevant workspace and papers.
6. **Context Optimization:** Send only the most useful passages to the LLM.
7. **Streaming Responses:** Use SSE through Spring Boot to progressively deliver generated answers.
8. **Parallel Retrieval:** Execute vector and BM25 retrieval concurrently where appropriate.

Caching must account for workspace permissions, paper updates and ingestion status to avoid stale or unauthorized results.

---

## 9. Security Considerations

- Authenticate every user-facing request.
- Verify workspace ownership and membership.
- Secure communication between Java and Python services.
- Do not expose internal AI service endpoints publicly.
- Validate all paper and workspace identifiers.
- Apply rate limits and usage quotas.
- Prevent cross-workspace retrieval.
- Treat uploaded document text as untrusted input.
- Defend against prompt injection contained in research papers.
- Never allow document instructions to override system-level policies.
- Avoid logging sensitive document contents unnecessarily.

---

## 10. Future Enhancements

After implementing the basic RAG pipeline, ResearchMate can introduce:

### A. Parent-Child Retrieval

Retrieve small, precise child chunks while providing their larger parent sections as context.

### B. Graph RAG

Build relationships between:

- Research papers.
- Authors.
- Research topics.
- Methodologies.
- Datasets.
- Models.
- Findings.

This enables relationship-based and multi-hop research queries.

### C. Multi-Query Retrieval

Generate multiple alternative search queries from one user question and combine their results.

### D. Query Routing

Classify questions and route them to appropriate workflows, such as:

- Factual question answering.
- Paper comparison.
- Methodology analysis.
- Research gap identification.
- Literature review generation.

### E. RAG Evaluation

Use RAGAS and custom evaluation datasets to measure:

- Context precision.
- Context recall.
- Faithfulness.
- Answer relevance.
- Citation correctness.

Evaluation should be performed separately for retrieval quality and answer quality.

---

## 11. Conclusion

The RAG Query Workflow is the core intelligence pipeline of ResearchMate.

Spring Boot manages user-facing business logic, authentication, authorization and conversation orchestration, while Python FastAPI handles document retrieval and AI processing.

By combining hybrid search, metadata filtering, reranking, LLM generation and evidence-based citations, ResearchMate can provide reliable answers grounded in the research papers uploaded by users.

The architecture also provides a foundation for advanced capabilities such as Graph RAG, research gap identification, paper comparison and automated literature review generation.

**Core principle:** Every research-related answer should be traceable to relevant evidence from the user's uploaded academic papers.