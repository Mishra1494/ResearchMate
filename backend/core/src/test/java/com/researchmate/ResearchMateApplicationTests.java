package com.researchmate;

import static org.assertj.core.api.Assertions.assertThat;

import com.researchmate.identity.RoleRepository;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;

@SpringBootTest
class ResearchMateApplicationTests {

    @Autowired
    private RoleRepository roleRepository;

    @Test
    void contextLoadsAndSystemRolesAreSeeded() {
        assertThat(roleRepository.findByName("USER")).isPresent();
        assertThat(roleRepository.findByName("ADMIN")).isPresent();
    }
}
