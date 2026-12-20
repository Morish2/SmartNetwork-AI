# backend/agent/llm.py
import json
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

# Modèles essayés dans l'ordre. Copie les identifiants exacts depuis AI Studio
# (bouton "Get code"), le premier est le principal, les suivants servent de secours.
MODELS = ["gemini-4-hydrogen", "gemini-2.5-flash"]
URL = "https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
RETRIES = 3        # tentatives par modèle
TIMEOUT = 60       # secondes

PROMPT = """Tu es un expert réseau Cisco (commutateurs de la gamme Catalyst 2960,
IOS 15, où le trunk utilise uniquement le dot1q).
Voici une configuration et une liste d'erreurs détectées automatiquement.

Règles strictes :
- Pas de salutation ni d'introduction.
- Pour chaque erreur listée : le problème en une phrase, sa conséquence
  concrète, puis les commandes de correction.
- Ne propose jamais de commande dont tu n'es pas certain qu'elle existe
  sur ce matériel.
- À la fin, signale une autre erreur seulement si elle est certaine et
  visible dans la configuration. Sinon écris : "Aucune autre erreur certaine."

Configuration :
{config}

Erreurs détectées :
{problems}
"""


def get_api_key():
    key = os.getenv("GEMINI_API_KEY")
    if key:
        return key
    env_file = Path(__file__).resolve().parents[2] / ".env"
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith("GEMINI_API_KEY="):
                return line.split("=", 1)[1].strip()
    return None


def call_model(model, body, key):
    req = urllib.request.Request(
        URL.format(model=model), data=body,
        headers={"Content-Type": "application/json", "x-goog-api-key": key},
    )
    with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
        data = json.load(resp)
    return data["candidates"][0]["content"]["parts"][0]["text"]


def explain(config, problems):
    """Explique les erreurs avec le modèle. Si tous les essais échouent,
    retourne au moins la liste des erreurs trouvées par les règles."""
    texte_problemes = "\n".join(
        f"- {p['interface']} : {p['message']}\n    correction : "
        + p["fix"].replace("\n", " / ")
        for p in problems
    ) or "Aucune erreur détectée par les règles."

    key = get_api_key()
    if not key:
        return "Clé GEMINI_API_KEY manquante dans .env.\n\n" + texte_problemes

    body = json.dumps({
        "contents": [{"parts": [{"text": PROMPT.format(
            config=config, problems=texte_problemes)}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 8192},
    }).encode("utf-8")

    derniere_erreur = None
    for model in MODELS:
        for essai in range(RETRIES):
            try:
                return call_model(model, body, key)
            except urllib.error.HTTPError as e:
                derniere_erreur = f"{model} : HTTP {e.code}"
                if e.code in (400, 401, 403, 404):
                    break            # inutile de réessayer ce modèle
            except Exception as e:
                derniere_erreur = f"{model} : {e}"
            time.sleep(2 * (essai + 1))   # attente avant nouvel essai

    return (f"Le modèle est indisponible ({derniere_erreur}).\n"
            "Erreurs trouvées par les règles seules :\n" + texte_problemes)