 # backend/agent/analyzer.py
import re


def expand_vlans(spec):
    """Transforme '10,20,30-32' en {10, 20, 30, 31, 32}."""
    result = set()
    for part in spec.split(","):
        part = part.strip()
        if "-" in part:
            debut, fin = part.split("-")
            result.update(range(int(debut), int(fin) + 1))
        elif part:
            result.add(int(part))
    return result


def parse_interfaces(config):
    """Retourne {nom_interface: [lignes de configuration]}."""
    interfaces, current = {}, None
    for line in config.splitlines():
        if line.startswith("interface "):
            current = line.split(None, 1)[1].strip()
            interfaces[current] = []
        elif line.startswith(" ") and current:
            interfaces[current].append(line.strip())
        else:
            current = None
    return interfaces


def analyze(config):
    """Retourne une liste de problèmes détectés."""
    problems = []
    interfaces = parse_interfaces(config)
    declared = {int(v) for v in re.findall(r"^vlan (\d+)", config, re.M)}
    used = set()

    for name, lines in interfaces.items():
        if "shutdown" in lines:
            problems.append({
                "severity": "warning",
                "interface": name,
                "message": "Interface désactivée (shutdown).",
                "fix": f"interface {name}\n no shutdown",
            })
        for line in lines:
            m = re.match(r"switchport access vlan (\d+)", line)
            if m:
                vlan = int(m.group(1))
                used.add(vlan)
                if vlan not in declared:
                    problems.append({
                        "severity": "error",
                        "interface": name,
                        "message": f"Le VLAN {vlan} est utilisé mais n'est pas déclaré.",
                        "fix": f"vlan {vlan}",
                    })

    for name, lines in interfaces.items():
        for line in lines:
            m = re.match(r"switchport trunk allowed vlan (?!add)(.+)", line)
            if m:
                missing = used - expand_vlans(m.group(1))
                if missing:
                    liste = ",".join(str(v) for v in sorted(missing))
                    problems.append({
                        "severity": "error",
                        "interface": name,
                        "message": f"Le trunk n'autorise pas les VLAN {liste}.",
                        "fix": f"interface {name}\n switchport trunk allowed vlan add {liste}",
                    })
    return problems