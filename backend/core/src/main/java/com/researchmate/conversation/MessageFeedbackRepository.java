package com.researchmate.conversation;

import java.util.UUID;
import org.springframework.data.jpa.repository.JpaRepository;

public interface MessageFeedbackRepository extends JpaRepository<MessageFeedbackEntity, UUID> {
}
