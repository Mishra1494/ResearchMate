# ResearchMate – Literature Review Workflow

**Document:** Literature Review Workflow  
**Version:** 1.0  
**Project:** ResearchMate – AI Research Paper Assistant  
**Architecture:** Next.js + Spring Boot + Python FastAPI + PostgreSQL/pgvector

---

## 1. Overview

The Literature Review Workflow enables users to generate structured literature reviews using multiple academic research papers uploaded to ResearchMate.

Instead of simply summarizing individual papers, the system analyzes relationships between research studies, identifies common research themes, compares methodologies, examines findings, and highlights potential research gaps.

The final output is an organized literature review containing evidence-backed statements and citations linked to the original papers.

### Main objectives

- Analyze multiple research papers together.
- Extract research objectives, methodologies, datasets and findings.
- Identify common research themes.
- Compare different research approaches.
- Identify agreements and contradictions between studies.
- Discover potential research gaps.
- Generate a structured literature review.
- Provide citations and traceability for generated content.
- Allow users to review and refine the generated document.

---

## 2. Components Involved

| Component | Responsibility |
|---|---|
| Next.js Frontend | Collect review requirements and display generated review |
| Spring Boot Core | Authentication, authorization, review management and orchestration |
| Python FastAPI | Research analysis and literature review pipeline |
| PostgreSQL | Store review metadata, papers and generated sections |
| pgvector | Retrieve relevant research passages |
| Redis | Cache and coordinate background processing |
| LLM | Extract insights, synthesize findings and generate text |
| Embedding Model | Generate semantic representations |
| Reranker | Improve relevance of retrieved evidence |
| Object Storage | Store original PDFs and exported review documents |

---

## 3. High-Level Literature Review Flow

```mermaid
flowchart TD
    A["User selects Generate Literature Review"] --> B["Next.js Frontend"]
    B --> C["Spring Boot Core API"]
    C --> D["Authentication and Authorization"]
    D --> E["Validate Workspace and Selected Papers"]
    E --> F["Create Literature Review Job"]
    F --> G["Python AI Service"]

    G --> H["Collect Paper Content"]
    H --> I["Research Information Extraction"]
    I --> J["Extract Objectives, Methods, Datasets and Findings"]

    J --> K["Research Theme Identification"]
    K --> L["Group Related Research"]
    L --> M["Cross-Paper Comparison"]

    M --> N["Identify Agreements and Contradictions"]
    N --> O["Potential Research Gap Identification"]
    O --> P["Build Evidence Map"]

    P --> Q["Generate Literature Review Sections"]
    Q --> R["Citation and Evidence Verification"]
    R --> S["Quality Validation"]

    S --> T["Store Generated Review"]
    T --> U["Spring Boot Updates Job Status"]
    U --> V["Next.js Displays Literature Review"]
```

---

## 4. Detailed Workflow

### Step 1: User configures a literature review

The user opens a workspace and selects the research papers to include in the literature review.

The user also provides the review requirements.

Example:

**Research Topic:**

"Energy Efficiency and Carbon Footprint of Large Language Models"

**Selected Papers:**
- Paper A
- Paper B
- Paper C
- Paper D

**Review Requirements:**
- Research objectives.
- Existing methodologies.
- Comparison of findings.
- Limitations of existing approaches.
- Potential research gaps.

Additional configuration may include:

- Review title.
- Research question.
- Desired structure.
- Citation style (IEEE, APA, etc.).
- Target length.
- Output format.

The frontend sends these details to Spring Boot.

Example request:

```json
{
  "title": "Energy Efficiency in Large Language Models",
  "paper_ids": [
    "paper-101",
    "paper-102",
    "paper-103",
    "paper-104"
  ],
  "research_question": "What approaches are used to reduce the energy consumption of LLMs?",
  "citation_style": "IEEE",
  "options": {
    "extract_methodologies": true,
    "compare_findings": true,
    "identify_themes": true,
    "identify_contradictions": true,
    "identify_potential_research_gaps": true,
    "generate_citations": true
  },
  "sections": [
    "Introduction",
    "Research Themes",
    "Methodology Comparison",
    "Research Gaps",
    "Conclusion"
  ]
}
```

