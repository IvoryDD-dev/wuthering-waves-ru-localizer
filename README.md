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

**Скачать русификатор Wuthering Waves 3.8.15 (WuWa RU) для PC** — полный русский перевод текста Wuthering Waves (версия игры 3.8.15): 218 580 уникальных строк из 110 языковых баз — диалоги, квесты, предметы, меню, описания персонажей и загрузочные экраны. Установка одной кнопкой (`start.bat`), без `.exe`, откат одной командой.

**Wuthering Waves Russian localization / WuWa RU translation (PC, game 3.8.15)** — full Russian text mod with one-click PowerShell installer and clean uninstall.

> Фанатский проект, не аффилирован с Kuro Games. Оригинальные файлы игры в репозиторий не входят.

## Скачать

- **[Релиз v1.0.0 (скачать)](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/tag/v1.0.0)** — готовый мод-пак `WuWa_RU_gpt-4.1-mini_3.8.15_P.pak`, словарь `wuwa_ru_dictionary_gpt-4.1-mini.csv`, скрипты установки `WuWa_RU_3.8.15_scripts.zip` и `SHA256SUMS.txt`.
- Прямая ссылка на пак: [`WuWa_RU_gpt-4.1-mini_3.8.15_P.pak`](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/download/v1.0.0/WuWa_RU_gpt-4.1-mini_3.8.15_P.pak).
- Страница проекта: [ivorydd-dev.github.io/wuthering-waves-ru-localizer](https://ivorydd-dev.github.io/wuthering-waves-ru-localizer/).

## Почему этот русификатор

- **Полный текст:** 218 580 / 218 580 уникальных строк, 295 422 строки в игре переведены на русский.
- **Без `.exe`:** только открытые PowerShell-скрипты и `.pak`-мод; оригинальные паки игры не изменяются.
- **Установка одной кнопкой:** `start.bat` сам находит игру, проверяет, что она закрыта, скачивает пак при необходимости, копирует его и сверяет SHA-256.
- **Чистый откат:** `uninstall.ps1` возвращает оригинальный английский текст.
- **Кириллица в UI:** в пак включены 2 шрифта (`H7GBKHeavy.ufont`, `LaguSansBold.ufont`).
- **Плейсхолдеры сохранены:** `{0}`, `{Male=...;Female=...}`, `<color>`, `{Cus:Ipt,...}` и теги не сломаны.

## Быстрый старт

Требования: Windows 10/11, установленная игра Wuthering Waves (PC, английский язык), PowerShell.

1. Скачай `WuWa_RU_3.8.15_scripts.zip` из [релиза](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/tag/v1.0.0) и распакуй (или клонируй репозиторий — пак сам скачается из релиза).
2. Двойной клик по `start.bat` (или из PowerShell: `powershell -ExecutionPolicy Bypass -File .\install.ps1`). Игра должна быть закрыта.
   Папка игры находится автоматически; если игра стоит в нестандартном месте — укажи путь:
   `-GamePaksDir "D:\Games\...\Client\Content\Paks"` (или переменную `WUWA_PAKS_DIR`).
3. Запусти игру — язык в настройках оставь **English**: русификатор подменяет английские строки.

Скрипт проверит, что игра не запущена, уберёт прежние моды в `.disabled`, скопирует пак как `pakchunk0-WindowsNoEditor_10000_P.pak` и сверит SHA-256.

## Откат (удаление перевода)

```powershell
powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
```

Активный пак переименовывается в `.disabled`, игра возвращается к оригинальному английскому тексту.

## Частые вопросы (FAQ)

**Установщик пишет «Game is running»** — полностью закрой игру (не сворачивай), затем запусти `start.bat` ещё раз.

**Не находит игру** — укажи путь сам: `.\install.ps1 -GamePaksDir "D:\Games\...\Client\Content\Paks"` (папка, где лежат `pakchunk0-WindowsNoEditor.pak` и `.sig`).

**Лаунчер переименовал пак в `.disabled`** — игра обновилась. Нужна пересборка под новую версию (см. «Обновление после апдейта игры»).

**Как проверить, что пак не подменён** — сравни хеш: `Get-FileHash .\WuWa_RU_gpt-4.1-mini_3.8.15_P.pak -Algorithm SHA256` и своего файла в папке Paks. В установщике проверка делается автоматически; контрольные суммы также лежат в `SHA256SUMS.txt` релиза.

**Это безопасно?** Никаких `.exe`: только открытые PowerShell-скрипты (`install.ps1`/`uninstall.ps1` — прочитай их перед запуском), Python-инструменты сборки и `.pak`-файл. Откат — `uninstall.ps1`.

**Есть ли русская озвучка?** Пока нет: в текущем паке только текст. Озвучка — отдельный будущий этап (см. «В планах»).

**Работает ли на Android?** Нет, этот установщик и пак сделаны для PC-версии Wuthering Waves.

**Почему часть строк осталась на английском?** Символы, числа и имена, где русский совпадает с английским, не меняются; перевод покрывает 218 580 / 218 580 уникальных текстовых строк.

## Что внутри

- 110 языковых баз (`lang_*.db`), 301 255 строк в игре, 295 422 изменено на русский (остальное — символы, числа и имена);
- 2 шрифта для кириллицы в UI (`H7GBKHeavy.ufont`, `LaguSansBold.ufont`);
- покрытие словаря: 218 580 / 218 580 уникальных строк, плейсхолдеры (`{0}`, `{Male=...;Female=...}`, `<color>`, `{Cus:Ipt,...}`) сохранены.

## Как работает установщик

1. Проверяет, что игра закрыта (иначе останавливается с ошибкой).
2. Ищет папку игры автоматически (стандартные пути, Steam-библиотеки) или берёт путь из `-GamePaksDir` / переменной `WUWA_PAKS_DIR`.
3. Если пака рядом с `start.bat` нет — скачивает его из последнего релиза.
4. Прежние моды (`pakchunk0-..._10000_P.pak`, `Russian_*.pak`) переименовывает в `.disabled` — движок их игнорирует, удалить можно в любой момент.
5. Копирует пак как `pakchunk0-WindowsNoEditor_10000_P.pak` и сверяет SHA-256.
6. Оригинальные паки игры не изменяются: мод — отдельный файл поверх.

## Сборка из исходников

Нужны: оригинальные EN-базы игры (`lang_*.db` из `Client/Content/Aki/ConfigDB/en`), словарь `wuwa_ru_dictionary_gpt-4.1-mini.csv` (из Releases) и Python 3.

```bash
python tools/patch_db.py --dict-csv wuwa_ru_dictionary_gpt-4.1-mini.csv --src-dir <папка с lang_*.db> --out-dir patch_out
python tools/build_pak.py --root patch_out --out WuWa_RU_gpt-4.1-mini_3.8.15_P.pak
```

`patch_db.py` копирует базы и заменяет колонку `Content` по ключу строки, `build_pak.py` пакует дерево в UE-пак версии 12 без сжатия и шифрования.

## Обновление после апдейта игры

1. Вытащить новые EN-базы из обновлённых паков.
2. Сравнить набор уникальных строк со словарём: новые строки перевести, удалённые выпадут сами, изменившиеся считаются новыми.
3. Пересобрать пак и переустановить.

## В планах: русская озвучка

Следующий большой этап — полностью локализованная русская озвучка: голос каждого персонажа клонируется локальным Qwen TTS по оригинальному образцу (~30 секунд речи), реплики генерируются по-русски в реальном времени или заранее по строкам диалогов. Текстовый перевод нынешнего релиза — база для озвучки: русские строки уже готовы и размечены. Это отдельная задача на будущее, в текущий пак озвучка не входит.

## English

**Wuthering Waves Russian translation / WuWa RU localization for PC (game version 3.8.15).** Full Russian text mod: 218,580 unique strings across 110 language databases (295,422 in-game rows translated), Cyrillic UI fonts included. One-click PowerShell installer (`start.bat`), no `.exe`, clean uninstall (`uninstall.ps1`), SHA-256 verification. Looking for a *Wuthering Waves русский перевод / русификатор Wuthering Waves / WuWa RU patch*? Download the ready `.pak` from [Releases v1.0.0](https://github.com/IvoryDD-dev/wuthering-waves-ru-localizer/releases/tag/v1.0.0). No original game files are included. Not affiliated with Kuro Games.

## Дисклеймер

Фанатский проект, не аффилирован с Kuro Games. Используйте на свой риск: после обновлений игры мод может перестать работать или быть отключён лаунчером (переименование в `.disabled`). Оригинальные файлы игры в репозиторий не входят.
