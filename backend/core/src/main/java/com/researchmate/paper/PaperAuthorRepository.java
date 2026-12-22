package com.researchmate.paper;

import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface PaperAuthorRepository extends JpaRepository<PaperAuthorEntity, UUID> {
}
