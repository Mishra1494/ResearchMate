package com.researchmate.usage;

import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface UsageEventRepository extends JpaRepository<UsageEventEntity, UUID> {
}
