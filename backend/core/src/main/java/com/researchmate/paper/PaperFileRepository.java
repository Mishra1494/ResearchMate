package com.researchmate.paper;

import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface PaperFileRepository extends JpaRepository<PaperFileEntity, UUID> {
}
