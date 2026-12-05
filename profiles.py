"""Наборы аргументов nmap и модулей Metasploit."""

NMAP_PROFILES = {
    "quick": {
        "title": "Быстрая проверка (топ-100 портов + версии)",
        "args": ["-T4", "-Pn", "--top-ports", "100", "-sV", "--open"],
        "msf": ["auxiliary/scanner/http/http_version",
                "auxiliary/scanner/http/robots_txt"],
    },
    "web": {
        "title": "Веб-сервисы: заголовки, методы, каталоги, TLS",
        "args": ["-T4", "-Pn", "-p", "80,443,8000,8080,8443,8888",
                 "-sV", "--script",
                 "http-enum,http-headers,http-methods,http-title,ssl-enum-ciphers,http-security-headers",
                 "--open"],
        "msf": ["auxiliary/scanner/http/options",
                "auxiliary/scanner/http/robots_txt"],
    },
    "full": {
        "title": "Все TCP-порты (1-65535) + версии",
        "args": ["-T4", "-Pn", "-p-", "-sV", "--open", "--script-timeout", "120"],
        "msf": [],
    },
    "vuln": {
        "title": "Скрипты уязвимостей (nmap --script vuln) — медленно",
        "args": ["-T4", "-Pn", "-sV", "--script", "vuln", "--open",
                 "--script-timeout", "300"],
        "msf": [],
    },
    "udp": {
        "title": "UDP топ-50 (нужен root)",
        "args": ["-sU", "-Pn", "--top-ports", "50", "--open"],
        "msf": [],
    },
}

MSF_MODULES = {
    "auxiliary/scanner/http/http_version": [],
    "auxiliary/scanner/http/options": [],
    "auxiliary/scanner/http/robots_txt": [],
    "auxiliary/scanner/http/ssl": [],
    "auxiliary/scanner/ssl/openssl_heartbleed": [],
    "auxiliary/scanner/ssh/ssh_version": [],
    "auxiliary/scanner/ftp/anonymous": [],
    "auxiliary/scanner/smb/smb_version": [],
}
