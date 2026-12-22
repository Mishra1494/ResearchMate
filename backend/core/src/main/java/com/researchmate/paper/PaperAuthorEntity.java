package com.researchmate.paper;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.Table;
import java.util.UUID;

@Entity
@Table(name = "paper_authors", schema = "core_schema")
public class PaperAuthorEntity {

    @Id
    @GeneratedValue(strategy = GenerationType.UUID)
    private UUID id;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "paper_id", nullable = false)
    private PaperEntity paper;

    @Column(name = "author_name", nullable = false, length = 255)
    private String authorName;

    @Column(length = 255)
    private String affiliation;

    @Column(length = 50)
    private String orcid;

    @Column(name = "author_order", nullable = false)
    private Integer authorOrder;

    protected PaperAuthorEntity() {}

    public UUID getId() { return id; }
    public PaperEntity getPaper() { return paper; }
    public void setPaper(PaperEntity paper) { this.paper = paper; }
    public String getAuthorName() { return authorName; }
    public void setAuthorName(String authorName) { this.authorName = authorName; }
    public String getAffiliation() { return affiliation; }
    public void setAffiliation(String affiliation) { this.affiliation = affiliation; }
    public String getOrcid() { return orcid; }
    public void setOrcid(String orcid) { this.orcid = orcid; }
    public Integer getAuthorOrder() { return authorOrder; }
    public void setAuthorOrder(Integer authorOrder) { this.authorOrder = authorOrder; }
}
