"""Мини-фреймворк TUI: заголовок, меню, ввод строки, живой лог."""
import curses
import queue
import time


def init(stdscr):
    curses.curs_set(0)
    stdscr.keypad(True)
    curses.start_color()
    curses.use_default_colors()
    curses.init_pair(1, curses.COLOR_CYAN, -1)
    curses.init_pair(2, curses.COLOR_GREEN, -1)
    curses.init_pair(3, curses.COLOR_YELLOW, -1)


def header(stdscr, title, subtitle=""):
    h, w = stdscr.getmaxyx()
    stdscr.attron(curses.color_pair(1) | curses.A_BOLD)
    stdscr.addnstr(0, 0, title[: w - 1].ljust(w - 1), w - 1)
    stdscr.attroff(curses.color_pair(1) | curses.A_BOLD)
    if subtitle:
        stdscr.addnstr(1, 0, subtitle, w - 1)
    stdscr.addnstr(2, 0, "─" * (w - 1), w - 1)


def menu(stdscr, title, items, subtitle="", multi=False, footer=""):
    """Возвращает список выбранных индексов или None (Esc)."""
    idx, chosen = 0, set()
    while True:
        stdscr.erase()
        header(stdscr, title, subtitle)
        h, w = stdscr.getmaxyx()
        for i, item in enumerate(items):
            if i >= h - 6:
                break
            mark = "[x]" if i in chosen else "[ ]" if multi else ">"
            attr = curses.A_REVERSE if i == idx else curses.A_NORMAL
            line = f" {mark} {item}"
            stdscr.addnstr(4 + i, 2, line, w - 4, attr)
        help_line = "↑/↓ — навигация · Enter — выбрать · Esc — назад"
        if multi:
            help_line += " · Пробел — отметить"
        stdscr.addnstr(h - 3, 2, help_line, w - 3, curses.color_pair(3))
        if footer:
            stdscr.addnstr(h - 2, 2, footer, w - 3)
        stdscr.refresh()

        key = stdscr.getch()
        if key in (curses.KEY_UP, ord("k")):
            idx = (idx - 1) % len(items)
        elif key in (curses.KEY_DOWN, ord("j")):
            idx = (idx + 1) % len(items)
        elif key == ord(" ") and multi:
            chosen.symmetric_difference_update({idx})
        elif key in (curses.KEY_ENTER, 10, 13):
            if multi:
                if not chosen:
                    chosen.add(idx)
                return sorted(chosen)
            return [idx]
        elif key == 27:
            return None


def prompt(stdscr, title, label, default="", hint=""):
    curses.curs_set(1)
    buf = list(default)
    while True:
        stdscr.erase()
        header(stdscr, title, hint)
        stdscr.addnstr(4, 2, label, curses.COLS - 4)
        stdscr.addnstr(6, 2, "".join(buf), curses.COLS - 4, curses.A_UNDERLINE)
        stdscr.move(6, min(2 + len(buf), curses.COLS - 3))
        stdscr.refresh()
        try:
            ch = stdscr.get_wch()
        except curses.error:
            continue
        if ch in ("\n", "\r"):
            break
        if ch == "\x1b":
            curses.curs_set(0)
            return None
        if ch in ("\x7f", "\b", "\x08"):
            if buf:
                buf.pop()
        elif isinstance(ch, str) and ch.isprintable():
            buf.append(ch)
    curses.curs_set(0)
    return "".join(buf).strip()


def live_log(stdscr, title, log_queue, done):
    """Крутит лог из очереди, пока работает поток-сканер."""
    lines = []
    stdscr.nodelay(True)
    while not done.is_set() or not log_queue.empty():
        while True:
            try:
                lines.append(log_queue.get_nowait())
            except queue.Empty:
                break
        h, w = stdscr.getmaxyx()
        stdscr.erase()
        header(stdscr, title)
        for i, line in enumerate(lines[-(h - 6):]):
            stdscr.addnstr(3 + i, 2, line, w - 3)
        stdscr.addnstr(h - 2, 2, "Идёт сканирование…", w - 3,
                       curses.color_pair(3))
        stdscr.refresh()
        stdscr.getch()
        time.sleep(0.05)
    stdscr.nodelay(False)
    h, w = stdscr.getmaxyx()
    stdscr.addnstr(h - 2, 2, "Готово. Нажмите любую клавишу.", w - 3,
                   curses.color_pair(2))
    stdscr.refresh()
    stdscr.getch()
    return lines
