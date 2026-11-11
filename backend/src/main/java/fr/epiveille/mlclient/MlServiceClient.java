package fr.epiveille.mlclient;

import java.util.List;
import java.util.Optional;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.core.ParameterizedTypeReference;
import org.springframework.http.HttpStatus;
import org.springframework.stereotype.Component;
import org.springframework.web.client.HttpClientErrorException;
import org.springframework.web.client.RestClient;
import org.springframework.web.client.RestClientException;
import org.springframework.web.server.ResponseStatusException;

/**
 * Client du service de calcul (ml-service). Toutes les communications avec lui passent ici.
 *
 * <p>À l'étape 8, ce client sera complété par un client généré depuis
 * contracts/ml-service.openapi.json.
 */
@Component
public class MlServiceClient {

    private final RestClient restClient;

    public MlServiceClient(@Value("${ml-service.url}") String baseUrl) {
        this.restClient = RestClient.builder().baseUrl(baseUrl).build();
    }

    /** Les algorithmes du registre, éventuellement filtrés par famille. */
    public List<AlgorithmInfo> algorithms(String family) {
        try {
            return restClient.get()
                .uri(uri -> uri.path("/algorithms")
                    .queryParamIfPresent("family", Optional.ofNullable(family))
                    .build())
                .retrieve()
                .body(new ParameterizedTypeReference<List<AlgorithmInfo>>() {});
        } catch (HttpClientErrorException e) {
            throw new ResponseStatusException(HttpStatus.BAD_REQUEST, "Famille d'algorithmes inconnue.", e);
        } catch (RestClientException e) {
            throw new ResponseStatusException(HttpStatus.BAD_GATEWAY, "Le service de calcul ne répond pas.", e);
        }
    }
}
