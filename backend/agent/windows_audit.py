# backend/agent/windows_audit.py
import json
import subprocess

WINDOWS_PROMPT = """Tu es un expert en sécurité Windows. Voici l'état d'un poste
et une liste de problèmes détectés automatiquement.
Règles strictes :
- Pas de salutation.
- Explique uniquement les problèmes de la liste : le risque concret en une ou
  deux phrases.
- Les ports 135, 139 et 445 sont normaux sur Windows : ne les signale jamais.
- Ne propose jamais une commande dont tu n'es pas certain.
- À la fin, écris "Aucun autre problème certain."

État du système :
{config}

Problèmes détectés :
{problems}
"""

SCRIPT = r"""
$fw = Get-NetFirewallProfile | Select-Object Name, Enabled
$def = Get-MpComputerStatus -ErrorAction SilentlyContinue | Select-Object AntivirusEnabled, RealTimeProtectionEnabled, AntivirusSignatureAge
$uac = (Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\System' -ErrorAction SilentlyContinue).EnableLUA
$rdp = (Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\Terminal Server' -ErrorAction SilentlyContinue).fDenyTSConnections
$ports = Get-NetTCPConnection -State Listen -ErrorAction SilentlyContinue | Where-Object { $_.LocalAddress -in '0.0.0.0','::' } | Select-Object -ExpandProperty LocalPort -Unique
[pscustomobject]@{ firewall=@($fw); defender=$def; uac=$uac; rdp_denied=$rdp; ports=@($ports) } | ConvertTo-Json -Depth 4
"""

PORTS_RISQUES = {21: "FTP", 23: "Telnet"}


def _pb(severite, cible, message, fix, auto=True):
    return {"severity": severite, "interface": cible, "message": message,
            "fix": fix, "auto": auto}


def collecter():
    r = subprocess.run(
        ["powershell", "-NoProfile", "-Command",
         "[Console]::OutputEncoding=[Text.Encoding]::UTF8; " + SCRIPT],
        capture_output=True, text=True, encoding="utf-8", timeout=60)
    return json.loads(r.stdout)


def audit():
    """Retourne (état_en_texte, liste_de_problèmes). Ne modifie rien."""
    try:
        d = collecter()
    except Exception as e:
        return f"(lecture impossible : {e})", []

    problems = []
    for p in d.get("firewall") or []:
        if str(p.get("Enabled")).lower() in ("0", "false"):
            nom = p.get("Name")
            problems.append(_pb("error", f"pare-feu {nom}",
                f"Le pare-feu du profil {nom} est désactivé.",
                f"Set-NetFirewallProfile -Profile {nom} -Enabled True"))

    defender = d.get("defender")
    if not defender:
        problems.append(_pb("warning", "antivirus",
            "L'état de Microsoft Defender est illisible (autre antivirus ?).",
            "# vérifier l'antivirus dans Sécurité Windows", auto=False))
    else:
        if defender.get("RealTimeProtectionEnabled") is False:
            problems.append(_pb("error", "antivirus",
                "La protection en temps réel de Defender est désactivée.",
                "Set-MpPreference -DisableRealtimeMonitoring $false"))
        age = defender.get("AntivirusSignatureAge")
        if isinstance(age, int) and age > 7:
            problems.append(_pb("warning", "antivirus",
                f"Les signatures antivirus ont {age} jours.",
                "Update-MpSignature"))

    if d.get("uac") == 0:
        problems.append(_pb("error", "UAC",
            "Le contrôle de compte d'utilisateur (UAC) est désactivé.",
            "# activer l'UAC dans le Panneau de configuration, puis redémarrer",
            auto=False))

    if d.get("rdp_denied") == 0:
        problems.append(_pb("warning", "Bureau à distance",
            "Le Bureau à distance (RDP) est activé.",
            "Set-ItemProperty 'HKLM:\\SYSTEM\\CurrentControlSet\\Control\\Terminal Server' "
            "-Name fDenyTSConnections -Value 1"))

    for port in d.get("ports") or []:
        if port in PORTS_RISQUES:
            problems.append(_pb("error", f"port {port}",
                f"Le service {PORTS_RISQUES[port]} écoute sur toutes les interfaces.",
                f"# désactiver le service {PORTS_RISQUES[port]} ou bloquer le port {port}",
                auto=False))

    return json.dumps(d, indent=2, ensure_ascii=False), problems