### Step 2: Authentication and authorization

Spring Boot validates the user's identity and checks:

- Whether the user is authenticated.
- Whether the user has access to the workspace.
- Whether all selected papers belong to the accessible workspace.
- Whether all selected papers have completed ingestion.
- Whether the user has sufficient usage quota.

If any validation fails, the review job is not started.

### Step 3: Create a literature review job

Spring Boot creates a literature review record and assigns it a unique job ID.

The review is initially assigned the status:

`PENDING`

Spring Boot sends the job details to the Python AI service.

Example internal request:

```json
{
  "core_job_id": "job-core-789",
  "review_id": "review-789",
  "workspace_id": "workspace-123",
  "user_id": "user-001",
  "title": "Energy Efficiency in Large Language Models",
  "paper_ids": [
    "paper-101",
    "paper-102",
    "paper-103",
    "paper-104"
  ],
  "research_question": "What approaches are used to reduce the energy consumption of LLMs?",
  "citation_style": "IEEE",
  "options": {
    "extract_methodologies": true,
    "compare_findings": true,
    "identify_themes": true,
    "identify_contradictions": true,
    "identify_potential_research_gaps": true,
    "generate_citations": true
  },
  "output_format": "STRUCTURED"
}
```

Python acknowledges the request and queues the processing job.

The expensive analysis and generation tasks should run in background workers rather than inside the initial HTTP request.

### Step 4: Collect paper content

The Python service retrieves the content of all selected papers.

It uses the previously completed PDF ingestion pipeline.

The system collects:

- Paper title.
- Abstract.
- Introduction.
- Research objectives.
- Methodology.
- Experimental setup.
- Datasets.
- Results.
- Discussion.
- Limitations.
- Conclusion.
- Page numbers and section metadata.

The system should reuse existing extracted text and embeddings rather than parsing and embedding every PDF again.

If some required content is missing, the system can retrieve relevant passages from the stored document chunks.

### Step 5: Research information extraction

The system analyzes each paper individually before comparing papers.

The LLM extracts structured research information.

Example:

```json
{
  "paper_id": "paper-101",
  "research_objective": "Analyze energy consumption during LLM inference.",
  "methodology": [
    "Experimental evaluation",
    "Energy measurement"
  ],
  "datasets": [
    "Benchmark Dataset A"
  ],
  "key_findings": [
    "Energy consumption varies with model size.",
    "Sequence length affects inference energy."
  ],
  "limitations": [
    "Limited hardware configurations"
  ],
  "evidence": [
    {
      "claim": "Sequence length affects inference energy.",
      "page_number": 4,
      "source_chunk_id": "chunk-001"
    }
  ]
}
```

The extracted information should retain references to its original evidence.

Important: Structured extraction should distinguish what the paper explicitly reports from what the AI infers.

### Step 6: Research theme identification

After analyzing individual papers, the system identifies common themes across the selected papers.

For example, a review about LLM energy efficiency may produce themes such as:

1. Model Architecture and Size
2. Inference Optimization
3. Hardware Efficiency
4. Quantization and Model Compression
5. Carbon Footprint Measurement
6. Energy-Aware Scheduling

Papers are grouped according to their research topics and contributions.

The system can use embeddings, clustering and LLM-assisted classification to identify these themes.

Example:

| Research Theme | Related Papers |
|---|---|
| Model Quantization | Paper A, Paper C |
| Inference Optimization | Paper A, Paper B, Paper D |
| Hardware Efficiency | Paper B, Paper C |
| Carbon Measurement | Paper C, Paper D |

A paper can belong to multiple research themes.

### Step 7: Cross-paper comparison

The system compares the extracted information across different papers.

It analyzes:

- Research objectives.
- Methodologies.
- Models and algorithms.
- Datasets.
- Evaluation metrics.
- Experimental results.
- Limitations.

Example:

| Paper | Methodology | Main Contribution | Limitation |
|---|---|---|---|
| Paper A | Quantization | Reduced model computation requirements | Accuracy trade-offs |
| Paper B | Inference optimization | Improved inference efficiency | Limited hardware evaluation |
| Paper C | Carbon measurement | Estimated environmental impact | Limited workload coverage |

