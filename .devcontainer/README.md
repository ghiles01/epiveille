# EpiVeille dans GitHub Codespaces

Codespaces lance tout le projet (les 10 services) dans une machine Linux du cloud de GitHub,
sans rien installer sur votre PC. C'est gratuit pour les étudiants, et le site peut être ouvert
par un lien public pendant les démos.

## Ce qu'il faut savoir

- **Gratuit** : 180 heures-cœur et 20 Go-mois par mois (compte étudiant GitHub). La machine à
  4 cœurs compte 4 heures-cœur par heure, soit environ **45 h par mois**.
- **Le codespace s'arrête après 30 minutes sans activité.** Le site n'est donc pas en ligne
  24 h/24, et le cycle de la semaine (Prefect) ne tourne pas quand il est arrêté.
- **Le stockage compte même quand le codespace est arrêté** : supprimez ceux qui ne servent plus
  (github.com/codespaces).
- Une fois le quota du mois épuisé, Codespaces s'arrête : **rien n'est facturé** tant qu'aucun
  moyen de paiement n'est enregistré.

## 1. Créer le codespace (la première fois)

1. Sur la page du dépôt : bouton vert **Code**, onglet **Codespaces**, **⋯**,
   **New with options**.
2. **Branch** : `main` ; **Machine type** : **4-core** ; puis **Create codespace**.
3. Le codespace crée le fichier `.env` (mots de passe aléatoires) puis **lance les 10 services
   tout seul**. La première fois, comptez **10 à 20 minutes** (construction des images).

⚠️ **Ne lancez pas `docker compose up` vous-même pendant ce premier démarrage** : deux
lancements en même temps donnent l'erreur « Conflict. The container name … is already in use ».
Si ça arrive quand même : relancez simplement `docker compose up -d`.

Pour suivre le démarrage, dans le terminal :

    docker compose ps

C'est prêt quand tous les services sont `healthy` ou `running`.

## 2. Charger les données (une fois par codespace)

La base d'un codespace neuf est vide. Pour télécharger Sentinelles et Odissé :

    bash .devcontainer/charger-donnees.sh

Le chargement prend quelques minutes. On le suit dans Prefect : onglet **Ports**, port **4200**.

## 3. Se connecter

Le mot de passe des comptes de test (`user@`, `expert@`, `admin@epiveille.local`) :

    grep DEV_USERS_PASSWORD .env

Ne le collez pas dans un chat ni dans une issue : pendant une démo, le site est public.

## 4. Montrer le site (démo)

1. Onglet **Ports** (en bas) : clic droit sur le port **3000**, **Port Visibility**, **Public**.
2. Le lien de la colonne **Forwarded Address** (`https://…-3000.app.github.dev`) est celui à
   envoyer.
3. Après la démo : remettez le port en **Private**, puis en bas à gauche, **Codespaces**,
   **Stop Current Codespace**.

## 5. Les fois suivantes

Sur github.com/codespaces, cliquez sur votre codespace existant : il redémarre avec ses données,
et les 10 services se relancent tout seuls en 1 à 2 minutes.

## Secrets (facultatif)

Dans **github.com > Settings > Codespaces > Secrets**, pour ce dépôt :
- `GROQ_API_KEY` : la clé du LLM des agents ;
- `DEV_USERS_PASSWORD` : un mot de passe fixe pour les comptes de test.

Ils sont lus à la création du codespace. Ne jamais les écrire dans le code.
