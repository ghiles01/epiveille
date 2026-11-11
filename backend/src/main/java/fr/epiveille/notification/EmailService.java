package fr.epiveille.notification;

import org.springframework.stereotype.Service;

/**
 * Envoi des alertes validées et du bulletin par e-mail (bonus, lot 5).
 *
 * <p>En développement, les e-mails arrivent dans mailpit : http://localhost:8025.
 * Nécessite spring-boot-starter-mail dans pom.xml.
 */
@Service
public class EmailService {

    public void send(String to, String subject, String html) {
        throw new UnsupportedOperationException("EmailService : pas encore implémenté (lot 5).");
    }
}
