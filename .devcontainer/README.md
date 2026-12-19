# EpiVeille dans GitHub Codespaces

Codespaces lance tout le projet (les 10 services) dans une machine Linux du cloud de GitHub,
gratuitement pour les étudiants, avec un lien public pour les démos.

- Gratuit : 180 heures-cœur et 20 Go-mois par mois (compte étudiant). La machine à 4 cœurs
  compte 4 heures-cœur par heure, soit environ **45 h par mois**.
- Le codespace **s'arrête après 30 minutes sans activité** : le site n'est pas en ligne 24 h/24,
  et le cycle de la semaine (Prefect) ne tourne pas quand il est arrêté.
- Le stockage compte même quand le codespace est arrêté : **supprimez les codespaces inutiles**.

## Lancer une démo

1. Sur la page du dépôt : **Code**, onglet **Codespaces**, **⋯**, **New with options**,
   puis **Machine type : 4-core**, et **Create codespace**.
2. La première fois, il faut 10 à 20 minutes : création du `.env`, puis construction des images.
   Suivre l'avancement dans le terminal : `docker compose ps`.
3. Le mot de passe des comptes de test : `grep DEV_USERS_PASSWORD .env`.
4. Onglet **Ports** (en bas) : clic droit sur le port **3000**, **Port Visibility**, **Public**.
   Le lien de la colonne **Forwarded Address** est celui à envoyer.
5. Après la démo : en bas à gauche, **Codespaces**, **Stop Current Codespace**.

## Secrets (facultatif)

Dans **github.com > Settings > Codespaces > Secrets**, pour ce dépôt :
- `GROQ_API_KEY` : la clé du LLM des agents ;
- `DEV_USERS_PASSWORD` : un mot de passe fixe pour les comptes de test.

Ils sont lus à la création du codespace. Ne jamais les écrire dans le code.
