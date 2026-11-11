package fr.epiveille.user;

import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;

/** Accès à la table des comptes. Spring écrit les requêtes à partir du nom des méthodes. */
public interface UserRepository extends JpaRepository<User, Long> {

    Optional<User> findByEmail(String email);

    boolean existsByEmail(String email);
}
