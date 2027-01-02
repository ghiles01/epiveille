package fr.epiveille.mlclient;

import com.fasterxml.jackson.annotation.JsonIgnoreProperties;
import java.net.URI;
import java.net.http.HttpClient;
import java.util.List;
import java.util.Optional;
import java.util.function.Supplier;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpStatus;
import org.springframework.http.HttpStatusCode;
import org.springframework.http.MediaType;
import org.springframework.http.client.JdkClientHttpRequestFactory;
import org.springframework.stereotype.Component;
import org.springframework.util.LinkedMultiValueMap;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.client.RestClientResponseException;
import org.springframework.web.multipart.MultipartFile;
import org.springframework.web.server.ResponseStatusException;
import org.springframework.web.util.UriBuilder;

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
        // Évite la négociation h2c qui peut faire perdre le corps multipart à Uvicorn.
        this(RestClient.builder().requestFactory(new JdkClientHttpRequestFactory(
            HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build())), baseUrl);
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

    /** Transmet le fichier à ml-service en conservant son nom et son contenu binaire. */
    public DatasetSummary uploadDataset(MultipartFile file) {
        var parts = new LinkedMultiValueMap<String, Object>();
        parts.add("file", file.getResource());
        return call(() -> restClient.post()
            .uri("/datasets")
            .contentType(MediaType.MULTIPART_FORM_DATA)
            .body(parts)
            .retrieve()
            .body(DatasetSummary.class));
    }

    /** Charge le profil de la version sélectionnée dans l'atelier. */
    public ProfileResult profile(long datasetId, int version) {
        return call(() -> restClient.get()
            .uri("/datasets/{id}/versions/{version}/profile", datasetId, version)
            .retrieve()
            .body(ProfileResult.class));
    }

    /** Transmet les noms de colonnes comme valeurs de paramètres, même avec des caractères réservés. */
    public ChartResult chart(long datasetId, int version, String kind, String x, String y) {
        return call(() -> restClient.get()
            .uri(uri -> chartUri(uri, datasetId, version, kind, x, y))
            .retrieve()
            .body(ChartResult.class));
    }

    /** Charge les coefficients et les effectifs de la matrice. */
    public CorrelationMatrix correlations(long datasetId, int version, String method) {
        return call(() -> restClient.get()
            .uri("/datasets/{id}/versions/{version}/correlations?method={method}",
                datasetId, version, method)
            .retrieve()
            .body(CorrelationMatrix.class));
    }

    /** Charge les coefficients associés à la cible choisie. */
    public TargetCorrelations targetCorrelations(long datasetId, int version, String target) {
        return call(() -> restClient.get()
            .uri("/datasets/{id}/versions/{version}/correlations/target?target={target}",
                datasetId, version, target)
            .retrieve()
            .body(TargetCorrelations.class));
    }

    /** Même sélection de version et de colonnes qu'en GET, avec les filtres dans le corps. */
    public ProfileResult filteredProfile(long id, int version, FilterRequest filters) {
        return call(() -> restClient.post()
            .uri("/datasets/{id}/versions/{version}/profile", id, version)
            .body(filters).retrieve().body(ProfileResult.class));
    }

    public ChartResult filteredChart(long id, int version, String kind, String x, String y,
            FilterRequest filters) {
        return call(() -> restClient.post()
            .uri(uri -> chartUri(uri, id, version, kind, x, y))
            .body(filters).retrieve().body(ChartResult.class));
    }

    private static URI chartUri(UriBuilder uri, long id, int version, String kind, String x, String y) {
        var chart = uri.path("/datasets/{id}/versions/{version}/charts")
            .queryParam("kind", "{kind}").queryParam("x", "{x}");
        return y == null ? chart.build(id, version, kind, x)
            : chart.queryParam("y", "{y}").build(id, version, kind, x, y);
    }

    public CorrelationMatrix filteredCorrelations(long id, int version, String method,
            FilterRequest filters) {
        return call(() -> restClient.post()
            .uri("/datasets/{id}/versions/{version}/correlations?method={method}", id, version, method)
            .body(filters).retrieve().body(CorrelationMatrix.class));
    }

    public TargetCorrelations filteredTarget(long id, int version, String target,
            FilterRequest filters) {
        return call(() -> restClient.post()
            .uri("/datasets/{id}/versions/{version}/correlations/target?target={target}",
                id, version, target)
            .body(filters).retrieve().body(TargetCorrelations.class));
    }

    /** Les jeux de démonstration utilisables pour l'entraînement. */
    public List<DemoDataset> trainingDatasets() {
        return call(() -> restClient.get()
            .uri("/training/datasets")
            .retrieve()
            .body(new ParameterizedTypeReference<List<DemoDataset>>() {}));
    }

    /** Demande un aperçu temporaire du prétraitement à ml-service. */
    public PreviewResult preview(PreviewRequest request) {
        return call(() -> restClient.post()
            .uri("/preprocessing/preview")
            .body(request)
            .retrieve()
            .body(PreviewResult.class));
    }

    /** Entraîne un modèle. La réponse arrive quand le calcul est terminé. */
    public TrainingResult train(TrainingRequest request) {
        return call(() -> restClient.post()
            .uri("/training")
            .body(request)
            .retrieve()
            .body(TrainingResult.class));
    }

    /** Explique un modèle entraîné dans l'atelier (SHAP, importance, contrefactuels). */
    public ExplainResult explain(ExplainRequest request) {
        return call(() -> restClient.post()
            .uri("/explain")
            .body(request)
            .retrieve()
            .body(ExplainResult.class));
    }

    /** Les dernières prévisions, éventuellement pour une région ou un horizon (1 ou 2). */
    public List<Forecast> forecasts(String region, Integer horizon) {
        return call(() -> restClient.get()
            .uri(uri -> uri.path("/forecasts")
                .queryParamIfPresent("region", Optional.ofNullable(region))
                .queryParamIfPresent("horizon", Optional.ofNullable(horizon))
                .build())
            .retrieve()
            .body(new ParameterizedTypeReference<List<Forecast>>() {}));
    }

    /** Les dernières semaines observées d'une région, de la plus ancienne à la plus récente. */
    public List<ObservedWeek> forecastHistory(String region, int weeks) {
        return call(() -> restClient.get()
            .uri("/forecasts/history?region={region}&weeks={weeks}", region, weeks)
            .retrieve()
            .body(new ParameterizedTypeReference<List<ObservedWeek>>() {}));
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
