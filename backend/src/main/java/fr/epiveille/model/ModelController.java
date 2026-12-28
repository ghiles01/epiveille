package fr.epiveille.model;

import fr.epiveille.common.Todo;
import fr.epiveille.mlclient.MlServiceClient;
import fr.epiveille.mlclient.ModelSummary;
import fr.epiveille.mlclient.RegisteredModelVersion;
import java.util.List;
import java.util.Map;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

/** Modèles enregistrés et promotion via le registre MLflow. */
@RestController
@RequestMapping("/api/models")
public class ModelController {

    private final MlServiceClient ml;

    public ModelController(MlServiceClient ml) {
        this.ml = ml;
    }

    @GetMapping
    public List<ModelSummary> list() {
        return ml.models();
    }

    /** Met en production un modèle de l'atelier. body : {"analysisId": 3, "schedule": "0 6 * * 4"} */
    @PostMapping("/deploy")
    public ModelSummary deploy(@RequestBody Map<String, Object> body) {
        throw Todo.notImplemented("Mise en production", "lot 3");
    }

    @PostMapping("/{name}/promote")
    @PreAuthorize("hasRole('ADMIN')")
    public RegisteredModelVersion promote(@PathVariable String name, @RequestParam int version) {
        return ml.promote(name, version);
    }

    @PostMapping("/{name}/rollback")
    @PreAuthorize("hasRole('ADMIN')")
    public ModelSummary rollback(@PathVariable String name) {
        throw Todo.notImplemented("Retour à la version précédente", "lot 3");
    }
}
