# backend/agent/linux_audit.py
import subprocess
from pathlib import Path

LINUX_PROMPT = """Tu es un expert en sécurité Linux. Voici l'état d'un serveur
et une liste de problèmes détectés automatiquement.
Règles strictes : pas de salutation ; pour chaque problème, le risque concret
en une ou deux phrases puis la commande de correction ; ne propose jamais une
commande dont tu n'es pas certain. À la fin, écris "Aucun autre problème certain."
sauf si tu en vois un évident dans les données.

État du système :
{config}

Problèmes détectés :
{problems}
"""

RISKY_PORTS = {21: "FTP", 23: "Telnet", 3306: "MySQL"}


def run(cmd):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        return (r.stdout or r.stderr).strip()
    except Exception as e:
        return f"(commande indisponible : {e})"


def read_file(path):
    try:
        return Path(path).read_text(encoding="utf-8", errors="replace")
    except Exception:
        return ""


def parse_sshd(text):
    """Retourne {option: valeur}, la première occurrence gagne (comme sshd)."""
    options = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        parts = line.split(None, 1)
        if len(parts) == 2:
            options.setdefault(parts[0].lower(), parts[1].strip().lower())
    return options


def audit():
    """Retourne (état_du_système_en_texte, liste_de_problèmes)."""
    problems = []
    sshd = parse_sshd(read_file("/etc/ssh/sshd_config"))
    ports = run(["ss", "-tuln"])
    ufw = run(["ufw", "status"])
    firewalld = run(["firewall-cmd", "--state"])
    passwd = read_file("/etc/passwd")

    if sshd.get("permitrootlogin") == "yes":
        problems.append({"severity": "error", "interface": "sshd",
            "message": "La connexion SSH directe en root est autorisée.",
            "fix": "sed -i 's/^PermitRootLogin.*/PermitRootLogin no/' /etc/ssh/sshd_config\nsystemctl restart sshd"})
    if sshd.get("permitemptypasswords") == "yes":
        problems.append({"severity": "error", "interface": "sshd",
            "message": "Les mots de passe vides sont autorisés en SSH.",
            "fix": "sed -i 's/^PermitEmptyPasswords.*/PermitEmptyPasswords no/' /etc/ssh/sshd_config\nsystemctl restart sshd"})
    if sshd.get("passwordauthentication", "yes") != "no":
        problems.append({"severity": "warning", "interface": "sshd",
            "message": "L'authentification SSH par mot de passe est active (préférer les clés).",
            "fix": "# après avoir installé ta clé publique :\nsed -i 's/^#\\?PasswordAuthentication.*/PasswordAuthentication no/' /etc/ssh/sshd_config\nsystemctl restart sshd"})

    for line in passwd.splitlines():
        champs = line.split(":")
        if len(champs) > 3 and champs[2] == "0" and champs[0] != "root":
            problems.append({"severity": "error", "interface": champs[0],
                "message": f"Le compte « {champs[0]} » a l'UID 0 (droits root).",
                "fix": f"usermod -u <nouvel_uid> {champs[0]}   # ou supprimer ce compte"})

    if "Status: active" not in ufw and firewalld.strip() != "running":
        problems.append({"severity": "warning", "interface": "pare-feu",
            "message": "Aucun pare-feu actif détecté (ufw ou firewalld).",
            "fix": "systemctl enable --now firewalld   # ou : ufw enable"})

    for line in ports.splitlines()[1:]:
        cols = line.split()
        if len(cols) < 5:
            continue
        hote, _, port = cols[4].rpartition(":")
        if port.isdigit() and int(port) in RISKY_PORTS and hote in ("0.0.0.0", "*", "[::]"):
            nom = RISKY_PORTS[int(port)]
            problems.append({"severity": "error", "interface": f"port {port}",
                "message": f"Le service {nom} écoute sur toutes les interfaces.",
                "fix": f"# limiter {nom} à localhost ou le bloquer au pare-feu"})

    etat = (f"--- sshd_config (options actives) ---\n{sshd}\n"
            f"--- ports en écoute ---\n{ports}\n"
            f"--- ufw ---\n{ufw}\n--- firewalld ---\n{firewalld}\n")
    return etat, problems