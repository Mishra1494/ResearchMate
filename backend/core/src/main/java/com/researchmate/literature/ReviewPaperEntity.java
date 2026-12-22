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
@Table(name = "review_papers", schema = "core_schema")
public class ReviewPaperEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "review_id", nullable = false)
    private LiteratureReviewEntity review;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "paper_id", nullable = false)
    private PaperEntity paper;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "paper_file_id", nullable = false)
    private PaperFileEntity paperFile;

    @Column(name = "added_at", nullable = false, insertable = false, updatable = false)
    private OffsetDateTime addedAt;

    protected ReviewPaperEntity() {}

    public UUID getId() { return id; }
    public LiteratureReviewEntity getReview() { return review; }
    public void setReview(LiteratureReviewEntity review) { this.review = review; }
    public PaperEntity getPaper() { return paper; }
    public void setPaper(PaperEntity paper) { this.paper = paper; }
    public PaperFileEntity getPaperFile() { return paperFile; }
    public void setPaperFile(PaperFileEntity paperFile) { this.paperFile = paperFile; }
    public OffsetDateTime getAddedAt() { return addedAt; }
}
