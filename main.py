#!/usr/bin/env python3
"""Website-Securite-holes-checker — интерактивный поиск дыр и отчёт."""
import argparse
import curses
import queue
import threading
from urllib.parse import urlparse

import scanner
import report
import ui
from profiles import NMAP_PROFILES, MSF_MODULES

FORMATS = {"HTML (красивый отчёт)": "html", "JSON (для машин)": "json",
           "Markdown (для README)": "md"}


def normalize(target):
    target = target.strip()
    if "://" in target:
        target = urlparse(target).hostname or target
    return target.rstrip("/")


def worker(target, profiles, use_msf, result, log):
    try:
        for key in profiles:
            prof = NMAP_PROFILES[key]
            log(f"[профиль] {prof['title']}")
            scanner.run_nmap(target, prof["args"], result, log)
            if use_msf and prof["msf"]:
                scanner.run_msf(target, prof["msf"], result, log)
        if use_msf:
            log("[msf] дополнительные модули")
            scanner.run_msf(target, list(MSF_MODULES), result, log)
        log(f"[итог] находок: {len(result.findings)}")
    except Exception as exc:  # noqa: BLE001
        log(f"!! ошибка: {exc}")


def app(stdscr):
    ui.init(stdscr)
    tools = scanner.check_tools()
    target, selected, formats, use_msf = "", ["quick"], ["html"], False

    while True:
        opts = [
            f"Цель: {target or '— не задана —'}",
            f"Профили: {', '.join(NMAP_PROFILES[k]['title'] for k in selected)}",
            f"Форматы отчёта: {', '.join(formats).upper()}",
            f"Metasploit: {'вкл' if use_msf else 'выкл'}"
            + ("" if tools["msf"] else " (не установлен)"),
            "▶ ЗАПУСТИТЬ ПРОВЕРКУ",
            "Выход",
        ]
        footer = f"nmap: {'ok' if tools['nmap'] else 'НЕ НАЙДЕН'} · только для авторизованных целей"
        choice = ui.menu(stdscr, "Website-Securite-holes-checker",
                         opts, "Поиск дыр на сайте: nmap + metasploit", footer=footer)
        if choice is None or choice[0] == 5:
            return
        i = choice[0]

        if i == 0:
            val = ui.prompt(stdscr, "Цель", "Домен, IP или URL:",
                            target, "например: example.com")
            if val:
                target = normalize(val)
        elif i == 1:
            keys = list(NMAP_PROFILES)
            picked = ui.menu(stdscr, "Профили сканирования",
                             [NMAP_PROFILES[k]["title"] for k in keys],
                             "Пробел — отметить несколько", multi=True)
            if picked:
                selected = [keys[p] for p in picked]
        elif i == 2:
            keys = list(FORMATS)
            picked = ui.menu(stdscr, "Формат отчёта",
                             keys, multi=True, subtitle="Пробел — отметить")
            if picked:
                formats = [FORMATS[keys[p]] for p in picked]
        elif i == 3:
            use_msf = not use_msf and bool(tools["msf"])
        elif i == 4:
            if not target:
                continue
            result = scanner.ScanResult(target)
            q, done = queue.Queue(), threading.Event()

            def log(msg):
                q.put(msg)

            th = threading.Thread(target=lambda: (worker(target, selected, use_msf,
                                                         result, log), done.set()),
                                  daemon=True)
            th.start()
            ui.live_log(stdscr, f"Сканирование {target}", q, done)
            paths = report.write_report(result, "reports", formats)
            msg = " | ".join(paths)
            ui.menu(stdscr, "Отчёт готов", [f"Файлы: {msg}", "Нажмите Enter"],
                    f"Находок: {len(result.findings)}")


def cli():
    ap = argparse.ArgumentParser()
    ap.add_argument("-t", "--target", required=True)
    ap.add_argument("-p", "--profiles", default="quick")
    ap.add_argument("--msf", action="store_true")
    ap.add_argument("-f", "--formats", default="html,json,md")
    a = ap.parse_args()
    result = scanner.ScanResult(normalize(a.target))
    worker(result.target, a.profiles.split(","), a.msf, result, print)
    print("\n".join(report.write_report(result, "reports", a.formats.split(","))))


if __name__ == "__main__":
    try:
        curses.wrapper(app)
    except KeyboardInterrupt:
        pass
