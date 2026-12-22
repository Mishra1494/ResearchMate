package com.researchmate.paper;

import jakarta.persistence.Column;
import jakarta.persistence.Embeddable;
import java.io.Serializable;
import java.util.Objects;
import java.util.UUID;

@Embeddable
public class PaperTagId implements Serializable {

    @Column(name = "workspace_id", nullable = false)
    private UUID workspaceId;

    @Column(name = "paper_id", nullable = false)
    private UUID paperId;

    @Column(name = "tag_id", nullable = false)
    private UUID tagId;

    protected PaperTagId() {}

    public PaperTagId(UUID workspaceId, UUID paperId, UUID tagId) {
        this.workspaceId = workspaceId;
        this.paperId = paperId;
        this.tagId = tagId;
    }

    public UUID getWorkspaceId() { return workspaceId; }
    public UUID getPaperId() { return paperId; }
    public UUID getTagId() { return tagId; }

    @Override
    public boolean equals(Object o) {
        if (this == o) return true;
        if (!(o instanceof PaperTagId that)) return false;
        return Objects.equals(workspaceId, that.workspaceId)
                && Objects.equals(paperId, that.paperId)
                && Objects.equals(tagId, that.tagId);
    }

    @Override
    public int hashCode() {
        return Objects.hash(workspaceId, paperId, tagId);
    }
}
