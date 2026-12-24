# Wuthering Waves 3.8.15 — русификатор / русский перевод (WuWa RU)

![Wuthering Waves RU — русификатор Wuthering Waves 3.8.15 (WuWa русский перевод)](docs/assets/banner.svg)

[![Release](https://img.shields.io/github/v/release/IvoryDD-dev/wuthering-waves-ru-localizer?label=release&style=for-the-badge)](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/IvoryDD-dev/wuthering-waves-ru-localizer/total?style=for-the-badge)](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases)
[![Stars](https://img.shields.io/github/stars/IvoryDD-dev/wuthering-waves-ru-localizer?style=for-the-badge)](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/stargazers)
[![Game version](https://img.shields.io/badge/game%20version-3.8.15-blue?style=for-the-badge)](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/tag/v1.0.0)
[![Coverage](https://img.shields.io/badge/strings%20translated-218580-brightgreen?style=for-the-badge)](#что-внутри)
[![Platform](https://img.shields.io/badge/platform-Windows-lightgrey?style=for-the-badge)](#быстрый-старт)
[![License](https://img.shields.io/github/license/IvoryDD-dev/wuthering-waves-ru-localizer?style=for-the-badge)](LICENSE)
[![Site](https://img.shields.io/badge/site-ivorydd--dev.github.io-blue?style=for-the-badge)](https://ivorydd-dev.github.io/wuthering-waves-ru-localizer/)

**Скачать русификатор Wuthering Waves 3.8.15 (WuWa RU) для PC** — полный русский перевод текста Wuthering Waves (версия игры 3.8.15): 218 580 уникальных строк из 110 языковых баз — диалоги, квесты, предметы, меню, описания персонажей и загрузочные экраны. Установка одной кнопкой: открытый exe-установщик (`WuWa_RU_installer.exe`) или PowerShell (`start.bat`), откат одной командой. Версии привязаны к `manifest.json`, а не к жёстким именам файлов — новые обновления игры не ломают установщик.

**Wuthering Waves Russian localization / WuWa RU translation (PC, game 3.8.15)** — full Russian text mod with an open-source exe installer, one-click PowerShell installer and clean uninstall.

> Фанатский проект, не аффилирован с Kuro Games. Оригинальные файлы игры в репозиторий не входят.

## Скачать

- **[Релиз v1.0.0 (скачать)](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/tag/v1.0.0)** — готовый мод-пак `WuWa_RU_gpt-4.1-mini_3.8.15_P.pak`, словарь `wuwa_ru_dictionary_gpt-4.1-mini.csv`, скрипты установки `WuWa_RU_3.8.15_scripts.zip` и `SHA256SUMS.txt`.
- Прямая ссылка на пак: [`WuWa_RU_gpt-4.1-mini_3.8.15_P.pak`](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/download/v1.0.0/WuWa_RU_gpt-4.1-mini_3.8.15_P.pak).
- Страница проекта: [ivorydd-dev.github.io/wuthering-waves-ru-localizer](https://ivorydd-dev.github.io/wuthering-waves-ru-localizer/).

## Почему этот русификатор

- **Полный текст:** 218 580 / 218 580 уникальных строк, 295 422 строки в игре переведены на русский.
- **Открытый код:** exe-установщик собран из `installer/Program.cs` (C#, без зависимостей), скрипты — PowerShell, пак — только данные.
- **Установка одной кнопкой:** `start.bat` / exe сам находит игру, определяет её версию, проверяет, что она закрыта, скачивает нужный пак по `manifest.json` и сверяет SHA-256.
- **Чистый откат:** `uninstall.ps1` / `--uninstall` возвращает оригинальный английский текст.
- **Кириллица в UI:** в пак включены 2 шрифта (`H7GBKHeavy.ufont`, `LaguSansBold.ufont`).
- **Плейсхолдеры сохранены:** `{0}`, `{Male=...;Female=...}`, `<color>`, `{Cus:Ipt,...}` и теги не сломаны.

## Быстрый старт

Требования: Windows 10/11, установленная игра Wuthering Waves (PC, английский язык).

**Вариант 1 — exe-установщик (рекомендуется):**

1. Скачай `WuWa_RU_installer.exe` из Releases (или собери из `installer/build.ps1`).
2. Запусти: игра должна быть закрыта; права администратора запросятся сами.
3. Установщик сам найдёт игру, определит версию игры (например `4.0.0`), возьмёт из
   `manifest.json` нужный пак, скачает его, сверит SHA-256, уберёт прежние моды
   в `.disabled` и положит пак как `pakchunk0-WindowsNoEditor_10000_P.pak`.
4. Запусти игру — язык в настройках оставь **English**: русификатор подменяет английские строки.

Опции exe: `--paks-dir "D:\...\Client\Content\Paks"`, `--version 3.8.15`
(если версии игры ещё нет в манифесте), `--uninstall`, `--manifest <файл>`.

**Вариант 2 — PowerShell:**

1. Скачай `WuWa_RU_3.8.15_scripts.zip` из [релиза](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/tag/v1.0.0) и распакуй (или клонируй репозиторий — пак сам скачается по манифесту).
2. Двойной клик по `start.bat` (или из PowerShell: `powershell -ExecutionPolicy Bypass -File .\install.ps1`). Игра должна быть закрыта.
   Папка игры находится автоматически; если игра стоит в нестандартном месте — укажи путь:
   `-GamePaksDir "D:\Games\...\Client\Content\Paks"` (или переменную `WUWA_PAKS_DIR`).
3. Запусти игру.

Скрипт проверит, что игра не запущена, определит версию игры, возьмёт пак из `manifest.json`
(локального или с GitHub), сверит SHA-256, уберёт прежние моды в `.disabled` и скопирует пак
как `pakchunk0-WindowsNoEditor_10000_P.pak`.

## Откат (удаление перевода)

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
```

или `WuWa_RU_installer.exe --uninstall`.

Активный пак переименовывается в `.disabled`, игра возвращается к оригинальному английскому тексту.

## Структура репозитория

```
manifest.json          — единая таблица версий: для какой версии игры какой пак/словарь,
                         URL релиза, SHA-256, размер. Установщик и скрипты читают ЕГО,
                         поэтому жёстких имён файлов «на будущее» больше нет.
install.ps1            — установка из PowerShell (читает manifest.json)
uninstall.ps1          — откат
start.bat              — двойной клик = install.ps1
installer/
  Program.cs           — исходник exe-установщика (C#, без зависимостей)
  app.manifest         — манифест приложения (запрос прав администратора)
  build.ps1            — сборка exe через csc.exe (.NET Framework 4.x)
tools/
  common.py            — поиск игры, определение версии, manifest/dictionary
  extract_lang_db.py   — вытащить EN-базы lang_*.db из текущих паков игры
  patch_db.py          — применить словарь (en,ru) к копии баз
  build_pak.py         — упаковать дерево в UE-пак v12
  make_manifest.py     — добавить/обновить запись версии в manifest.json (для новых релизов)
docs/                  — лендинг проекта (GitHub Pages)
```

## Как работает установщик

1. Проверяет, что игра закрыта (иначе останавливается с ошибкой).
2. Ищет папку игры автоматически (стандартные пути, Steam-библиотеки) или берёт путь из `--paks-dir` / `-GamePaksDir` / переменной `WUWA_PAKS_DIR`.
3. Определяет версию игры: новейшая числовая папка в `Client/Saved/Resources` (например `4.0.0`), запасной вариант — `launcherDownloadConfig.json`.
4. Берёт из `manifest.json` (локального или с GitHub) запись для этой версии: имя пака, URL, SHA-256. Если версии в манифесте нет — сообщает об этом и ничего не ставит.
5. Скачивает пак из GitHub Releases, сверяет SHA-256.
6. Прежние моды (`pakchunk0-..._P.pak`, `WuWa_RU*.pak`, `Russian_*.pak`) переименовывает в `.disabled` — движок их игнорирует, удалить можно в любой момент.
7. Копирует пак как `pakchunk0-WindowsNoEditor_10000_P.pak` и сверяет SHA-256.
8. Оригинальные паки игры не изменяются: мод — отдельный файл поверх.

## Частые вопросы (FAQ)

**Установщик пишет «Game is running»** — полностью закрой игру (не сворачивай), затем запусти ещё раз.

**Не находит игру** — укажи путь сам: `WuWa_RU_installer.exe --paks-dir "D:\Games\...\Client\Content\Paks"` или `.\install.ps1 -GamePaksDir "D:\Games\...\Client\Content\Paks"` (папка, где лежат `pakchunk0-WindowsNoEditor.pak` и `.sig`).

**Версия игры новее, чем в манифесте** — установщик скажет «No pak in manifest for game version X» и не станет ставить старое. Нужна пересборка под новую версию (см. «Обновление после апдейта игры»); временно можно поставить конкретный пак: `--version 3.8.15` / `-Version 3.8.15`.

**Лаунчер переименовал пак в `.disabled`** — игра обновилась. Нужна пересборка под новую версию (см. «Обновление после апдейта игры»).

**Как проверить, что пак не подменён** — сравни хеш: `Get-FileHash .\WuWa_RU_gpt-4.1-mini_3.8.15_P.pak -Algorithm SHA256` и своего файла в папке Paks; контрольная сумма также в `manifest.json` (`pak_sha256`) и `SHA256SUMS.txt` релиза. В установщике проверка делается автоматически.

**Это безопасно?** Исходники exe открыты (`installer/Program.cs`), скрипты — `install.ps1`/`uninstall.ps1`, пак — только данные (SQLite-базы и шрифты) поверх оригинальных паков игры. Откат — `uninstall.ps1` или `--uninstall`.

**Есть ли русская озвучка?** Пока нет: в текущем паке только текст. Озвучка — отдельный будущий этап (см. «В планах»).

**Работает ли на Android?** Нет, этот установщик и пак сделаны для PC-версии Wuthering Waves.

**Почему часть строк осталась на английском?** Символы, числа и имена, где русский совпадает с английским, не меняются; перевод покрывает 218 580 / 218 580 уникальных текстовых строк.

## Что внутри

- 110 языковых баз (`lang_*.db`), 301 255 строк в игре, 295 422 изменено на русский (остальное — символы, числа и имена);
- 2 шрифта для кириллицы в UI (`H7GBKHeavy.ufont`, `LaguSansBold.ufont`);
- покрытие словаря: 218 580 / 218 580 уникальных строк, плейсхолдеры (`{0}`, `{Male=...;Female=...}`, `<color>`, `{Cus:Ipt,...}`) сохранены.

## Сборка из исходников

Нужны: оригинальные EN-базы игры (`lang_*.db` из `Client/Content/Aki/ConfigDB/en`),
словарь `wuwa_ru_dictionary_gpt-4.1-mini.csv` (из Releases) и Python 3.
Для извлечения баз из паков — пакет `wuwa_pak`.

```bash
python tools/extract_lang_db.py --out lang_db
python tools/patch_db.py --dict-csv wuwa_ru_dictionary_gpt-4.1-mini.csv --src-dir lang_db --out-dir patch_out
python tools/build_pak.py --root patch_out --out WuWa_RU_gpt-4.1-mini_3.8.15_P.pak
```

`extract_lang_db.py` тянет EN-базы из текущих паков игры, `patch_db.py` копирует базы и
заменяет колонку `Content` по ключу строки, `build_pak.py` пакует дерево в UE-пак версии 12
без сжатия и шифрования. Exe-установщик собирается так: `installer\build.ps1` (вызывает
`csc.exe` из .NET Framework 4.x → `dist\WuWa_RU_installer.exe`).

## Обновление после апдейта игры (новый релиз за 4 шага)

После выхода новой версии игры новая версия пака добавляется **добавлением записи**,
без правки скриптов/установщика:

1. Вытащить EN-базы: `python tools/extract_lang_db.py --out lang_db_<версия>`.
2. Сравнить набор строк со словарём: новые строки перевести, пополнить словарь `azure_final_ru_<версия>.csv`.
3. Собрать пак: `patch_db.py` → `build_pak.py` (имя — по версии игры, например `WuWa_RU_4.0.0_P.pak`).
4. Создать GitHub Release с тегом `v<...>`, залить пак, словарь и exe и добавить запись в манифест:

```bash
python tools/make_manifest.py --version 4.0.0 --tag v2.0.0 \
  --pak WuWa_RU_4.0.0_P.pak --dictionary azure_final_ru_400.csv --strings 231411
```

`make_manifest.py` сам посчитает SHA-256/размеры и запишет запись в `manifest.json`;
после пуша в `main` установщики новых скачиваний подхватят новую версию автоматически.

## В планах: русская озвучка

Следующий большой этап — полностью локализованная русская озвучка: голос каждого персонажа клонируется локальным Qwen TTS по оригинальному образцу (~30 секунд речи), реплики генерируются по-русски в реальном времени или заранее по строкам диалогов. Текстовый перевод нынешнего релиза — база для озвучки: русские строки уже готовы и размечены. Это отдельная задача на будущее, в текущий пак озвучка не входит.

## English

**Wuthering Waves Russian translation / WuWa RU localization for PC (game version 3.8.15).** Full Russian text mod: 218,580 unique strings across 110 language databases (295,422 in-game rows translated), Cyrillic UI fonts included. Open-source exe installer (`installer/Program.cs`) or one-click PowerShell installer (`start.bat`), clean uninstall (`uninstall.ps1`), SHA-256 verification, version-agnostic `manifest.json`. Looking for a *Wuthering Waves русский перевод / русификатор Wuthering Waves / WuWa RU patch*? Download the ready `.pak` from [Releases v1.0.0](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/tag/v1.0.0). No original game files are included. Not affiliated with Kuro Games.

## Дисклеймер

Фанатский проект, не аффилирован с Kuro Games. Используйте на свой риск: после обновлений игры мод может перестать работать или быть отключён лаунчером (переименование в `.disabled`). Оригинальные файлы игры в репозиторий не входят.
