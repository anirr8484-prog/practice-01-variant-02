# Практическая работа № 1 · Вариант № 2

Списки Entity, Instruction и Reply хранят записи в памяти. Время задаётся
целым числом секунд Unix. Связи проверяются при добавлении записи.

## Запуск в PyCharm

Откройте корневую папку проекта. Создайте интерпретатор Python 3.13
в `.venv`. В терминале PyCharm выполните:

```sh
python -m pip install -r requirements.txt
python -m src.repl
```

В REPL можно выполнить `from src.demo import demonstrate`, затем
`demonstrate(Model())`, предварительно импортировав
`from src.model import Model`. Демонстрация вызывает все десять операций и
показывает ошибки отсутствующего ID и повторного добавления.

В одном терминале запустите `python -m src.server`. Во втором выполните
`python -m src.demo`. Клиент и сервер по умолчанию используют
`127.0.0.1:9011`. Классы `Client` и `Server` принимают другой адрес
в виде пары `(host, port)`.

## Операции

- `create_entity(fields)` добавляет запись с полями `id, created, ip,
  locale, platform`. `list_entities()` возвращает все записи.
  `get_entity(id)` возвращает запись по ID.
- `create_instruction(fields)` принимает `id, created, argument, entity,
  description, tags, stage, launched`. `list_instructions()` возвращает все
  записи. `get_instruction(id)` возвращает запись по ID.
- `create_reply(fields)` принимает `id, created, response, stage, error,
  instruction, cache_hit`. `list_replies()` возвращает все записи.
  `get_reply(id)` возвращает запись по ID.
- `report()` возвращает уникальные пары `locale, tags` для Entity,
  созданных за последние восемь минут. Если подходящей инструкции нет,
  `tags` равно `null`. При отсутствии Entity условие по `created`
  исключает строку из результата.

`created` можно опустить, тогда выставляется текущее время.

## Протокол и тесты

В запросе 1 байт кода операции и 5 байт размера XML. В ответе 4 байта
размера XML и 1 байт кода. Размеры используют little-endian. XML содержит
аргументы, ответ содержит `result` или `error`. Коды 1–10 заданы порядком
`OPERATIONS` в `src/model.py`. Сервер пишет ответы в stdout.

Команда `./run.sh test` запускает MBT через TCP и печатает отчёт о
покрытии ветвей. Генератор Hypothesis вызывает все десять операций через
клиент и сравнивает результат с независимой моделью на словарях.
В проверочном прогоне `src/model.py` показал 98%, `src/rpc.py` — 87%.