The system should not assume that results from different experimental setups are directly comparable.

Differences in hardware, model size, datasets and evaluation metrics must be considered.

### Step 8: Identify agreements and contradictions

ResearchMate identifies where different studies support similar conclusions and where their findings differ.

Example:

**Common finding:**

Multiple papers report that model size influences inference energy consumption.

**Potential disagreement:**

Some studies report improvements from a particular optimization technique, while others observe trade-offs in accuracy or performance.

The system should investigate the experimental conditions before classifying findings as contradictory.

Each identified agreement or contradiction should link to supporting evidence from the relevant papers.

### Step 9: Potential research gap identification

This is one of the most important features of ResearchMate.

The system analyzes the selected papers to identify areas that may require further investigation.

Potential research gaps may include:

- Underexplored research topics.
- Limited datasets.
- Missing experimental comparisons.
- Insufficient hardware diversity.
- Unaddressed real-world deployment conditions.
- Inconsistent evaluation metrics.
- Limitations in existing methodologies.

Example:

**Potential Research Gap:**

"Several selected studies evaluate inference energy under controlled experimental conditions, but the selected literature provides limited evidence about energy efficiency under diverse real-world deployment workloads."

**Supporting evidence:**
- Paper A – Experimental limitations.
- Paper B – Restricted hardware evaluation.
- Paper C – Future research directions.

Research gaps must be presented as potential gaps within the analyzed literature, not as proof that no research exists anywhere.

A broader literature search may be needed before claiming that a gap is novel.

### Step 10: Build an evidence map

Before generating the final literature review, the system organizes the extracted information and supporting evidence.

The evidence map connects:

- Research themes.
- Research papers.
- Methodologies.
- Findings.
- Limitations.
- Potential research gaps.
- Source passages.

Example:

```text
Research Theme: Inference Optimization

    Paper A
        Finding: Reduced inference energy
        Evidence: Page 5, Chunk 021

    Paper B
        Finding: Improved inference throughput
        Evidence: Page 7, Chunk 035

    Paper C
        Finding: Accuracy-performance trade-off
        Evidence: Page 9, Chunk 047

    Potential Gap
        Limited comparison across different hardware platforms
```

This evidence map becomes the foundation for literature review generation.

### Step 11: Generate literature review sections

The system generates the literature review section by section.

A possible document structure:

**1. Introduction**
- Background of the research topic.
- Importance of the research problem.
- Scope of the literature review.

**2. Research Themes**
- Grouping of related research.
- Discussion of major research directions.

**3. Comparative Analysis**
- Comparison of methodologies.
- Comparison of findings.
- Agreements and contradictions.

**4. Limitations of Existing Research**
- Common limitations.
- Experimental constraints.
- Unresolved problems.

**5. Potential Research Gaps**
- Underexplored areas.
- Missing evaluations.
- Opportunities for further research.

**6. Conclusion**
- Summary of existing research.
- Key observations.
- Future research directions.

Each section should be generated using relevant evidence rather than sending every extracted paper detail to the LLM at once.

For larger collections, use a hierarchical approach:

1. Analyze individual papers.
2. Synthesize related papers by theme.
3. Combine theme-level summaries.
4. Generate the complete review.

### Step 12: Citation and evidence verification

The system verifies citations before presenting the generated review.

For each factual claim, it should check:

- Whether the cited paper exists in the selected collection.
- Whether the citation points to a valid source passage.
- Whether the page number is correct.
- Whether the passage supports the claim.
- Whether the citation style is formatted correctly.

The LLM should not independently invent paper titles, publication details, page numbers or references.

Maintain an internal relationship between generated claims and source chunk IDs.

Example:

```json
{
  "claim": "Model size influences inference energy consumption.",
  "citations": [
    {
      "paper_id": "paper-101",
      "paper_file_id": "paper-file-101",
      "page_number": 4,
      "source_chunk_id": "chunk-001"
    },
    {
      "paper_id": "paper-103",
      "paper_file_id": "paper-file-103",
      "page_number": 6,
      "source_chunk_id": "chunk-018"
    }
  ],
  "verification_status": "VERIFIED"
}
```

