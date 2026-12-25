# Wuthering Waves 4.0.0 — русификатор / русский перевод (WuWa RU)

![Wuthering Waves RU — русификатор Wuthering Waves 4.0.0 (WuWa русский перевод)](docs/assets/banner.svg)

[![Release](https://img.shields.io/github/v/release/IvoryDD-dev/wuthering-waves-ru-localizer?label=release&style=for-the-badge)](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/latest)
[![Downloads](https://img.shields.io/github/downloads/IvoryDD-dev/wuthering-waves-ru-localizer/total?style=for-the-badge)](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases)
[![Stars](https://img.shields.io/github/stars/IvoryDD-dev/wuthering-waves-ru-localizer?style=for-the-badge)](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/stargazers)
[![Game version](https://img.shields.io/badge/game%20version-4.0.0-blue?style=for-the-badge)](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/tag/v2.1.2)
[![Coverage](https://img.shields.io/badge/strings%20translated-232716-brightgreen?style=for-the-badge)](#что-внутри)
[![Platform](https://img.shields.io/badge/platform-Windows-lightgrey?style=for-the-badge)](#быстрый-старт)
[![License](https://img.shields.io/github/license/IvoryDD-dev/wuthering-waves-ru-localizer?style=for-the-badge)](LICENSE)
[![Site](https://img.shields.io/badge/site-ivorydd--dev.github.io-blue?style=for-the-badge)](https://ivorydd-dev.github.io/wuthering-waves-ru-localizer/)

**Скачать русификатор Wuthering Waves 4.0.0 (WuWa RU) для PC** — полный русский перевод текста Wuthering Waves (версия игры 4.0.0): 232 716 уникальных строк из 109 языковых баз — диалоги, квесты, предметы, меню, описания персонажей и загрузочные экраны. Установка одной кнопкой: открытый exe-установщик (`WuWa_RU_installer.exe`) или PowerShell (`start.bat`), откат одной командой. С версии v2.1.2 установщик также ставит **собственный обход проверки подписи пака** (`winmm.dll` + `wuwa_ru_sig.dll`), чтобы игра не падала с `Pak File Check Failed!` на неподписанном русском паке — без чужих DLL. Версии привязаны к `manifest.json`, а не к жёстким именам файлов — новые обновления игры не ломают установщик.

**Wuthering Waves Russian localization / WuWa RU translation (PC, game 4.0.0)** — full Russian text mod with an open-source exe installer, one-click PowerShell installer and clean uninstall.

> Фанатский проект, не аффилирован с Kuro Games. Оригинальные файлы игры в репозиторий не входят.

## Скачать

- **[Релиз v2.1.2 (скачать)](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/tag/v2.1.2)** — готовый мод-пак `WuWa_RU_4.0.0_P.pak`, словарь `wuwa_ru_dictionary_4.0.0.csv`, установщик `WuWa_RU_installer.exe`, скрипты установки `WuWa_RU_4.0.0_scripts.zip`, файлы обхода `winmm.dll` + `wuwa_ru_sig.dll` и `SHA256SUMS.txt`.
- Прямая ссылка на пак: [`WuWa_RU_4.0.0_P.pak`](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/download/v2.1.2/WuWa_RU_4.0.0_P.pak).
- Страница проекта: [ivorydd-dev.github.io/wuthering-waves-ru-localizer](https://ivorydd-dev.github.io/wuthering-waves-ru-localizer/).

## Почему этот русификатор

- **Полный текст:** 232 716 / 232 716 уникальных строк, 319 468 строк в игре переведены на русский (4.0.0, включая 14 136 новых строк).
- **Открытый код:** exe-установщик собран из `installer/Program.cs` (C#, без зависимостей), скрипты — PowerShell, пак — только данные, загрузчик (`loader/`) — открытый C++ с MinHook.
- **Обход проверки подписи:** движок проверяет подписи паков из `Content\Paks`; наш неподписанный pak без обхода даёт `Pak File Check Failed!` и выход из игры. Наш `winmm.dll` (прокси) грузит `wuwa_ru_sig.dll`, который ставит хук на `CreateFileW` и замораживает поток проверки, когда тот ищет `.sig` нашего пака; при закрытии окна игры watcher возобновляет этот поток, чтобы процесс завершался без зависания. Никаких чужих DLL не используется.
- **Установка одной кнопкой:** `start.bat` / exe сам находит игру, определяет её версию, проверяет, что она закрыта, скачивает нужный пак и файлы обхода по `manifest.json` и сверяет SHA-256.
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
   Затем скачает `winmm.dll` + `wuwa_ru_sig.dll`, сверит SHA-256 и положит их в
   `Client\Binaries\Win64` (прежние `winmm.dll`/`wuwa_ru_sig.dll`, если были, — в `.disabled`).
4. Запусти игру — язык в настройках оставь **English**: русификатор подменяет английские строки.

Опции exe: `--paks-dir "D:\...\Client\Content\Paks"`, `--version 4.0.0`
(если версии игры ещё нет в манифесте), `--uninstall`, `--manifest <файл>`.

**Вариант 2 — PowerShell:**

1. Скачай `WuWa_RU_4.0.0_scripts.zip` из [релиза](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/tag/v2.1.2) и распакуй (или клонируй репозиторий — пак сам скачается по манифесту).
2. Двойной клик по `start.bat` (или из PowerShell: `powershell -ExecutionPolicy Bypass -File .\install.ps1`). Игра должна быть закрыта.
   Папка игры находится автоматически; если игра стоит в нестандартном месте — укажи путь:
   `-GamePaksDir "D:\Games\...\Client\Content\Paks"` (или переменную `WUWA_PAKS_DIR`).
3. Запусти игру.

Скрипт проверит, что игра не запущена, определит версию игры, возьмёт пак и файлы обхода из `manifest.json`
(локального или с GitHub), сверит SHA-256, уберёт прежние моды в `.disabled`, скопирует пак
как `pakchunk0-WindowsNoEditor_10000_P.pak` и положит `winmm.dll` + `wuwa_ru_sig.dll` в `Client\Binaries\Win64`.

## Откат (удаление перевода)

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
```

или `WuWa_RU_installer.exe --uninstall`.

Активный пак переименовывается в `.disabled`, `winmm.dll` и `wuwa_ru_sig.dll` из `Client\Binaries\Win64`
тоже убираются в `.disabled` — игра возвращается к оригинальному английскому тексту.

## Структура репозитория

```
manifest.json          — единая таблица версий: для какой версии игры какой пак/словарь,
                         URL релиза, SHA-256, размер. Установщик и скрипты читают ЕГО,
                         поэтому жёстких имён файлов «на будущее» больше нет.
install.ps1            — установка из PowerShell (читает manifest.json)
uninstall.ps1          — откат
start.bat              — двойной клик = install.ps1
loader/                 — наш загрузчик и обход проверки подписи пака (C++ / MinHook, исходники)
  src/winmm_proxy.cpp  — прокси winmm.dll: экспортирует все функции настоящего winmm, грузит payload
  src/wuwa_ru_sig.cpp  — хук CreateFileW: замораживает поток проверки на `.sig` нашего пака
                         + watcher главного окна: при закрытии игры возобновляет поток (чистый выход)
  gen_proxy.py, gen/   — генератор экспортов/трамплинов из настоящего winmm.dll
  build.sh             — сборка DLL через MinGW-w64 (WSL Ubuntu)
  minhook/             — MinHook (BSD 2-Clause)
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
  build_new_rows.py    — найти строки в БД, которых нет в словаре, и собрать строки для перевода
  context_translate.py — сценный перевод по LocKit (маскировка тегов, глоссарий, валидация, параллельные воркеры)
  canonize.py          — механическая канонизация терминов по глоссарию (падежи, запрещённые варианты)
  canon_edit.py        — точечная LLM-правка оставшихся терминов
docs/                  — лендинг проекта (GitHub Pages)
docs/lockit/           — глоссарий (glossary.tsv), стайлгайд и заметки по персонажам для перевода
```

## Как работает установщик

1. Проверяет, что игра закрыта (иначе останавливается с ошибкой).
2. Ищет папку игры автоматически (стандартные пути, Steam-библиотеки) или берёт путь из `--paks-dir` / `-GamePaksDir` / переменной `WUWA_PAKS_DIR`.
3. Определяет версию игры: новейшая числовая папка в `Client/Saved/Resources` (например `4.0.0`), запасной вариант — `launcherDownloadConfig.json`.
4. Берёт из `manifest.json` (локального или с GitHub) запись для этой версии: имя пака, URL, SHA-256. Если версии в манифесте нет — сообщает об этом и ничего не ставит.
5. Скачивает пак из GitHub Releases, сверяет SHA-256.
6. Прежние моды (`pakchunk0-..._P.pak`, `WuWa_RU*.pak`, `Russian_*.pak`) переименовывает в `.disabled` — движок их игнорирует, удалить можно в любой момент.
7. Копирует пак как `pakchunk0-WindowsNoEditor_10000_P.pak` и сверяет SHA-256.
8. Если в записи манифеста есть `loader`, скачивает `winmm.dll` и `wuwa_ru_sig.dll` (или берёт их рядом со скриптом), сверяет SHA-256, копирует в `Client\Binaries\Win64`, а прежние файлы с теми же именами убирает в `.disabled`.
9. Оригинальные паки игры не изменяются: мод — отдельный файл поверх. Обход нужен только потому, что `PakFileVerifyWorker` проверяет подписи всех паков в `Content\Paks` (паки в `Saved\Resources` он не проверяет).

## Частые вопросы (FAQ)

**Установщик пишет «Game is running»** — полностью закрой игру (не сворачивай), затем запусти ещё раз.

**Не находит игру** — укажи путь сам: `WuWa_RU_installer.exe --paks-dir "D:\Games\...\Client\Content\Paks"` или `.\install.ps1 -GamePaksDir "D:\Games\...\Client\Content\Paks"` (папка, где лежат `pakchunk0-WindowsNoEditor.pak` и `.sig`).

**Версия игры новее, чем в манифесте** — установщик скажет «No pak in manifest for game version X» и не станет ставить старое. Нужна пересборка под новую версию (см. «Обновление после апдейта игры»); временно можно поставить конкретный пак: `--version 4.0.0` / `-Version 4.0.0`.

**Лаунчер переименовал пак в `.disabled`** — игра обновилась. Нужна пересборка под новую версию (см. «Обновление после апдейта игры»).

**Как проверить, что пак не подменён** — сравни хеш: `Get-FileHash .\WuWa_RU_4.0.0_P.pak -Algorithm SHA256` и своего файла в папке Paks; контрольная сумма также в `manifest.json` (`pak_sha256`) и `SHA256SUMS.txt` релиза. В установщике проверка делается автоматически.

**Это безопасно?** Исходники exe открыты (`installer/Program.cs`), скрипты — `install.ps1`/`uninstall.ps1`, пак — только данные (SQLite-базы и шрифты) поверх оригинальных паков игры. Загрузчик (`loader/`) — открытый C++: прокси `winmm.dll` и `wuwa_ru_sig.dll` с хуком `CreateFileW`, исходники в репозитории. Откат — `uninstall.ps1` или `--uninstall`: пак и обе DLL убираются в `.disabled`, оригинальные файлы игры не тронуты. Антивирус может насторожиться на хуки/подмену `winmm.dll` — это ожидаемо для такого обхода; DLL можно собрать самому из `loader/build.sh`.

**Почему не использовать чужой обход?** Раньше вьетнамский `winmm.dll`/`wuwa_sig_rs.dll` перестали работать на 4.0.0 (хук ставился по паттерну старой версии игры и не срабатывал). Наш обход не зависит от внутренних паттернов игры: он перехватывает системный `CreateFileW` и работает, пока игра ищет `.sig` нашего пака.

**Есть ли русская озвучка?** Пока нет: в текущем паке только текст. Озвучка — отдельный будущий этап (см. «В планах»).

**Работает ли на Android?** Нет, этот установщик и пак сделаны для PC-версии Wuthering Waves.

**Почему часть строк осталась на английском?** Символы, числа и имена, где русский совпадает с английским, не меняются; перевод покрывает 232 716 / 232 716 уникальных текстовых строк.

## Что внутри

- 109 языковых баз (`lang_*.db`), 401 788 строк в игре, 319 468 изменено на русский (остальное — пустые строки, символы, числа и японские/корейские названия песен);
- 2 шрифта для кириллицы в UI (`H7GBKHeavy.ufont`, `LaguSansBold.ufont`);
- покрытие словаря: 232 716 / 232 716 уникальных строк (218 580 из 3.8.15 после канонизации терминов + 14 136 новых 4.0.0, переведённых gpt-oss-120b по LocKit), плейсхолдеры (`{0}`, `{Male=...;Female=...}`, `<color>`, `{Cus:Ipt,...}`) сохранены.

## Сборка из исходников

Нужны: оригинальные EN-базы игры (`lang_*.db` из `Client/Content/Aki/ConfigDB/en`),
словарь `wuwa_ru_dictionary_4.0.0.csv` (из Releases) и Python 3.
Для извлечения баз из паков — пакет `wuwa_pak`.

```bash
python tools/extract_lang_db.py --out lang_db
python tools/patch_db.py --dict-csv wuwa_ru_dictionary_4.0.0.csv --src-dir lang_db --out-dir patch_out
python tools/build_pak.py --root patch_out --out WuWa_RU_4.0.0_P.pak
```

`extract_lang_db.py` тянет EN-базы из текущих паков игры, `patch_db.py` копирует базы и
заменяет колонку `Content` по ключу строки, `build_pak.py` пакует дерево в UE-пак версии 12
без сжатия и шифрования. Exe-установщик собирается так: `installer\build.ps1` (вызывает
`csc.exe` из .NET Framework 4.x → `dist\WuWa_RU_installer.exe`).
Загрузчик собирается в WSL Ubuntu: `bash loader/build.sh` (MinGW-w64, нужны `g++-mingw-w64-x86-64` и `gcc-mingw-w64-x86-64`; см. `loader/README.md`).

## Обновление после апдейта игры (новый релиз за 4 шага)

После выхода новой версии игры новая версия пака добавляется **добавлением записи**,
без правки скриптов/установщика:

1. Вытащить EN-базы: `python tools/extract_lang_db.py --out lang_db_<версия>`.
2. Сравнить набор строк со словарём: новые строки перевести, пополнить словарь `azure_final_ru_<версия>.csv`.
3. Собрать пак: `patch_db.py` → `build_pak.py` (имя — по версии игры, например `WuWa_RU_4.0.0_P.pak`).
4. Создать GitHub Release с тегом `v<...>`, залить пак, словарь и exe и добавить запись в манифест:

```bash
python tools/make_manifest.py --version 4.0.0 --tag v2.1.2 \
  --pak WuWa_RU_4.0.0_P.pak --dictionary wuwa_ru_dictionary_4.0.0.csv --strings 232716 \
  --loader-winmm winmm.dll --loader-sig wuwa_ru_sig.dll
```

`make_manifest.py` сам посчитает SHA-256/размеры и запишет запись в `manifest.json`;
после пуша в `main` установщики новых скачиваний подхватят новую версию автоматически.

## В планах: русская озвучка

Следующий большой этап — полностью локализованная русская озвучка: голос каждого персонажа клонируется локальным Qwen TTS по оригинальному образцу (~30 секунд речи), реплики генерируются по-русски в реальном времени или заранее по строкам диалогов. Текстовый перевод нынешнего релиза — база для озвучки: русские строки уже готовы и размечены. Это отдельная задача на будущее, в текущий пак озвучка не входит.

## English

**Wuthering Waves Russian translation / WuWa RU localization for PC (game version 4.0.0).** Full Russian text mod: 232,716 unique strings across 109 language databases (319,468 in-game rows translated, including 14,136 new 4.0.0 strings), Cyrillic UI fonts included. Open-source exe installer (`installer/Program.cs`) or one-click PowerShell installer (`start.bat`), clean uninstall (`uninstall.ps1`), SHA-256 verification, version-agnostic `manifest.json`. Since v2.1.2 it also installs our own pak signature-check bypass (`winmm.dll` proxy + `wuwa_ru_sig.dll`, MinHook on `CreateFileW`, open C++ source in `loader/`), so the unsigned Russian pak no longer triggers `Pak File Check Failed!`. Looking for a *Wuthering Waves русский перевод / русификатор Wuthering Waves / WuWa RU patch*? Download the ready `.pak` from [Releases v2.1.2](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/tag/v2.1.2). No original game files are included. Not affiliated with Kuro Games.

## Дисклеймер

Фанатский проект, не аффилирован с Kuro Games. Используйте на свой риск: после обновлений игры мод может перестать работать или быть отключён лаунчером (переименование в `.disabled`). Оригинальные файлы игры в репозиторий не входят.
