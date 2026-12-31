<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="../assets/logo-dark.png">
    <img src="../assets/logo.png" width="144" alt="Eclipse">
  </picture>
</p>

<h1 align="center">Eclipse</h1>
<p align="center"><em>Скилл для ИИ-агентов, который отслеживает, от каких фактов зависит решение.</em></p>

<p align="center">
  <a href="https://github.com/KingAion/Eclipse/stargazers"><img src="https://img.shields.io/github/stars/KingAion/Eclipse?style=flat-square&amp;color=090b14&amp;label=stars" alt="Звёзды на GitHub"></a>
  <a href="#оболочки"><img src="https://img.shields.io/badge/works%20with-5%20agents-090b14?style=flat-square" alt="Поддержка пяти агентов"></a>
  <a href="INSTALL.md"><img src="https://img.shields.io/badge/python-3.9%2B-090b14?style=flat-square" alt="Python 3.9+"></a>
  <a href="INSTALL.md"><img src="https://img.shields.io/badge/platform-macOS%20%7C%20Linux-090b14?style=flat-square" alt="macOS / Linux"></a>
  <a href="../../LICENSE"><img src="../assets/license-mit.svg" height="20" alt="Лицензия MIT"></a>
</p>
<p align="center">
  <a href="../../.codex/">Codex</a> · <a href="../../.claude-code/">Claude Code</a> · <a href="../../.gemini-cli/">Gemini CLI</a> · <a href="../../.opencode/">OpenCode</a> · <a href="../../.hermes-agent/">Hermes Agent</a>
</p>
<p align="center">
  <a href="../../README.md">English</a> · <a href="#оболочки">Установка</a> · <a href="#команды">Команды</a> · <a href="../README.md">Документация</a> · <a href="CHANGELOG.md">История изменений</a> · <a href="#вопросы">Вопросы</a>
</p>

<p align="center">
  <img src="../assets/hero-ru.png" width="880" alt="Факты изменились? Проверьте, какие решения в силе. Срок снова подтверждён, когда резервный перевозчик согласился на пятницу.">
</p>

## Как это работает

**Light** проверяет факты и исключения прямо в чате. **Full** связывает решения с данными из файлов и отмечает, какие проверки нужно повторить после изменения источника. Локальный контроллер учитывает только те зависимости, которые записал агент.

[Скилл](../../skills/eclipse-v6/SKILL.md) · [Протокол Full](../../skills/eclipse-v6/references/full.md) · [Контроллер](../../skills/eclipse-v6/scripts/loop.py) · [Устройство v6](v6.md)

## До и после изменения

**Можно ли обещать доставку к пятнице?** Доставить заказ может любой из двух перевозчиков. Если один отменил рейс, срок остаётся под вопросом до ответа второго.

| Что изменилось | Доставка | Что сказать клиенту |
| --- | --- | --- |
| Основной перевозчик подтвердил рейс | `pass` | «Доставим в пятницу». |
| Перевозчик отменил рейс | `unknown` | «Уточняем, сможет ли резервный перевозчик доставить заказ в пятницу». |
| Резервный перевозчик подтвердил срок | `pass` | «Доставка в пятницу подтверждена. Заказ повезёт резервный перевозчик». |

[Запустить пример без сети](#пример-без-сети) · [Открыть код примера](../../examples/delivery.py)

## Оболочки

Для установки понадобятся Python 3.9+ и macOS или Linux. Скачайте проект один раз.

```sh
git clone https://github.com/KingAion/Eclipse.git
cd Eclipse
```

Выберите **одну** строку, выполните команду из каталога Eclipse и перезапустите оболочку. Название каждой оболочки ведёт в её папку.

| Оболочка | Установка в профиль | Установка в проект и хуки |
| --- | --- | --- |
| [Codex](../../.codex/) | `python3 -B scripts/install.py --host codex --user` | [Инструкция для Codex](INSTALL.md#codex) |
| [Claude Code](../../.claude-code/) | `python3 -B scripts/install.py --host claude --user` | [Инструкция для Claude Code](INSTALL.md#claude-code) |
| [Gemini CLI](../../.gemini-cli/) | `python3 -B scripts/install.py --host gemini --user` | [Инструкция для Gemini CLI](INSTALL.md#gemini-cli) |
| [OpenCode](../../.opencode/) | `python3 -B scripts/install.py --host opencode --user` | [Инструкция для OpenCode](INSTALL.md#opencode) |
| [Hermes Agent](../../.hermes-agent/) | `python3 -B scripts/install.py --host hermes --user` | [Инструкция для Hermes](INSTALL.md#hermes-agent) |

## Команды

Начните сообщение с команды, затем допишите задачу.

| Оболочка | Быстрая проверка | Проверка связанных данных |
| --- | --- | --- |
| Codex | `$eclipse-light` | `$eclipse-full` |
| Claude Code, Gemini CLI, OpenCode, Hermes Agent | `/eclipse-light` | `/eclipse-full` |

```text
$eclipse-light Основной перевозчик отменил рейс, резерв молчит. Что можно обещать?
/eclipse-full Сверь изменения в расписании с договором. Какие обязательства нужно проверить заново?
```

В Codex также работают `$eclipse-v6` и `$eclipse-v6 Loop Full`. [Вызов из терминала](INSTALL.md#codex)

## Пример без сети

Запустите пример из каталога Eclipse до установки. Он использует временную папку. Ключ API и подключение к сети не нужны.

```sh
python3 -B examples/delivery.py
```

```text
Priority available       pass     []
Priority withdrawn       unknown  [['backup', 'unknown']]
Backup confirmed         pass     []
```

## Вопросы

<details>
<summary>Какую папку скачать?</summary>

В папке с названием оболочки находятся её инструкция, настройки и шаблон команд. Для установки скачайте весь репозиторий. У пяти оболочек общие [ядро скилла](../../skills/eclipse-v6/SKILL.md) и [установщик](../../scripts/install.py).

</details>

<details>
<summary>Обязательно ли включать хуки и разрешать запись файлов?</summary>

Light работает в чате. Без записи на диск Full может указать, какие проверки остались незавершёнными. Хуки подключаются отдельно. [Ограничение команды](v6.md#ограничения-команд) сохраняется при смене задач в том же проекте и сеансе. Перед включением проверьте обработчики событий.

</details>

<details>
<summary>Где хранится журнал?</summary>

Контроллер сохраняет данные в `.loop-v6/` целевого проекта. Не передавайте секреты в идентификаторах журнала и аргументах команд. [Обновление и удаление](INSTALL.md#обновление)

</details>

## Лицензия

Eclipse распространяется по [лицензии MIT](../../LICENSE). Вы можете использовать, изменять и распространять его, в том числе в коммерческих продуктах. Сохраняйте уведомления об авторских правах и предоставленных разрешениях во всех копиях программы или её существенных частей.

Во всех пяти оболочках установщик сохраняет текст лицензии в `skills/eclipse-v6/LICENSE`.

---

[Документация](../README.md) · [Локальные тесты](../../tests/) · [A/B-тесты](../../benchmarks/) · [Настройки режимов](../../scripts/modes.json) · [Логотипы и обложки](../assets/)
