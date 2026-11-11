package fr.epiveille.feedback;

import fr.epiveille.common.Todo;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Retours des utilisateurs sur les groupes, les règles et les réponses (lot 5). */
@RestController
@RequestMapping("/api/feedback")
public class FeedbackController {

    /** target : "cluster", "rule", "answer"… ; targetId : son identifiant. */
    public record FeedbackRequest(@NotBlank String target, @NotBlank String targetId, boolean useful, String comment) {
    }

    @PostMapping
    public void send(@Valid @RequestBody FeedbackRequest request) {
        throw Todo.notImplemented("Enregistrement d'un retour", "lot 5");
    }
}
