package com.researchmate.literature;

import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface ReviewCitationRepository extends JpaRepository<ReviewCitationEntity, UUID> {
}
