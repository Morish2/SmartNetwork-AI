# backend/agent/cli.py
import argparse
import platform
import sys

import assistant
import linux_audit
from analyzer import analyze
from llm import explain, PROMPT

sys.stdout.reconfigure(encoding="utf-8")


def main():
    if len(sys.argv) == 1:
        assistant.lancer()
        return

    commun = argparse.ArgumentParser(add_help=False)
    commun.add_argument("--sans-ia", action="store_true",
                        help="affiche seulement les résultats des règles")
    parser = argparse.ArgumentParser(description="SmartNetwork AI en ligne de commande")
    sub = parser.add_subparsers(dest="cmd", required=True)
    c = sub.add_parser("config", parents=[commun],
                       help="analyse un fichier de configuration Cisco")
    c.add_argument("fichier")
    sub.add_parser("linux", parents=[commun],
                   help="audit de sécurité du serveur Linux local (lecture seule)")
    args = parser.parse_args()

    if args.cmd == "config":
        with open(args.fichier, encoding="utf-8") as f:
            texte = f.read()
        problems = analyze(texte)
        prompt = PROMPT
    else:
        if platform.system() != "Linux":
            sys.exit("L'audit Linux doit être lancé sur une machine Linux.")
        texte, problems = linux_audit.audit()
        prompt = linux_audit.LINUX_PROMPT

    assistant.afficher(problems)
    if not args.sans_ia:
        print("\n--- Explication de l'agent ---")
        print(explain(texte, problems, prompt))


if __name__ == "__main__":
    main()