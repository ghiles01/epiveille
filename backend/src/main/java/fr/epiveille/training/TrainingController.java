package fr.epiveille.training;

import fr.epiveille.mlclient.DemoDataset;
import fr.epiveille.mlclient.MlServiceClient;
import fr.epiveille.mlclient.TrainingRequest;
import fr.epiveille.mlclient.TrainingResult;
import java.util.List;
import org.springframework.security.core.Authentication;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/**
 * Entraînement supervisé synchrone : l'exemple complet de l'étape 7.
 *
 * <p>Le backend ne calcule rien : il vérifie l'utilisateur, ajoute son identité à la demande
 * et la transmet à ml-service. Pour les gros calculs, le lot 2 passera par
 * POST /api/analyses (calcul en arrière-plan, résultat consulté ensuite).
 */
@RestController
@RequestMapping("/api/training")
public class TrainingController {

    private final MlServiceClient ml;

    public TrainingController(MlServiceClient ml) {
        this.ml = ml;
    }

    @GetMapping("/datasets")
    public List<DemoDataset> datasets() {
        return ml.trainingDatasets();
    }

    @PostMapping
    public TrainingResult train(@RequestBody TrainingRequest request, Authentication user) {
        return ml.train(request.withRequestedBy(user.getName()));
    }
}
