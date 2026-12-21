import ctypes
import subprocess
import tarfile
import tempfile
from datetime import datetime
from pathlib import Path

JOURNAL = Path.home() / ".smartnetwork_actions.log"
RACINE = Path(__file__).resolve().parents[2]
VMRUN = r"C:\Program Files (x86)\VMware\VMware Workstation\vmrun.exe"

APPLICATIONS = {
    "bloc-notes": "notepad", "notepad": "notepad", "calculatrice": "calc",
    "navigateur": "msedge", "edge": "msedge", "terminal": "cmd", "cmd": "cmd",
    "powershell": "powershell",
    "vmware": r"C:\Program Files (x86)\VMware\VMware Workstation\vmware.exe",
}

INSTALL_VM = (
    "mkdir -p ~/sn-src && tar xzf ~/smartnetwork-src.tgz -C ~/sn-src && "
    "(command -v apt-get >/dev/null && sudo apt-get update && "
    "sudo apt-get install -y python3 python3-venv python3-pip "
    "|| sudo dnf install -y python3 python3-pip) && "
    "python3 -m venv ~/sn && ~/sn/bin/pip install ~/sn-src && "
    "sudo ln -sf ~/sn/bin/smartnetwork /usr/local/bin/smartnetwork && "
    "echo INSTALLATION_TERMINEE"
)


def confirmer(question):
    return input(f"{question} (o/n) ").strip().lower() in ("o", "oui", "y", "yes")


def journaliser(texte):
    with open(JOURNAL, "a", encoding="utf-8") as f:
        f.write(f"{datetime.now():%Y-%m-%d %H:%M:%S}  {texte}\n")


def est_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


def ouvrir_application(texte):
    for nom, commande in APPLICATIONS.items():
        if nom in texte.lower():
            if confirmer(f"Je peux ouvrir {nom}. Je le fais ?"):
                subprocess.Popen(["cmd", "/c", "start", "", commande])
                journaliser(f"ouverture de {nom}")
                print(f"{nom} est ouvert.")
            return True
    return False


def appliquer_corrections(problems):
    """Applique, une par une et après confirmation, les corrections prévues."""
    if not est_admin():
        print("Pour corriger, relance ton terminal en tant qu'administrateur, "
              "puis retape smartnetwork.")
        return
    for p in problems:
        print(f"\nProblème : {p['message']}")
        print(f"Commande : {p['fix']}")
        if not confirmer("Je l'applique ?"):
            continue
        r = subprocess.run(["powershell", "-NoProfile", "-Command", p["fix"]],
                           capture_output=True, text=True)
        statut = "réussi" if r.returncode == 0 else f"échec ({r.stderr.strip()[:150]})"
        journaliser(f"correction {p['interface']} : {p['fix']} -> {statut}")
        print("Résultat :", statut)


def _choisir_vmx():
    dossier = Path.home() / "Documents" / "Virtual Machines"
    trouvees = sorted(str(p) for p in dossier.glob("**/*.vmx"))
    if not trouvees:
        return input("Chemin du fichier .vmx de ta machine : ").strip().strip('"')
    for i, chemin in enumerate(trouvees, 1):
        print(f"  {i}. {chemin}")
    choix = input("Laquelle ? (numéro) ").strip()
    return trouvees[int(choix) - 1] if choix.isdigit() and 0 < int(choix) <= len(trouvees) else trouvees[0]


def demarrer_vm():
    """Démarre la VM et retourne son adresse IP, ou None."""
    if not Path(VMRUN).exists():
        print("VMware Workstation (vmrun) est introuvable à l'emplacement habituel.")
        return None
    vmx = _choisir_vmx()
    if not confirmer(f"Je démarre la machine virtuelle {Path(vmx).stem} ?"):
        return None
    subprocess.run([VMRUN, "-T", "ws", "start", vmx])
    journaliser(f"démarrage de la VM {vmx}")
    print("J'attends que la machine réponde (VMware Tools / open-vm-tools requis)...")
    r = subprocess.run([VMRUN, "-T", "ws", "getGuestIPAddress", vmx, "-wait"],
                       capture_output=True, text=True)
    ip = r.stdout.strip()
    if not ip or "Error" in ip:
        print("Je n'ai pas pu lire l'adresse IP de la machine.")
        return None
    print(f"La machine répond sur {ip}.")
    return ip


def _archive():
    chemin = Path(tempfile.gettempdir()) / "smartnetwork-src.tgz"
    with tarfile.open(chemin, "w:gz") as t:
        t.add(RACINE / "pyproject.toml", arcname="pyproject.toml")
        t.add(RACINE / "backend" / "agent", arcname="backend/agent",
              filter=lambda i: None if "__pycache__" in i.name else i)
    return chemin


def installer_agent_vm(ip):
    """Copie l'agent dans la VM puis l'y installe. ssh demande lui-même le mot
    de passe dans ce terminal : l'agent ne le voit ni ne le stocke."""
    utilisateur = input("Nom d'utilisateur de la VM : ").strip()
    if not confirmer(f"J'installe SmartNetwork AI sur {utilisateur}@{ip} "
                     "(copie + installation de Python). Je continue ?"):
        return
    cible = f"{utilisateur}@{ip}"
    print("Copie de l'agent... (saisis le mot de passe de la VM si on te le demande)")
    r = subprocess.run(["scp", "-o", "StrictHostKeyChecking=accept-new",
                        str(_archive()), f"{cible}:~/smartnetwork-src.tgz"])
    if r.returncode != 0:
        print("La copie a échoué (SSH actif dans la VM ? mot de passe correct ?).")
        return
    print("Installation... (le mot de passe peut être redemandé pour sudo)")
    r = subprocess.run(["ssh", "-t", cible, INSTALL_VM])
    journaliser(f"installation de l'agent sur {cible} -> code {r.returncode}")
    if r.returncode != 0:
        print("L'installation a échoué. Relis les messages ci-dessus.")
        return
    print("Installation terminée : dans la VM, tape simplement « smartnetwork ».")
    if confirmer("J'ouvre un terminal connecté à la VM ?"):
        subprocess.Popen(["cmd", "/c", "start", "cmd", "/k", f"ssh {cible}"])