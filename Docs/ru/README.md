<p align="center">
  <img src="../assets/eclipse.svg" width="100%" alt="Eclipse">
</p>

<h1 align="center">Eclipse</h1>
<p align="center">
  <a href="../../LICENSE"><img src="../assets/license-mit.svg" alt="Лицензия MIT"></a>
</p>
<p align="center"><strong>Условия изменились. Какие решения остаются в силе?</strong></p>
<p align="center">
  <a href="../../.codex/">Codex</a> · <a href="../../.claude-code/">Claude Code</a> · <a href="../../.gemini-cli/">Gemini CLI</a> · <a href="../../.opencode/">OpenCode</a> · <a href="../../.hermes-agent/">Hermes Agent</a>
</p>
<p align="center">
  <a href="../../README.md">English</a> · <a href="#оболочки">Установка</a> · <a href="#команды">Команды</a> · <a href="../README.md">Документация</a> · <a href="CHANGELOG.md">История изменений</a> · <a href="#вопросы">Вопросы</a>
</p>

Eclipse — скилл для проверки решений, когда меняются исходные данные. Он помогает ИИ-агенту отличить отказ от отсутствия ответа. В режиме Full локальный контроллер на Python проверяет связи, которые записал агент.

## До и после изменения

**Можно ли обещать доставку к пятнице?** Заказ может доставить любой из двух перевозчиков. Основной отменил рейс. Резервный пока не ответил.

| Что изменилось | Доставка | Что сказать клиенту |
| --- | --- | --- |
| Основной перевозчик подтвердил рейс | `pass` | «Доставим в пятницу». |
| Перевозчик отменил рейс | `unknown` | «Уточняем, сможет ли резервный перевозчик доставить заказ в пятницу». |
| Резервный перевозчик подтвердил срок | `pass` | «Доставка в пятницу подтверждена. Заказ повезёт резервный перевозчик». |

[Запустить пример без сети](#пример-без-сети) · [Открыть код примера](../../examples/delivery.py)

## Как это работает

**Light** проверяет факты и исключения прямо в чате. **Full** позволяет зафиксировать данные из файлов, сохранить запасные варианты и определить, какие проверки нужно повторить после поправки. Агент выбирает, что записать. Если он пропустил зависимость, вывод может оказаться ошибочным.

[Скилл](../../skills/eclipse-v6/SKILL.md) · [Протокол Full](../../skills/eclipse-v6/references/full.md) · [Контроллер](../../skills/eclipse-v6/scripts/loop.py) · [Устройство v6](v6.md)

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

[Документация](../README.md) · [Локальные тесты](../../tests/) · [A/B-тесты](../../benchmarks/) · [Настройки режимов](../../scripts/modes.json)
