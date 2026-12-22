package com.researchmate.literature;

import com.researchmate.paper.PaperEntity;
import com.researchmate.paper.PaperFileEntity;
import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import java.time.OffsetDateTime;
import java.util.UUID;

@Entity
@Table(name = "review_citations", schema = "core_schema")
public class ReviewCitationEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "review_section_id", nullable = false)
    private ReviewSectionEntity reviewSection;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "paper_id", nullable = false)
    private PaperEntity paper;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "paper_file_id", nullable = false)
    private PaperFileEntity paperFile;

    @Column(name = "source_chunk_id", nullable = false)
    private UUID sourceChunkId;

    @Column(name = "citation_number", nullable = false)
    private Integer citationNumber;

    @Column(name = "page_number")
    private Integer pageNumber;

    @Column(name = "section_title", length = 255)
    private String sectionTitle;

    @Column(name = "evidence_text", nullable = false, columnDefinition = "text")
    private String evidenceText;

    @Column(name = "created_at", nullable = false, insertable = false, updatable = false)
    private OffsetDateTime createdAt;

    protected ReviewCitationEntity() {}

    public UUID getId() { return id; }
    public ReviewSectionEntity getReviewSection() { return reviewSection; }
    public void setReviewSection(ReviewSectionEntity reviewSection) { this.reviewSection = reviewSection; }
    public PaperEntity getPaper() { return paper; }
    public void setPaper(PaperEntity paper) { this.paper = paper; }
    public PaperFileEntity getPaperFile() { return paperFile; }
    public void setPaperFile(PaperFileEntity paperFile) { this.paperFile = paperFile; }
    public UUID getSourceChunkId() { return sourceChunkId; }
    public void setSourceChunkId(UUID sourceChunkId) { this.sourceChunkId = sourceChunkId; }
    public Integer getCitationNumber() { return citationNumber; }
    public void setCitationNumber(Integer citationNumber) { this.citationNumber = citationNumber; }
    public Integer getPageNumber() { return pageNumber; }
    public void setPageNumber(Integer pageNumber) { this.pageNumber = pageNumber; }
    public String getSectionTitle() { return sectionTitle; }
    public void setSectionTitle(String sectionTitle) { this.sectionTitle = sectionTitle; }
    public String getEvidenceText() { return evidenceText; }
    public void setEvidenceText(String evidenceText) { this.evidenceText = evidenceText; }
    public OffsetDateTime getCreatedAt() { return createdAt; }
}
