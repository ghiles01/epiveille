package fr.epiveille.report;

import fr.epiveille.common.Todo;
import java.util.Map;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

/** Rapports d'analyse en PDF (lot 5). */
@RestController
@RequestMapping("/api/reports")
public class ReportController {

    /** body : {"analysisId": 3} */
    @PostMapping
    public Map<String, Object> create(@RequestBody Map<String, Object> body) {
        throw Todo.notImplemented("Création d'un rapport", "lot 5");
    }

    @GetMapping("/{id}/pdf")
    public byte[] pdf(@PathVariable long id) {
        throw Todo.notImplemented("Export PDF", "lot 5");
    }
}
