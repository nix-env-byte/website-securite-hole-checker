# Установка

## 1. Подготовьте Python

Установите Python 3.9 или новее и проверьте версию:

```bash
python3 --version
```

Python-зависимостей в `requirements.txt` нет. Виртуальное окружение можно создать для изоляции запуска:

```bash
cd website-securite-holes-checker
python3 -m venv .venv
source .venv/bin/activate
```

## 2. Установите Nmap

Nmap нужен для всех профилей. Установите его средствами своей ОС и проверьте, что команда доступна:

```bash
nmap --version
```

Примеры команд для распространённых систем:

```bash
# Debian или Ubuntu
sudo apt install nmap

# Fedora
sudo dnf install nmap

# Arch Linux
sudo pacman -S nmap

# macOS с Homebrew
brew install nmap
```

## 3. Необязательно: установите Metasploit Framework

Metasploit нужен только для дополнительного переключателя в интерфейсе. После установки убедитесь, что `msfconsole` доступна через `PATH`:

```bash
msfconsole --version
```

Если команды нет, приложение продолжит работать с Nmap, а пункты Metasploit будут пропущены.

## 4. Запустите интерфейс

Из каталога проекта выполните:

```bash
python3 main.py
```

Интерфейс использует `curses`; запускайте его в обычном интерактивном терминале. На Windows стандартный Python не предоставляет Unix-модуль `curses`, поэтому текущий интерфейс рассчитан на Linux и macOS.

## 5. Проверьте состав проекта

Основные файлы:

- `main.py` — точка запуска и логика меню;
- `profiles.py` — наборы аргументов Nmap и модули Metasploit;
- `scanner.py` — запуск внешних инструментов и разбор XML Nmap;
- `report.py` — формирование HTML, JSON и Markdown;
- `ui.py` — консольный интерфейс;
- `requirements.txt` — список Python-зависимостей, сейчас пустой.

Отчёты создаются автоматически в `reports/` после завершения сканирования.
