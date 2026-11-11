package fr.epiveille.agent;

import fr.epiveille.common.Todo;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import java.util.Map;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Conversation avec l'assistant (lot 5). */
@RestController
@RequestMapping("/api/chat")
public class ChatController {

    public record ChatRequest(@NotBlank String message, Long conversationId) {
    }

    @PostMapping
    public Map<String, Object> chat(@Valid @RequestBody ChatRequest request) {
        throw Todo.notImplemented("Assistant", "lot 5");
    }

    /** body : {"useful": true, "comment": "..."} */
    @PostMapping("/{conversationId}/feedback")
    public void feedback(@PathVariable long conversationId, @RequestBody Map<String, Object> body) {
        throw Todo.notImplemented("Avis sur une réponse", "lot 5");
    }
}
