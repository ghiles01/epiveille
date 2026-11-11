package fr.epiveille.events;

import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;
import java.util.Map;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.http.HttpStatus;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestHeader;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.ResponseStatus;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.server.ResponseStatusException;

/**
 * Événements envoyés par ml-service (fin du cycle hebdomadaire, fin d'une analyse…).
 *
 * <p>Pas de jeton JWT ici : la route est protégée par INTERNAL_API_TOKEN, partagé entre
 * les deux services. Lot 5 : à l'événement "weekly-cycle-done", créer alertes et bulletin.
 */
@RestController
@RequestMapping("/internal/events")
public class InternalEventController {

    private static final Logger log = LoggerFactory.getLogger(InternalEventController.class);

    public record InternalEvent(@NotBlank String event, Map<String, Object> payload) {
    }

    private final byte[] expectedToken;

    public InternalEventController(@Value("${security.internal-token:}") String expectedToken) {
        this.expectedToken = expectedToken.getBytes(StandardCharsets.UTF_8);
    }

    @PostMapping
    @ResponseStatus(HttpStatus.ACCEPTED)
    public void receive(
        @RequestHeader(name = "X-Internal-Token", required = false) String token,
        @Valid @RequestBody InternalEvent event) {
        byte[] received = (token == null ? "" : token).getBytes(StandardCharsets.UTF_8);
        if (expectedToken.length == 0 || !MessageDigest.isEqual(expectedToken, received)) {
            throw new ResponseStatusException(HttpStatus.UNAUTHORIZED, "Jeton interne invalide.");
        }
        log.info("Événement reçu de ml-service : {} {}", event.event(), event.payload());
    }
}
