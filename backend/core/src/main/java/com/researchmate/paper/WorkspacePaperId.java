package com.researchmate.paper;

import jakarta.persistence.Column;
import jakarta.persistence.Embeddable;
import java.io.Serializable;
import java.util.Objects;
import java.util.UUID;

@Embeddable
public class WorkspacePaperId implements Serializable {

    @Column(name = "workspace_id", nullable = false)
    private UUID workspaceId;

    @Column(name = "paper_id", nullable = false)
    private UUID paperId;

    protected WorkspacePaperId() {}

    public WorkspacePaperId(UUID workspaceId, UUID paperId) {
        this.workspaceId = workspaceId;
        this.paperId = paperId;
    }

    public UUID getWorkspaceId() { return workspaceId; }
    public UUID getPaperId() { return paperId; }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof WorkspacePaperId that)) return false;
        return Objects.equals(workspaceId, that.workspaceId) && Objects.equals(paperId, that.paperId);
    }

    @Override
    public int hashCode() {
        return Objects.hash(workspaceId, paperId);
    }
}
