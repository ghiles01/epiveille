package fr.epiveille.user;

import java.time.Instant;
import java.util.List;
import org.springframework.data.domain.Sort;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Gestion des comptes, réservée aux administrateurs (règle /api/admin/** de SecurityConfig). */
@RestController
@RequestMapping("/api/admin/users")
public class UserAdminController {

    public record UserSummary(Long id, String email, String fullName, Role role, boolean enabled, Instant createdAt) {
    }

    private final UserRepository users;

    public UserAdminController(UserRepository users) {
        this.users = users;
    }

    @GetMapping
    public List<UserSummary> list() {
        return users.findAll(Sort.by("email")).stream()
            .map(u -> new UserSummary(
                u.getId(), u.getEmail(), u.getFullName(), u.getRole(), u.isEnabled(), u.getCreatedAt()))
            .toList();
    }
}
