package fr.epiveille.explain;

import fr.epiveille.mlclient.ExplainRequest;
import fr.epiveille.mlclient.ExplainResult;
import fr.epiveille.mlclient.MlServiceClient;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Explications d'un modèle entraîné dans l'atelier (T7) : SHAP, importance, contrefactuels.
 *
 * <p>Comme pour l'entraînement, le backend ne calcule rien : il vérifie que l'utilisateur est
 * connecté (règle générale de SecurityConfig) et transmet la demande à ml-service. Les erreurs
 * de ml-service (modèle introuvable, réglage invalide…) arrivent à l'interface avec leur message.
 */
@RestController
@RequestMapping("/api/explain")
public class ExplainController {

    private final MlServiceClient ml;

    public ExplainController(MlServiceClient ml) {
        this.ml = ml;
    }

    @PostMapping
    public ExplainResult explain(@RequestBody ExplainRequest request) {
        return ml.explain(request);
    }
}
