# backend/agent/assistant.py
import platform
import re

import actions
import linux_audit
import windows_audit
from analyzer import analyze
from llm import explain, PROMPT

NOM = "SmartNetwork AI"
MOTS_AUDIT = ("sécur", "secur", "protect", "faille", "audit", "vulnér", "vulner",
              "vérifie", "verifie", "vérifier", "verifier")
MOTS_CONFIG = ("config", "fichier", "switch", "vlan")
MOTS_FIN = ("quitter", "exit", "au revoir", "bye", "stop")
PROMPT_LIBRE = (
    "Tu es SmartNetwork AI, assistant d'un administrateur réseau et système. "
    "Réponds en français, brièvement et exactement. N'invente jamais de commande.\n\n"
    "Question : {config}"
)


def afficher(problems):
    if not problems:
        print("Aucun problème détecté par les règles.")
    for p in problems:
        print(f"[{p['severity'].upper()}] {p['interface']} : {p['message']}")
        print("    correction :", p["fix"].replace("\n", " / "))


def faire_audit():
    systeme = platform.system()
    if systeme == "Windows":
        etat, problems = windows_audit.audit()
        prompt = windows_audit.WINDOWS_PROMPT
    elif systeme == "Linux":
        etat, problems = linux_audit.audit()
        prompt = linux_audit.LINUX_PROMPT
    else:
        print("Je gère Windows et Linux pour l'audit.")
        return

    afficher(problems)
    if not problems:
        print("\nLa machine semble en ordre sur les points que je vérifie "
              "(pare-feu, antivirus, UAC, Bureau à distance, ports sensibles).")
        return

    print("\nJe prépare l'explication...\n")
    print(explain(etat, problems, prompt))
    corrigeables = [p for p in problems if p.get("auto")]
    if systeme == "Windows" and corrigeables:
        if actions.confirmer(f"\nJe peux corriger {len(corrigeables)} problème(s). "
                             "On les passe en revue un par un ?"):
            actions.appliquer_corrections(corrigeables)


def analyser_fichier():
    chemin = input("Chemin du fichier de configuration : ").strip().strip('"')
    try:
        with open(chemin, encoding="utf-8", errors="replace") as f:
            texte = f.read()
    except OSError as e:
        print(f"Impossible de lire ce fichier ({e}).")
        return
    problems = analyze(texte)
    afficher(problems)
    print("\nJe prépare l'explication...\n")
    print(explain(texte, problems, PROMPT))


def configurer_vm():
    ip = actions.demarrer_vm()
    if ip:
        actions.installer_agent_vm(ip)


def lancer():
    print(f"Bonjour, je suis {NOM}.")
    print("Qu'est-ce que tu veux faire sur cette machine ?")
    print("(ex. : vérifier la protection de la machine, ouvrir le bloc-notes,")
    print(" démarrer ma machine virtuelle et y installer l'agent, quitter)\n")
    if platform.system() == "Windows" and not actions.est_admin():
        print("Note : je tourne sans droits administrateur. Je peux vérifier,")
        print("mais pas corriger. Relance le terminal en administrateur pour corriger.\n")
    while True:
        try:
            texte = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if not texte:
            continue
        bas = texte.lower()
        mots = set(re.findall(r"\w+", bas))
        if any(m in bas for m in MOTS_FIN):
            print("À bientôt.")
            break
        if bas.startswith(("bonjour", "salut", "hello")):
            print("Bonjour ! Que veux-tu faire ?")
        elif "vm" in mots or "vmware" in mots or "machine virtuelle" in bas:
            configurer_vm()
        elif bas.startswith(("ouvre", "ouvrir", "lance", "démarre")) and actions.ouvrir_application(bas):
            pass
        elif any(m in bas for m in MOTS_AUDIT):
            faire_audit()
        elif any(m in bas for m in MOTS_CONFIG):
            analyser_fichier()
        else:
            print(explain(texte, [], PROMPT_LIBRE))
        print("\nQu'est-ce que je peux faire d'autre ?")