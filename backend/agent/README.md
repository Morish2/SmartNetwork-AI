<!-- backend/agent/README.md -->
# SmartNetwork AI : l'agent

Agent IA qui aide les administrateurs réseau et système à vérifier une
configuration, comprendre les erreurs et les corriger.

## Le problème

Configurer et diagnostiquer un réseau demande de l'expérience. Une seule
erreur (VLAN non déclaré, trunk incomplet, pare-feu désactivé) peut bloquer
un réseau pendant des heures. Beaucoup d'écoles et de PME au Sénégal n'ont pas
d'ingénieur réseau disponible.

## Ce que fait l'agent

- **Page web** (`/agent/`) : on colle une configuration de switch Cisco. Les
  règles détectent les erreurs, puis le modèle les explique en français avec
  les commandes de correction.
- **Commande `smartnetwork`** : l'agent se présente et demande ce qu'on veut
  faire. Il peut ouvrir une application, auditer la machine (Windows ou Linux),
  analyser un fichier de configuration et corriger certains problèmes.

## Comment il est construit

1. **Les règles détectent** (Python, sans IA) : fiable et explicable.
2. **Le modèle explique** (Gemini) : il reçoit les erreurs déjà trouvées et les
   met en mots simples.
3. **Un repli** : si le modèle est indisponible, l'agent affiche quand même les
   erreurs trouvées par les règles.

## Sécurité par conception

- L'agent n'exécute **jamais** une commande écrite par le modèle. Il n'applique
  que des corrections prévues à l'avance dans ses règles.
- Chaque action demande une **confirmation** (o/n) avant de s'exécuter.
- Les corrections exigent un terminal **administrateur**.
- Toutes les actions sont écrites dans un **journal**
  (`~/.smartnetwork_actions.log`).
- Aucune clé d'API dans le code : elle est lue dans le fichier `.env`.

## Installation (Windows)

    py -m venv .venv
    .venv\Scripts\activate.bat
    python -m pip install -r requirements.txt
    python -m pip install -e .
    copy .env.example .env

Renseigner `GEMINI_API_KEY` dans `.env`, puis lancer :

    smartnetwork

## Exemples

- « vérifier la protection de la machine »
- « ouvre le bloc-notes »
- « analyser une configuration »

Sans conversation :

    python backend\agent\cli.py config backend\agent\test_config.txt
    python backend\agent\cli.py config backend\agent\test_config.txt --sans-ia

## Limites actuelles

- Les règles Cisco couvrent quelques erreurs classiques (VLAN, trunk, shutdown).
- L'agent comprend des mots-clés, pas toutes les phrases.
- L'audit Windows vérifie le pare-feu, l'antivirus, l'UAC, le Bureau à distance
  et quelques ports sensibles.
- Le démarrage d'une machine virtuelle VMware avec installation de l'agent est
  expérimental.