If evidence is insufficient, the system should flag the claim for review instead of presenting it as verified.

### Step 13: Quality validation

Before completing the review, the system performs quality checks.

Possible checks include:

- Citation coverage.
- Unsupported claim detection.
- Repeated content detection.
- Section completeness.
- Logical consistency.
- Contradiction handling.
- Missing evidence detection.
- Citation formatting validation.

The user should be able to inspect flagged claims and edit the generated sections.

AI-generated literature reviews should be treated as research assistance, not automatically as publication-ready academic work.

### Step 14: Store and display the literature review

Once the review is generated and validated, Python returns the structured result to Spring Boot.

Spring Boot stores the review metadata and generated sections.

The frontend displays:

- Review title.
- Generated sections.
- Research themes.
- Comparative tables.
- Potential research gaps.
- Citations and source passages.
- Validation warnings.

Users can edit, regenerate or export the literature review.

The system can later support PDF, DOCX and LaTeX export.

---

## 5. Literature Review Job State Machine

The literature review process may take several minutes, depending on the number and size of papers.

Therefore, it should run asynchronously.

```mermaid
stateDiagram-v2
    [*] --> PENDING
    PENDING --> QUEUED
    QUEUED --> PROCESSING
    PROCESSING --> EXTRACTING
    EXTRACTING --> ANALYZING
    ANALYZING --> SYNTHESIZING
    SYNTHESIZING --> VERIFYING
    VERIFYING --> COMPLETED
    VERIFYING --> NEEDS_REVIEW
    NEEDS_REVIEW --> COMPLETED
    NEEDS_REVIEW --> FAILED
    PROCESSING --> FAILED
    EXTRACTING --> FAILED
    ANALYZING --> FAILED
    SYNTHESIZING --> FAILED
    FAILED --> QUEUED
```

Suggested statuses:

| Status | Description |
|---|---|
| `PENDING` | Review request created |
| `QUEUED` | Waiting for background processing |
| `PROCESSING` | Review pipeline started |
| `EXTRACTING` | Extracting research information |
| `ANALYZING` | Identifying themes and comparing papers |
| `SYNTHESIZING` | Generating review sections |
| `VERIFYING` | Validating claims and citations |
| `NEEDS_REVIEW` | Some claims require human verification |
| `COMPLETED` | Review generation completed |
| `FAILED` | Processing failed |

---

## 6. Canonical API Design

### Java Spring Boot APIs

| Method | Endpoint | Responsibility |
|---|---|---|
| POST | `/api/v1/workspaces/{workspace_id}/literature-reviews` | Create a literature review job |
| GET | `/api/v1/workspaces/{workspace_id}/literature-reviews` | List workspace literature reviews |
| GET | `/api/v1/literature-reviews/{review_id}` | Get review details |
| GET | `/api/v1/literature-reviews/{review_id}/status` | Get review generation status |
| GET | `/api/v1/literature-reviews/{review_id}/result` | Retrieve generated review sections & citations |
| PATCH | `/api/v1/literature-reviews/{review_id}` | Update review metadata/content |
| DELETE | `/api/v1/literature-reviews/{review_id}` | Delete a review |

### Python FastAPI Internal APIs

| Method | Endpoint | Responsibility |
|---|---|---|
| POST | `/internal/v1/literature-reviews/jobs` | Start review processing |
| GET | `/internal/v1/literature-reviews/{review_id}/result` | Get review result |
| GET | `/internal/v1/jobs/{ai_job_id}` | Get processing job status (optional generic endpoint) |

The extraction, synthesis, and verification stages run as internal Python modules within the literature review job pipeline rather than separate HTTP endpoints (see `docs/api-contracts/01-core-ai-service-api.md`).

---

## 7. Database Design Considerations

The workflow may require the following logical tables.

| Table | Responsibility |
|---|---|
| `literature_reviews` | Review title, workspace, owner and status |
| `literature_review_papers` | Papers included in a review |
| `paper_analysis` | Structured information extracted from each paper |
| `research_themes` | Identified research themes |
| `theme_papers` | Relationship between themes and papers |
| `research_gaps` | Potential research gaps and supporting evidence |
| `literature_review_sections` | Generated review sections |
| `review_citations` | Citation and evidence relationships |
| `literature_review_jobs` | Background job tracking |

