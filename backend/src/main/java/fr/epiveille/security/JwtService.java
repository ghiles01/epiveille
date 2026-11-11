package fr.epiveille.security;

import fr.epiveille.user.User;
import java.time.Duration;
import java.time.Instant;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.security.oauth2.jose.jws.MacAlgorithm;
import org.springframework.security.oauth2.jwt.JwsHeader;
import org.springframework.security.oauth2.jwt.JwtClaimsSet;
import org.springframework.security.oauth2.jwt.JwtEncoder;
import org.springframework.security.oauth2.jwt.JwtEncoderParameters;
import org.springframework.stereotype.Service;

/** Fabrique les jetons JWT remis après une connexion réussie. */
@Service
public class JwtService {

    private final JwtEncoder encoder;
    private final Duration ttl;

    public JwtService(JwtEncoder encoder, @Value("${security.jwt.ttl:PT8H}") Duration ttl) {
        this.encoder = encoder;
        this.ttl = ttl;
    }

    public String issueToken(User user) {
        Instant now = Instant.now();
        JwtClaimsSet claims = JwtClaimsSet.builder()
            .issuer("epiveille")
            .issuedAt(now)
            .expiresAt(now.plus(ttl))
            .subject(user.getEmail())
            .claim("role", user.getRole().name())
            .claim("name", user.getFullName())
            .build();
        JwsHeader header = JwsHeader.with(MacAlgorithm.HS256).build();
        return encoder.encode(JwtEncoderParameters.from(header, claims)).getTokenValue();
    }

    public Duration getTtl() {
        return ttl;
    }
}
