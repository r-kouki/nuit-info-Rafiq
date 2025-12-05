# Rafiq-AI - Secrétaire Virtuel

Chatbot intelligent avec base de connaissances dynamique pour la Nuit de l'Info 2025.

## Fonctionnalités

- 🤖 **Chatbot IA** basé sur GPT-4o-mini
- 📝 **Base de connaissances dynamique** : L'utilisateur peut coller son propre texte
- 🔄 **Mode automatique** : Utilise le texte personnalisé OU la base de données Qdrant
- 📚 **Citations transparentes** : Affiche les sources utilisées
- 🎨 **Interface moderne** et responsive

## Installation

### 1. Installer les dépendances

```bash
pip install -r requirements_api.txt
```

### 2. Configurer l'environnement

Créer un fichier `.env` à la racine avec :

```
OPENAI_API_KEY=votre_clé_openai
QDRANT_URL=http://localhost:6333
QDRANT_API_KEY=votre_clé_qdrant (optionnel si local)
```

## Utilisation

### 1. Démarrer le serveur backend

```bash
python app.py
```

Le serveur démarre sur `http://localhost:8000`

### 2. Ouvrir le frontend

Ouvrir `frontend/index.html` dans un navigateur.

## Comment ça marche ?

### Mode par défaut (Qdrant)
- Sans texte personnalisé, le chatbot utilise la base de connaissances Qdrant (contenu du défi national).

### Mode personnalisé
1. L'utilisateur colle son texte dans la zone "Base de Connaissances"
2. Clique sur "Ajouter"
3. Le chatbot répond UNIQUEMENT à partir de ce texte
4. Pour revenir au mode Qdrant, cliquer sur "Réinitialiser"

## Architecture

```
Frontend (HTML/CSS/JS)
    ↓ HTTP
FastAPI Backend
    ↓
┌─────────────┬──────────────┐
│   Qdrant    │  In-Memory   │
│   (static)  │  FAISS       │
│             │  (dynamic)   │
└─────────────┴──────────────┘
```

## Endpoints API

- `GET /session/new` : Créer une nouvelle session
- `POST /add-knowledge` : Ajouter du texte personnalisé
- `POST /chat` : Envoyer un message
- `DELETE /session/{session_id}` : Supprimer la session

## Structure du projet

```
.
├── app.py                  # Backend FastAPI
├── requirements_api.txt    # Dépendances Python
├── .env                    # Variables d'environnement
├── llm_chunks_all.json     # Données pré-traitées
├── frontend/
│   ├── index.html         # Interface utilisateur
│   ├── style.css          # Styles
│   └── script.js          # Logique frontend
├── scripts/
│   ├── ingest_llm_chunks.py # Script d'ingestion Qdrant
│   └── llm_chunker.py       # Script de découpage PDF (GPT-4o)
└── Knowledge base/         # Documents PDF sources
```

## Diagrammes Mermaid

```mermaid
graph TD
    U[Utilisateur] -->|Questions via le navigateur| F[Interface Web<br/>HTML/CSS/JS]
    F -->|Requête HTTP| B[Backend FastAPI]
    B -->|Recherche sémantique| Q[(Base de connaissances<br/>vectorielle)]
    B -->|Appels IA (embeddings, réponses)| M[Services IA<br/>(modèles de langage)]
    Q -->|Passages pertinents| B
    M -->|Texte de réponse| B
    B -->|Réponse + sources| F
```

```mermaid
graph LR
    A[Pages web Nuit de l'Info<br/>+ Docs NIRD<br/>+ Contenu appli] --> B[Script de collecte<br/>(scraping)]
    B --> C[Nettoyage du texte<br/>et filtrage]
    C --> D[Découpage en<br/>petits morceaux]
    D --> E[Création d'empreintes<br/>(embeddings IA)]
    E --> F[(Base vectorielle<br/>Qdrant)]
    F --> G[Rafiq-AI utilise<br/>ces données pour répondre]
```

```mermaid
graph LR
    Dev[Équipe projet] -->|Construit l'image| Img[Image Docker<br/>Rafiq-AI]
    Img -->|Déploiement| S[Serveur<br/>(machine ou VM)]
    S -->|Exposition HTTP/HTTPS| Web[URL publique<br/>de l'application]
    User[Participants Nuit de l'Info] -->|Ouvre l'URL dans un navigateur| Web
    Web --> S
```

## Scripts Utilitaires

### Ré-ingérer les données
Si vous modifiez les PDFs ou voulez réinitialiser la base de données :

```bash
python scripts/ingest_llm_chunks.py
```

### Générer de nouveaux chunks
Pour traiter de nouveaux PDFs ajoutés dans `Knowledge base/` :

```bash
python scripts/llm_chunker.py
```


## Licence

Libre de droit (pour la Nuit de l'Info 2025)
