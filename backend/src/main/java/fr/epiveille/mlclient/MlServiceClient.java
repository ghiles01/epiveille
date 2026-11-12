package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import java.util.List;
import java.util.Optional;
import java.util.function.Supplier;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.stereotype.Component;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.server.ResponseStatusException;

/**
 * Client du service de calcul (ml-service). Toutes les communications avec lui passent ici.
 *
 * <p>Les erreurs de ml-service sont relayées à l'interface avec leur message : une erreur
 * 422 (données invalides) ou 501 (pas encore codé) garde son code. Si ml-service ne répond
 * pas ou plante, l'interface reçoit 502.
 *
 * <p>À l'étape 8, ce client sera complété par un client généré depuis
 * contracts/ml-service.openapi.json.
 */
@Component
public class MlServiceClient {

    private final RestClient restClient;

    @Autowired
    public MlServiceClient(@Value("${ml-service.url}") String baseUrl) {
        this(RestClient.builder(), baseUrl);
    }

    /** Pour les tests : le builder peut être relié à un faux ml-service (MockRestServiceServer). */
    MlServiceClient(RestClient.Builder builder, String baseUrl) {
        this.restClient = builder.baseUrl(baseUrl).build();
    }

    /** Les algorithmes du registre, éventuellement filtrés par famille. */
    public List<AlgorithmInfo> algorithms(String family) {
        return call(() -> restClient.get()
            .uri(uri -> uri.path("/algorithms")
                .queryParamIfPresent("family", Optional.ofNullable(family))
                .build())
            .retrieve()
            .body(new ParameterizedTypeReference<List<AlgorithmInfo>>() {}));
    }

    /** Les jeux de démonstration utilisables pour l'entraînement. */
    public List<DemoDataset> trainingDatasets() {
        return call(() -> restClient.get()
            .uri("/training/datasets")
            .retrieve()
            .body(new ParameterizedTypeReference<List<DemoDataset>>() {}));
    }

    /** Entraîne un modèle. La réponse arrive quand le calcul est terminé. */
    public TrainingResult train(TrainingRequest request) {
        return call(() -> restClient.post()
            .uri("/training")
            .body(request)
            .retrieve()
            .body(TrainingResult.class));
    }

    /** Exécute un appel et traduit ses erreurs en réponses HTTP pour l'interface. */
    private <T> T call(Supplier<T> request) {
        try {
            return request.get();
        } catch (RestClientResponseException e) {
            HttpStatusCode status = e.getStatusCode();
            String detail = detailOf(e);
            // 401 et 403 viendraient d'un problème entre services : relayés tels quels,
            // ils déconnecteraient l'utilisateur. On les traite comme une panne.
            int code = status.value();
            boolean relay = (status.is4xxClientError() && code != 401 && code != 403)
                || code == HttpStatus.NOT_IMPLEMENTED.value();
            if (relay) {
                throw new ResponseStatusException(status, detail, e);
            }
            throw new ResponseStatusException(
                HttpStatus.BAD_GATEWAY, "Erreur du service de calcul : " + detail, e);
        } catch (RestClientException e) {
            throw new ResponseStatusException(
                HttpStatus.BAD_GATEWAY, "Le service de calcul ne répond pas.", e);
        }
    }

    /** Le message d'erreur de ml-service : toujours {"detail": "..."}. */
    private static String detailOf(RestClientResponseException e) {
        try {
            MlError body = e.getResponseBodyAs(MlError.class);
            if (body != null && body.detail() != null) {
                return body.detail();
            }
        } catch (RuntimeException ignored) {
            // Réponse qui n'est pas du JSON : on garde le message générique ci-dessous.
        }
        return "erreur " + e.getStatusCode().value();
    }

    @JsonIgnoreProperties(ignoreUnknown = true)
    record MlError(String detail) {
    }
}
