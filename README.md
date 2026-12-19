# SmartNetwork AI

Un assistant qui aide à analyser une topologie réseau, expliquer les erreurs de configuration et proposer des corrections.

Prototype MVP de supervision réseau et d'aide au diagnostic. La première version
met l'accent sur un parcours démontrable : connexion, réseau, équipement,
mesure simulée, détection par règle et alerte explicable.

> Les scénarios actuels sont uniquement simulés. Le prototype ne lance pas de
> ping, de découverte réseau ni d'action sur des équipements réels.

## Prérequis

- Python 3.10 ou plus récent
- MySQL facultatif : SQLite est utilisé par défaut pour démarrer rapidement

## Installation sous Windows

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
python backend\manage.py migrate
python backend\manage.py createsuperuser
python backend\manage.py runserver
```

Ouvrir http://127.0.0.1:8000/ et se connecter avec le compte créé. L'interface
d'administration est disponible à `/admin/`.

### Utiliser MySQL

Créer une base et un utilisateur MySQL, puis définir `DB_ENGINE=mysql`,
`DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST` et `DB_PORT` dans `.env`.
Les valeurs de connexion ne doivent pas être commitées.

## Fonctionnalités présentes

- Connexion/déconnexion avec l'authentification Django.
- Création et consultation des réseaux et équipements de l'utilisateur connecté.
- Scénarios simulés « indisponible », « latence élevée » et « retour à la normale ».
- Détection explicable par règles, génération d'alertes et historique des mesures.
- API REST en lecture, protégée par authentification et limitée aux réseaux autorisés.
- Django Admin pour administrer les données du prototype.

## Vérification

```powershell
python backend\manage.py test networks
python backend\manage.py check
```

Les contrôles réels, la collecte périodique, les rôles avancés, les exports PDF,
la modélisation IA statistique et le déploiement de production restent à réaliser.
Une absence de réponse ne doit jamais être présentée comme une preuve certaine de panne.
