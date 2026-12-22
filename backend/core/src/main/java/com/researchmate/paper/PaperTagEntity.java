package com.researchmate.paper;

import jakarta.persistence.Column;
import jakarta.persistence.EmbeddedId;
import jakarta.persistence.Entity;
import jakarta.persistence.Table;
import java.time.OffsetDateTime;

@Entity
@Table(name = "paper_tags", schema = "core_schema")
public class PaperTagEntity {

    @EmbeddedId
    private PaperTagId id;

    @Column(name = "created_at", nullable = false, insertable = false, updatable = false)
    private OffsetDateTime createdAt;

    protected PaperTagEntity() {}

    public PaperTagId getId() { return id; }
    public void setId(PaperTagId id) { this.id = id; }
    public OffsetDateTime getCreatedAt() { return createdAt; }
}