### Important design considerations

- Every review must belong to a workspace.
- Every selected paper must be accessible to the review owner.
- Generated sections should retain their source evidence.
- Citation records should reference original document chunks.
- Store generated content separately from the original PDF content.
- Preserve review versions when users regenerate or edit content.
- Avoid duplicating paper embeddings for every literature review.

The physical schema and ownership boundaries should be defined in the database design documentation.

---

## 8. Error Handling

| Scenario | Expected Behaviour |
|---|---|
| Invalid paper ID | Reject review request |
| Paper ingestion incomplete | Prevent processing or wait until ready |
| Insufficient source content | Mark review as requiring attention |
| Research extraction failure | Retry or mark job as failed |
| LLM provider unavailable | Retry using configured policy |
| Citation verification failure | Flag unsupported claims |
| Duplicate themes | Merge or flag for synthesis |
| Conflicting findings | Preserve and explain differences |
| Worker interruption | Resume from the last completed stage |
| Export failure | Preserve generated review and retry export |

Long-running stages should have checkpoints so the entire review does not need to restart after a failure.

---

## 9. Performance and Optimization

Potential optimizations include:

1. **Reuse Ingested Content:** Avoid parsing the same PDF repeatedly.
2. **Structured Extraction:** Store reusable paper-level analysis.
3. **Parallel Processing:** Analyze independent papers concurrently.
4. **Theme-Based Synthesis:** Process related papers together.
5. **Selective Retrieval:** Retrieve only evidence relevant to each review section.
6. **Caching:** Reuse analysis results when paper content and model configuration have not changed.
7. **Background Workers:** Keep expensive tasks outside synchronous HTTP requests.
8. **Incremental Regeneration:** Regenerate only modified or affected sections.
9. **Checkpointing:** Save intermediate results after each major stage.

The system should track model usage, processing time and token consumption for each review job.

---

## 10. Security Considerations

- Validate user authentication and workspace permissions.
- Ensure selected papers belong to accessible workspaces.
- Secure internal communication between Java and Python.
- Protect uploaded documents and generated review content.
- Treat extracted PDF text as untrusted input.
- Protect against prompt injection in academic documents.
- Prevent unauthorized access to review jobs and results.
- Validate citations against stored document metadata.
- Apply rate limits and usage quotas.
- Maintain audit logs for important review operations.

---

## 11. Future Enhancements

### A. Knowledge Graph Integration

Build a graph connecting papers, authors, research topics, methodologies, datasets and findings.

This can help identify relationships that are difficult to discover using ordinary semantic retrieval.

### B. Graph RAG

Use graph relationships alongside vector retrieval to support multi-hop research questions.

### C. External Research Discovery

Integrate academic search sources to discover additional papers beyond the user's uploaded collection.

This can help validate whether a potential research gap is genuinely underexplored.

### D. Advanced Citation Management

Support citation styles such as:

- IEEE
- APA
- MLA
- Chicago

### E. Research Gap Confidence Assessment

Provide evidence coverage and confidence indicators for potential gaps.

These indicators should represent the strength of evidence within the analyzed collection, not guarantee research novelty.

### F. Human-in-the-Loop Review

Allow researchers to:

- Approve or reject extracted findings.
- Edit generated paragraphs.
- Correct citations.
- Add research papers.
- Approve potential research gaps.
- Regenerate selected sections.

### G. Export and Collaboration

Support PDF, DOCX and LaTeX exports, collaborative editing and version history.

---

## 12. Conclusion

The Literature Review Workflow transforms ResearchMate from a simple research question-answering application into a research analysis and synthesis platform.

By analyzing papers individually, identifying common themes, comparing methodologies, discovering potential gaps and generating evidence-backed sections, ResearchMate can help researchers understand existing literature more effectively.

Spring Boot manages review creation, permissions, persistence and orchestration, while Python handles research extraction, analysis, synthesis and citation verification.

**Core principle:** Every important research claim in a generated literature review should be traceable to supporting evidence from the analyzed academic papers.