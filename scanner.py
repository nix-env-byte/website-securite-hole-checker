"""Обёртки над nmap и msfconsole + разбор результатов в Finding."""
import os
import re
import shutil
import subprocess
import tempfile
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime

RISKY_PORTS = {
    "21": ("ftp", "medium"), "23": ("telnet", "medium"),
    "445": ("smb", "medium"), "3389": ("rdp", "medium"),
    "3306": ("mysql", "medium"), "5432": ("postgres", "medium"),
    "27017": ("mongodb", "medium"), "6379": ("redis", "high"),
}

SEVERITY_ORDER = {"critical": 0, "high": 1, "medium": 2, "low": 3, "info": 4}


@dataclass
class Finding:
    host: str
    port: str
    service: str
    severity: str
    title: str
    detail: str
    source: str


@dataclass
class ScanResult:
    target: str
    started: str = field(default_factory=lambda: datetime.now().isoformat(timespec="seconds"))
    finished: str = ""
    findings: list = field(default_factory=list)
    commands: list = field(default_factory=list)

    def add(self, finding):
        self.findings.append(finding)

    def sorted_findings(self):
        return sorted(self.findings, key=lambda f: SEVERITY_ORDER[f.severity])

    def counts(self):
        c = {k: 0 for k in SEVERITY_ORDER}
        for f in self.findings:
            c[f.severity] += 1
        return c


def classify(script_id, output):
    o = output.lower()
    if "vulnerable" in o:
        if any(k in o for k in ("remote code execution", "rce", "default credential",
                                "anonymous", "heartbleed")):
            return "critical", "Подтверждённая уязвимость"
        return "high", "Возможная уязвимость (скрипт nmap)"
    if "cve-" in o:
        return "high", "Упоминание CVE"
    if any(k in o for k in ("weak", "expired", "self-signed", "sslv3", "tlsv1.0", "tlsv1.1")):
        return "medium", "Слабая конфигурация TLS"
    if any(k in o for k in ("missing", "absent", "not set")) and "header" in script_id:
        return "low", "Отсутствуют security-заголовки"
    if "put" in o and script_id == "http-methods":
        return "medium", "Разрешён метод PUT"
    return "low", f"Результат скрипта {script_id}"


def check_tools():
    return {"nmap": shutil.which("nmap"), "msf": shutil.which("msfconsole")}


def _run(cmd, log, timeout=3600):
    log("$ " + " ".join(cmd))
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    except subprocess.TimeoutExpired:
        log("!! таймаут команды")
        return "", "timeout"
    for line in (p.stdout + p.stderr).splitlines()[:60]:
        if line.strip():
            log("  " + line[:200])
    return p.stdout, p.stderr


def run_nmap(target, args, result, log):
    if not shutil.which("nmap"):
        log("!! nmap не найден в PATH — пропуск")
        return
    fd, xml_path = tempfile.mkstemp(suffix=".xml")
    os.close(fd)
    cmd = ["nmap"] + args + ["-oX", xml_path, target]
    result.commands.append(" ".join(cmd))
    _run(cmd, log)
    try:
        parse_nmap_xml(xml_path, result)
    finally:
        os.unlink(xml_path)


def parse_nmap_xml(path, result):
    try:
        root = ET.parse(path).getroot()
    except ET.ParseError:
        return
    for host in root.findall("host"):
        addr = host.find("address")
        ip = addr.get("addr") if addr is not None else result.target
        for port in host.findall(".//port"):
            state = port.find("state")
            if state is None or state.get("state") != "open":
                continue
            pid = port.get("portid")
            svc = port.find("service")
            name = svc.get("name", "unknown") if svc is not None else "unknown"
            version = " ".join(filter(None, [
                svc.get("product") if svc is not None else "",
                svc.get("version") if svc is not None else "",
            ]))
            sev = RISKY_PORTS.get(pid, (name, "info"))[1]
            result.add(Finding(ip, pid, name, sev,
                               f"Открыт порт {pid}/{name}",
                               version or "сервис без баннера", "nmap"))
            for script in port.findall("script"):
                out = script.get("output", "")
                if not out:
                    continue
                sev2, title = classify(script.get("id", ""), out)
                result.add(Finding(ip, pid, name, sev2, title,
                                   out[:1500], "nmap:" + script.get("id", "")))


def run_msf(target, modules, result, log):
    if not shutil.which("msfconsole"):
        log("!! msfconsole не найден — пропуск Metasploit")
        return
    if not modules:
        return
    spool = tempfile.mktemp(suffix=".msf.log")
    rc = tempfile.mktemp(suffix=".rc")
    with open(rc, "w") as f:
        f.write(f"spool {spool}\n")
        for mod in modules:
            f.write(f"use {mod}\nset RHOSTS {target}\nset THREADS 10\nrun\n")
        f.write("spool off\nexit -y\n")
    cmd = ["msfconsole", "-q", "-n", "-r", rc]
    result.commands.append(" ".join(cmd))
    _run(cmd, log, timeout=1800)
    if os.path.exists(spool):
        with open(spool, errors="ignore") as f:
            for line in f:
                low = line.lower()
                if "[+]" not in line and "vulnerable" not in low:
                    continue
                sev = "high" if "vulnerable" in low else "info"
                result.add(Finding(target, "-", "msf", sev,
                                   "Metasploit: обнаружение",
                                   line.strip()[:500], "metasploit"))
        os.unlink(spool)
    os.unlink(rc)
