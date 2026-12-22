package com.researchmate.paper;

import com.researchmate.identity.UserEntity;
import com.researchmate.workspace.WorkspaceEntity;
import jakarta.persistence.Column;
import jakarta.persistence.EmbeddedId;
import jakarta.persistence.Entity;
import jakarta.persistence.FetchType;
import jakarta.persistence.JoinColumn;
import jakarta.persistence.ManyToOne;
import jakarta.persistence.MapsId;
import jakarta.persistence.Table;
import java.time.OffsetDateTime;

@Entity
@Table(name = "workspace_papers", schema = "core_schema")
public class WorkspacePaperEntity {

    @EmbeddedId
    private WorkspacePaperId id;

    @MapsId("workspaceId")
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "workspace_id", nullable = false)
    private WorkspaceEntity workspace;

    @MapsId("paperId")
    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "paper_id", nullable = false)
    private PaperEntity paper;

    @ManyToOne(fetch = FetchType.LAZY, optional = false)
    @JoinColumn(name = "added_by", nullable = false)
    private UserEntity addedBy;

    @Column(name = "added_at", nullable = false, insertable = false, updatable = false)
    private OffsetDateTime addedAt;

    @Column(nullable = false, length = 30)
    private String status;

    protected WorkspacePaperEntity() {}

    public WorkspacePaperId getId() { return id; }
    public void setId(WorkspacePaperId id) { this.id = id; }
    public WorkspaceEntity getWorkspace() { return workspace; }
    public void setWorkspace(WorkspaceEntity workspace) { this.workspace = workspace; }
    public PaperEntity getPaper() { return paper; }
    public void setPaper(PaperEntity paper) { this.paper = paper; }
    public UserEntity getAddedBy() { return addedBy; }
    public void setAddedBy(UserEntity addedBy) { this.addedBy = addedBy; }
    public OffsetDateTime getAddedAt() { return addedAt; }
    public String getStatus() { return status; }
    public void setStatus(String status) { this.status = status; }
}
