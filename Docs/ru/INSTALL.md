# Установка Eclipse

[English](../en/INSTALL.md) · [На главную](README.md) · [Режимы](#режимы) · [Обновление](#обновление) · [Заметки к v6](v6.md)

[Codex](#codex) · [Claude Code](#claude-code) · [Gemini CLI](#gemini-cli) · [OpenCode](#opencode) · [Hermes Agent](#hermes-agent)

Понадобятся Python 3.9+ на macOS или Linux и установленная оболочка. Установщик использует стандартную библиотеку Python.

```sh
git clone https://github.com/KingAion/Eclipse.git
cd Eclipse
```

При копировании репозитория сохраните все пять [папок портов](../README.md#find-your-client). Их имена начинаются с точки. В Finder на macOS нажмите `⌘⇧.`, чтобы показать скрытые файлы.

Выполните команду для своей оболочки **из каталога Eclipse**. Замените `/путь/к/проекту` на путь к существующему проекту. Для установки в профиль замените `--project "/путь/к/проекту"` на `--user`. После установки заново откройте целевой проект.

## Режимы

Начните сообщение с одной команды и допишите задачу. Команда задаёт объём проверки Eclipse для этого запроса. Настройки рассуждения самой модели остаются прежними.

| Режим | Codex | Остальные оболочки | Когда использовать |
| --- | --- | --- | --- |
| Light | `$eclipse-light` | `/eclipse-light` | Нужна проверка условия прямо в чате без нового журнала. |
| Full | `$eclipse-full` | `/eclipse-full` | Нужно сверить связанные решения и данные из файлов. С разрешения пользователя агент может вести локальный журнал. |

```text
/eclipse-light Можно ли обещать пятницу, если ближайший рейс только в следующий понедельник?
/eclipse-full Сверь новое расписание с договором. Какие обязательства мы ещё можем выполнить?
```

Если запись в файлы недоступна, Full может сообщить, что удалось проверить в чате. Обработчики событий устанавливаются отдельным флагом. Перед включением проверьте команды и пути. Уже настроенная проверка допуска к команде сохраняется и при запросе в Light.

## Codex

[Файлы оболочки](../../.codex/README.md) · [Тесты](../../tests/codex/)

```sh
python3 -B scripts/install.py --host codex --project "/путь/к/проекту"
```

Откройте `/skills` или введите `$eclipse-light` либо `$eclipse-full`. Прежние вызовы `$eclipse-v6` и `$eclipse-v6 Loop Full` сохранены. Файлы находятся в `.agents/skills/` проекта или в `$CODEX_HOME/skills/` профиля (по умолчанию `~/.codex/skills/`). [Скиллы Codex](https://developers.openai.com/codex/skills/)

Для вызова через слэш **из терминала** перейдите в целевой проект и запустите [скрипт на Node.js](../../.codex/eclipse.js). Укажите путь к своей копии Eclipse. Скрипт открывает Codex CLI с выбранным скиллом в запросе. Меню Codex остаётся прежним.

```sh
node /путь/к/Eclipse/.codex/eclipse.js /eclipse-light "Проверь срок"
node /путь/к/Eclipse/.codex/eclipse.js /eclipse-full "Сверь правки в договоре"
```

Если клиент ещё поддерживает [устаревшие пользовательские промпты](https://developers.openai.com/codex/custom-prompts/), выполните `python3 -B scripts/install.py --host codex --user --legacy-prompts`. Перезапустите клиент и проверьте наличие `/prompts:eclipse-light` и `/prompts:eclipse-full`.

Для хуков добавьте к установке в проект `--hooks`. Проверьте `.codex/hooks.json` и откройте `/hooks`, если эта команда доступна.

## Claude Code

[Файлы оболочки](../../.claude-code/README.md) · [Тесты](../../tests/claude-code/)

```sh
python3 -B scripts/install.py --host claude --project "/путь/к/проекту"
```

Введите `/eclipse-light` или `/eclipse-full`. Обе команды устанавливаются как [скиллы Claude Code](https://code.claude.com/docs/en/skills) с явным вызовом в `.claude/skills/`. Для профиля используются `~/.claude/skills/` или `$CLAUDE_CONFIG_DIR/skills/`. Для хуков проекта добавьте `--hooks` и проверьте `.claude/settings.local.json`.

Для проверки команд установите или обновите хуки в целевом проекте.

```sh
python3 -B scripts/install.py --host claude --project "/путь/к/проекту" --hooks
```

Установщик добавит недостающие обработчики в действующие настройки, сохранив права доступа и чужие хуки. При ошибке JSON, конфликте обработчиков Eclipse или локальном запрете хуков установка остановится. Старый `settings.eclipse-v6.candidate.json` оставьте без изменений. Проверьте в `/hooks` события `PreToolUse` для Bash, `Stop`, `UserPromptSubmit` и `UserPromptExpansion`. Выполнение зависит от политики и версии клиента.

После `close needs_input` и `Stop` проверка команды сохраняется в том же проекте и сеансе. Продолжите текущую задачу через `resume` и `show` с прежним `--session` или запустите другую через `begin`. Если задача уже сменилась, проверьте исходное условие через [`guards` и `--scope`](v6.md#ограничения-команд). Ответ в чате сам по себе не снимает ограничение.

В VS Code [UserPromptExpansion](https://code.claude.com/docs/en/hooks#userpromptexpansion) передаёт имя команды отдельно от выделенного текста. Если старый клиент не передаёт это событие и добавляет произвольный текст перед командой, отправьте команду без выделения.

## Gemini CLI

[Файлы оболочки](../../.gemini-cli/README.md) · [Тесты](../../tests/gemini-cli/)

```sh
python3 -B scripts/install.py --host gemini --project "/путь/к/проекту"
```

Проверьте `/commands list`, затем вызовите `/eclipse-light` или `/eclipse-full`. [Команды в TOML](https://geminicli.com/docs/cli/custom-commands/) находятся в `.gemini/commands/`, скилл в `.gemini/skills/`. Для профиля используется `~/.gemini/`. Если есть другая копия в `.agents/skills/`, проверьте активную версию через `/skills list`. Для хуков проекта добавьте `--hooks` и проверьте `.gemini/settings.json`.

## OpenCode

[Файлы оболочки](../../.opencode/README.md) · [Тесты](../../tests/opencode/)

```sh
python3 -B scripts/install.py --host opencode --project "/путь/к/проекту"
```

Введите `/eclipse-light` или `/eclipse-full`. [Команды в Markdown](https://opencode.ai/docs/commands/) находятся в `.opencode/commands/`, скилл в `.opencode/skills/`. Для профиля используются `~/.config/opencode/` или `$XDG_CONFIG_HOME/opencode/`. Дополнительный флаг проекта `--hooks` устанавливает `.opencode/plugins/eclipse-v6.js`. Завершайте Full явно. В этом адаптере нет автоматической проверки Stop.

## Hermes Agent

[Файлы оболочки](../../.hermes-agent/README.md) · [Тесты](../../tests/hermes-agent/)

```sh
python3 -B scripts/install.py --host hermes --user
```

Запустите Hermes или выполните `/reload skills`, затем введите `/eclipse-light` или `/eclipse-full`. [Скиллы](https://hermesagent.com/docs/user-guide/features/skills) находятся в `$HERMES_HOME/skills/` (по умолчанию `~/.hermes/skills/`). Для доверенного проекта с разрешёнными локальными скиллами замените `--user` на `--project "/путь/к/проекту"`.

Дополнительный плагин требует `--user --hooks`. Проверьте `~/.hermes/plugins/eclipse-v6/` в своём профиле. Выполните `hermes plugins enable eclipse-v6` и запустите `ECLIPSE_ROOT="$PWD" hermes` **из каталога нужного локального проекта**. Завершайте Full явно. Для удалённого терминала оставьте плагин выключенным.

## Обновление

- Для каждой оболочки повторите прежнюю команду установки с теми же параметрами. Установщик распознаёт [неизменённые файлы](../../scripts/previous-releases.json) из `fa5778f` и `37d5af8`. При наличии локальных правок он остановится. Сохраните свои изменения вне путей поиска оболочки. Оставьте `.loop-v6/` на месте. При первом успешном обращении контроллер обновит журнал, сохранив ограничения и использованные попытки.
- Для Codex и Gemini проверьте `*.candidate.json`, если он появился рядом с настройками, и внесите нужные записи по одному разу. После переноса проекта сверьте абсолютные пути.
- Для удаления отключите хуки или плагин Eclipse, удалите только их записи из настроек и перенесите установленные файлы Eclipse за пределы указанных каталогов. Журнал проекта `.loop-v6/` остаётся локальным. Не записывайте секреты в идентификаторы журнала и аргументы команд.
- Для проверки контроллера без сети запустите `python3 -B examples/delivery.py` из каталога Eclipse. Ожидаемые статусы `pass → unknown → pass`.

[Установщик](../../scripts/install.py) · [Определения режимов](../../scripts/modes.json) · [Оболочки](README.md#оболочки) · [Пример](../../examples/delivery.py) · [Протокол Full](../../skills/eclipse-v6/references/full.md) · [Тесты](../../tests/)
