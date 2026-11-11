package fr.epiveille.algorithm;

import fr.epiveille.mlclient.AlgorithmInfo;
import fr.epiveille.mlclient.MlServiceClient;
import java.util.List;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/**
 * Les algorithmes disponibles, lus dans le registre de ml-service.
 *
 * <p>Rien n'est écrit en dur ici : ajouter un algorithme en Python suffit pour qu'il apparaisse.
 */
@RestController
@RequestMapping("/api/algorithms")
public class AlgorithmController {

    private final MlServiceClient ml;

    public AlgorithmController(MlServiceClient ml) {
        this.ml = ml;
    }

    @GetMapping
    public List<AlgorithmInfo> list(@RequestParam(required = false) String family) {
        return ml.algorithms(family);
    }
}
