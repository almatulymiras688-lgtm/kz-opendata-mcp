<h1 align="center">🇰🇿 kz-opendata-mcp</h1>

<p align="center"><b>Спрашивайте ИИ-ассистентов об открытых госданных Казахстана.</b></p>

<p align="center">
  <a href="https://github.com/almatulymiras688-lgtm/kz-opendata-mcp/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/almatulymiras688-lgtm/kz-opendata-mcp/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/almatulymiras688-lgtm/kz-opendata-mcp/releases"><img alt="Release" src="https://img.shields.io/github/v/release/almatulymiras688-lgtm/kz-opendata-mcp?color=00AFCA"></a>
  <a href="https://pypi.org/project/kz-opendata-mcp/"><img alt="PyPI" src="https://img.shields.io/pypi/v/kz-opendata-mcp?color=3775A9&logo=pypi&logoColor=white"></a>
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white">
  <a href="https://modelcontextprotocol.io"><img alt="MCP" src="https://img.shields.io/badge/MCP-server-6E56CF"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green"></a>
  <a href="https://data.egov.kz"><img alt="data.egov.kz" src="https://img.shields.io/badge/data-data.egov.kz-FEC50C"></a>
</p>

[English](README.md) · **Русский** · [Қазақша](README.kk.md)

[MCP](https://modelcontextprotocol.io)-сервер для **[data.egov.kz](https://data.egov.kz)**, официального портала открытых данных Казахстана. Там около 4000 наборов данных от госорганов: школы, больницы, аптеки, бюджеты, цены, регионы и многое другое.

Подключите сервер к Claude Desktop, Claude Code, Cursor или любому другому MCP-клиенту и задавайте вопросы обычным языком. Ассистент сам найдёт нужный датасет, разберётся в полях и отфильтрует или посчитает данные.

> «Сколько школ в Арыси и каких они типов?»
>
> Ассистент вызывает `search_datasets("школ")`, затем `get_dataset_info("mektepter_tizimi")` и `aggregate_dataset(group_by="name7", filters={"name": "Арыс"})`, после чего отвечает: *39 школ, из них 22 общеобразовательные (ЖОМ), 9 малокомплектных начальных (ШЖБМ), 5 начальных (БМ)…* и даёт ссылку на исходный датасет.

**API-ключ не нужен.** Сервер работает через публичные эндпоинты портала.

## Демо

Настоящие ответы с портала (Claude Desktop с этим сервером, ноябрь 2026):

> **Вы:** Посчитай школы по типам в Туркестанской области.
>
> **Claude:** *(search_datasets → get_dataset_info → aggregate_dataset)* По датасету «Список школ» (1040 строк, 2016 год): общеобразовательные (ЖОМ) 729, малокомплектные начальные (ШЖБМ) 68, НОМ 64, малокомплектные общеобразовательные (ШЖЖОМ) 55, начальные (БМ) 40, ОМ 24… Около 14 строк в данных — это итоги по районам.

> **Вы:** В каком районе больше всего детсадов?
>
> **Claude:** Датасет по Туркестанской области на портале пустой, но есть свежие данные по области Абай (декабрь 2025): 177 детсадов, больше всего в Семее (74), дальше Аягоз (12) и Урджар (5).

```mermaid
flowchart LR
    U["Вы: вопрос обычным языком"] --> A["ИИ-ассистент<br/>Claude · Cursor · …"]
    A -- MCP --> S["kz-opendata-mcp"]
    S -- "поиск · метаданные · запросы" --> P[("data.egov.kz<br/>~4000 датасетов")]
    P --> S --> A --> U
```

## Инструменты

| Инструмент | Что делает |
|---|---|
| `search_datasets` | Ищет по каталогу по ключевым словам на русском, казахском или английском. Возвращает id датасетов, названия, описания и теги. |
| `get_dataset_info` | Показывает название, описание, госорган-владельца, дату обновления, версии, число строк и **подписи полей**. Поля на портале часто называются непонятно (`name1`, `name2`…), а подписи объясняют, что в них. |
| `query_dataset` | Читает строки с фильтрами по полям, полнотекстовым поиском, пагинацией, сортировкой и выбором полей. Для сложных случаев, например поиска по расстоянию, принимает «сырой» запрос Elasticsearch. |
| `aggregate_dataset` | Считает `count`, `sum`, `avg`, `min` или `max`, можно с группировкой по полю. Числа, записанные текстом (`"1 219"`, `"12,5"`), распознаются. |

## Установка

Нужен [uv](https://docs.astral.sh/uv/getting-started/installation/) (`brew install uv` или `pip install uv`).

### Claude Desktop

Откройте *Settings → Developer → Edit Config* и добавьте сервер в `claude_desktop_config.json`:

```json
{
  "mcpServers": {
    "kz-opendata": {
      "command": "uvx",
      "args": ["kz-opendata-mcp"]
    }
  }
}
```

Пока пакета нет в PyPI, используйте `"args": ["--from", "git+https://github.com/almatulymiras688-lgtm/kz-opendata-mcp", "kz-opendata-mcp"]`.

Перезапустите Claude Desktop. Если он не находит `uvx`, укажите полный путь из `which uvx`.

> **macOS:** Claude Desktop не может читать файлы в `~/Documents`, `~/Desktop` и `~/Downloads` (защита приватности), поэтому сервер, установленный там, падает с `PermissionError: Operation not permitted`. Исходники можно держать где угодно, но установите сервер как инструмент: `uv tool install --python 3.12 /путь/к/kz-opendata-mcp`, и в `command` укажите полный путь к `~/.local/bin/kz-opendata-mcp`.

### Claude Code

```bash
claude mcp add kz-opendata -- uvx kz-opendata-mcp
```

### Cursor

Добавьте тот же блок, что и для Claude Desktop, в `~/.cursor/mcp.json`.

### Удалённый сервер (HTTP)

**Публичный сервер:** `https://kz-opendata-mcp.onrender.com/mcp`. Добавьте его в claude.ai в *Settings → Connectors → Add custom connector*, ничего не устанавливая, или в ChatGPT в режиме разработчика. Он работает на бесплатном тарифе Render, поэтому первый запрос после простоя может занять около минуты.

Тот же сервер можно запустить как веб-сервис и подключать без установки: в claude.ai (Settings → Connectors → Add custom connector), в режиме разработчика ChatGPT и в любом клиенте с поддержкой удалённых MCP.

```bash
kz-opendata-mcp --transport http --host 0.0.0.0 --port 8000   # адрес: http://HOST:8000/mcp
docker build -t kz-opendata-mcp . && docker run -p 8000:8000 kz-opendata-mcp
```

Бесплатный хостинг: в репозитории есть `render.yaml`. На [Render](https://render.com) выберите *New → Blueprint* и этот репозиторий, и получите адрес `https://<имя>.onrender.com/mcp`. На бесплатном тарифе сервер засыпает после 15 минут без запросов и просыпается примерно за минуту. `GET /health` показывает состояние сервера.

### Из исходников

```bash
git clone https://github.com/almatulymiras688-lgtm/kz-opendata-mcp
cd kz-opendata-mcp
uv venv && uv pip install -e ".[dev]"
.venv/bin/kz-opendata-mcp            # stdio-сервер
npx @modelcontextprotocol/inspector .venv/bin/kz-opendata-mcp   # попробовать в браузере
```

## Примеры вопросов

- «Найди датасеты про аптеки в Астане и покажи 10 из них».
- «В каких районах Туркестанской области больше всего школ?»
- «Сколько в среднем учеников в школах Арыси?»
- «Найди данные о госбюджете. Кто их публикует и когда они обновлялись?»
- «Мектептер туралы деректер жинағын тауып, аудандар бойынша санын көрсет».

## Настройки

| Переменная | По умолчанию | Значение |
|---|---|---|
| `EGOV_BASE_URL` | `https://data.egov.kz` | Адрес портала |
| `EGOV_TIMEOUT` | `30` | Таймаут HTTP в секундах |
| `MCP_TRANSPORT` | `stdio` | `stdio` или `http` (то же, что `--transport`) |
| `HOST`, `PORT` | `127.0.0.1`, `8000` | Адрес для режима HTTP |

## Как это работает

Сервер использует четыре публичные части портала:

- `/datasets/search?text=…`: страница поиска по каталогу (HTML)
- `/datasets/view?index=…`: страница датасета со списком версий (HTML)
- `/meta/{dataset}/{version}`: метаданные и подписи полей на казахском, русском и английском (JSON)
- `/api/detailed/{dataset}/{version}?source={…}`: строки по запросу Elasticsearch 1.x (JSON)

`/api/v4/…` требует личный API-ключ, но серверу он не нужен.

Ограничения:

- Портал хранит большинство значений как текст, поэтому сам не умеет считать суммы и средние. `aggregate_dataset` проходит до 20 000 подходящих строк и считает результат локально. Если строк больше, в ответе будет `truncated: true`.
- Многие датасеты не обновлялись годами. Поле `modified` в `get_dataset_info` показывает дату последнего изменения.
- Фильтры по полям работают как полнотекстовый поиск, поэтому `{"name": "Арыс"}` найдёт и «Арыс қаласы».

## Разработка

```bash
uv venv && uv pip install -e ".[dev]"
pytest              # офлайн-тесты (HTTP замокан)
pytest -m live      # проверка на настоящем портале
ruff check . && ruff format --check .
```

## Идеи на будущее

- [x] Публикация в PyPI, чтобы работал `uvx kz-opendata-mcp`
- [x] Удалённый режим по HTTP для claude.ai, ChatGPT и других веб-клиентов
- [ ] MCP-ресурсы для категорий и госорганов
- [ ] Кэш результатов
- [ ] Удобный геопоиск («аптеки в радиусе 1 км от точки»)
- [ ] Поддержка `/api/v4` с API-ключом
- [ ] Связка с другими источниками по КЗ (stat.gov.kz, adilet.zan.kz)

## Лицензия

MIT. Данные принадлежат их издателям на data.egov.kz. Проект не связан с Правительством Республики Казахстан.
