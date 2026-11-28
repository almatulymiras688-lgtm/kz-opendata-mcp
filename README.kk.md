<h1 align="center">🇰🇿 kz-opendata-mcp</h1>

<p align="center"><b>ИИ-ассистенттерден Қазақстанның ашық мемлекеттік деректері туралы сұраңыз.</b></p>

<p align="center">
  <a href="https://github.com/almatulymiras688-lgtm/kz-opendata-mcp/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/almatulymiras688-lgtm/kz-opendata-mcp/actions/workflows/ci.yml/badge.svg"></a>
  <a href="https://github.com/almatulymiras688-lgtm/kz-opendata-mcp/releases"><img alt="Release" src="https://img.shields.io/github/v/release/almatulymiras688-lgtm/kz-opendata-mcp?color=00AFCA"></a>
  <a href="https://pypi.org/project/kz-opendata-mcp/"><img alt="PyPI" src="https://img.shields.io/pypi/v/kz-opendata-mcp?color=3775A9&logo=pypi&logoColor=white"></a>
  <img alt="Python" src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white">
  <a href="https://modelcontextprotocol.io"><img alt="MCP" src="https://img.shields.io/badge/MCP-server-6E56CF"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-green"></a>
  <a href="https://data.egov.kz"><img alt="data.egov.kz" src="https://img.shields.io/badge/data-data.egov.kz-FEC50C"></a>
</p>

[English](README.md) · [Русский](README.ru.md) · **Қазақша**

**[data.egov.kz](https://data.egov.kz)** үшін [MCP](https://modelcontextprotocol.io)-сервер. data.egov.kz — Қазақстанның ресми ашық деректер порталы. Онда мемлекеттік органдардың 4000-ға жуық деректер жинағы бар: мектептер, ауруханалар, дәріханалар, бюджеттер, бағалар, өңірлер және т.б.

Серверді Claude Desktop, Claude Code, Cursor немесе кез келген басқа MCP-клиентке қосып, сұрақты қарапайым тілмен қойыңыз. Ассистент керекті деректер жинағын өзі табады, өрістерін түсінеді, деректерді сүзіп немесе есептеп береді.

> «Арыста қанша мектеп бар және олар қандай түрлі?»
>
> Ассистент `search_datasets("мектеп")`, содан кейін `get_dataset_info("mektepter_tizimi")` және `aggregate_dataset(group_by="name7", filters={"name": "Арыс"})` шақырады да, былай жауап береді: *39 мектеп: 22 жалпы орта мектеп (ЖОМ), 9 шағын жинақты бастауыш мектеп (ШЖБМ), 5 бастауыш мектеп (БМ)…* Жауаппен бірге дереккөзге сілтеме де береді.

**API-кілт қажет емес.** Сервер порталдың ашық эндпоинттерін пайдаланады.

## Демо

Порталдан алынған нақты жауаптар (осы сервер қосылған Claude Desktop, 2026 жылғы қараша):

> **Сіз:** Түркістан облысындағы мектептерді түрлері бойынша санап бер.
>
> **Claude:** *(search_datasets → get_dataset_info → aggregate_dataset)* «Мектептер тізімі» деректер жинағы бойынша (1040 жол, 2016 жыл): жалпы орта мектеп (ЖОМ) 729, шағын жинақты бастауыш (ШЖБМ) 68, НОМ 64, шағын жинақты жалпы орта (ШЖЖОМ) 55, бастауыш (БМ) 40, ОМ 24… Деректердегі 14-ке жуық жол — аудандар бойынша қорытынды.

> **Сіз:** Қай ауданда балабақша ең көп?
>
> **Claude:** Порталдағы Түркістан облысының деректер жинағы бос, бірақ Абай облысы бойынша жаңа деректер бар (2025 жылғы желтоқсан): 177 балабақша, ең көбі Семейде (74), одан кейін Аягөз (12) және Үржар (5).

```mermaid
flowchart LR
    U["Сіз: қарапайым тілмен сұрақ"] --> A["ИИ-ассистент<br/>Claude · Cursor · …"]
    A -- MCP --> S["kz-opendata-mcp"]
    S -- "іздеу · метадеректер · сұраулар" --> P[("data.egov.kz<br/>~4000 деректер жинағы")]
    P --> S --> A --> U
```

## Құралдар

| Құрал | Не істейді |
|---|---|
| `search_datasets` | Каталогтан кілт сөздер бойынша іздейді (қазақша, орысша немесе ағылшынша). Деректер жинағының id-ін, атауын, сипаттамасын және тегтерін қайтарады. |
| `get_dataset_info` | Атауын, сипаттамасын, иесі болып табылатын мемлекеттік органды, жаңартылған күнін, нұсқаларын, жолдар санын және **өрістердің атауларын** көрсетеді. Порталдағы өрістер көбіне түсініксіз аталады (`name1`, `name2`…), ал өріс атаулары олардың мағынасын түсіндіреді. |
| `query_dataset` | Өрістер бойынша сүзгі, толық мәтінді іздеу, беттеу, сұрыптау және өрістерді таңдау арқылы жолдарды оқиды. Күрделі жағдайлар үшін, мысалы қашықтық бойынша іздеуге, Elasticsearch-тің «шикі» сұрауын қабылдайды. |
| `aggregate_dataset` | `count`, `sum`, `avg`, `min` немесе `max` есептейді, қаласаңыз өріс бойынша топтайды. Мәтін ретінде жазылған сандар (`"1 219"`, `"12,5"`) танылады. |

## Орнату

[uv](https://docs.astral.sh/uv/getting-started/installation/) қажет (`brew install uv` немесе `pip install uv`).

### Claude Desktop

*Settings → Developer → Edit Config* ашып, `claude_desktop_config.json` файлына серверді қосыңыз:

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

Пакет PyPI-да болмаса, `"args": ["--from", "git+https://github.com/almatulymiras688-lgtm/kz-opendata-mcp", "kz-opendata-mcp"]` жазыңыз.

Claude Desktop-ты қайта іске қосыңыз. Егер ол `uvx` таппаса, `which uvx` көрсеткен толық жолды жазыңыз.

> **macOS:** Claude Desktop `~/Documents`, `~/Desktop` және `~/Downloads` ішіндегі файлдарды оқи алмайды (құпиялылық қорғанысы), сондықтан сол жерге орнатылған сервер `PermissionError: Operation not permitted` қатесімен құлайды. Бастапқы кодты кез келген жерде сақтай беріңіз, бірақ серверді құрал ретінде орнатыңыз: `uv tool install --python 3.12 /жол/kz-opendata-mcp`, ал `command` ішіне `~/.local/bin/kz-opendata-mcp` толық жолын жазыңыз.

### Claude Code

```bash
claude mcp add kz-opendata -- uvx kz-opendata-mcp
```

### Cursor

Claude Desktop-тағы блокты `~/.cursor/mcp.json` файлына қосыңыз.

### Қашықтағы сервер (HTTP)

**Жалпыға ашық сервер:** `https://kz-opendata-mcp.onrender.com/mcp`. Оны claude.ai-да *Settings → Connectors → Add custom connector* арқылы ештеңе орнатпай қосыңыз, немесе ChatGPT-да әзірлеуші режимінде қосыңыз. Ол Render-дің тегін тарифінде жұмыс істейді, сондықтан ұзақ үзілістен кейінгі алғашқы сұрау шамамен бір минутқа созылуы мүмкін.

Сол серверді веб-сервис ретінде іске қосып, ештеңе орнатпай қолдануға болады: claude.ai-да (Settings → Connectors → Add custom connector), ChatGPT әзірлеуші режимінде және қашықтағы MCP-ді қолдайтын кез келген клиентте.

```bash
kz-opendata-mcp --transport http --host 0.0.0.0 --port 8000   # мекенжайы: http://HOST:8000/mcp
docker build -t kz-opendata-mcp . && docker run -p 8000:8000 kz-opendata-mcp
```

Тегін хостинг: репозиторийде `render.yaml` бар. [Render](https://render.com) сайтында *New → Blueprint* таңдап, осы репозиторийді көрсетсеңіз, `https://<атауы>.onrender.com/mcp` мекенжайын аласыз. Тегін тарифте сервер 15 минут сұраусыз тұрса ұйықтап қалады да, шамамен бір минутта оянады. `GET /health` сервердің күйін көрсетеді.

### Бастапқы кодтан

```bash
git clone https://github.com/almatulymiras688-lgtm/kz-opendata-mcp
cd kz-opendata-mcp
uv venv && uv pip install -e ".[dev]"
.venv/bin/kz-opendata-mcp            # stdio-сервер
npx @modelcontextprotocol/inspector .venv/bin/kz-opendata-mcp   # браузерде байқап көру
```

## Сұрақ мысалдары

- «Астанадағы дәріханалар туралы деректерді тауып, оның 10-ын көрсет.»
- «Түркістан облысының қай аудандарында мектеп ең көп?»
- «Арыс мектептерінде орташа есеппен қанша оқушы бар?»
- «Мемлекеттік бюджет туралы деректерді тап. Оларды кім жариялайды және қашан жаңартылды?»
- «Найди датасеты про больницы и покажи их по областям.»

## Баптаулар

| Айнымалы | Әдепкі мәні | Мағынасы |
|---|---|---|
| `EGOV_BASE_URL` | `https://data.egov.kz` | Портал мекенжайы |
| `EGOV_TIMEOUT` | `30` | HTTP күту уақыты, секунд |
| `MCP_TRANSPORT` | `stdio` | `stdio` немесе `http` (`--transport` сияқты) |
| `HOST`, `PORT` | `127.0.0.1`, `8000` | HTTP режимінің мекенжайы |

## Қалай жұмыс істейді

Сервер порталдың төрт ашық бөлігін пайдаланады:

- `/datasets/search?text=…`: каталог бойынша іздеу беті (HTML)
- `/datasets/view?index=…`: нұсқалар тізімі бар деректер жинағының беті (HTML)
- `/meta/{dataset}/{version}`: метадеректер және өрістердің қазақша, орысша, ағылшынша атаулары (JSON)
- `/api/detailed/{dataset}/{version}?source={…}`: Elasticsearch 1.x сұрауы бойынша жолдар (JSON)

`/api/v4/…` жеке API-кілтті талап етеді, бірақ серверге ол керек емес.

Шектеулер:

- Портал мәндердің көбін мәтін ретінде сақтайды, сондықтан қосынды мен орташа мәнді өзі есептей алмайды. `aggregate_dataset` сәйкес келетін 20 000-ға дейін жолды оқып, нәтижені жергілікті есептейді. Жол одан көп болса, жауапта `truncated: true` болады.
- Көп деректер жинағы жылдар бойы жаңартылмаған. `get_dataset_info` ішіндегі `modified` өрісі соңғы өзгеріс күнін көрсетеді.
- Өріс сүзгілері толық мәтінді іздеу ретінде жұмыс істейді, сондықтан `{"name": "Арыс"}` «Арыс қаласы» дегенді де табады.

## Әзірлеу

```bash
uv venv && uv pip install -e ".[dev]"
pytest              # офлайн тесттер (HTTP мокталған)
pytest -m live      # нақты порталда тексеру
ruff check . && ruff format --check .
```

## Болашақ жоспарлар

- [x] `uvx kz-opendata-mcp` жұмыс істеуі үшін PyPI-ға жариялау
- [x] claude.ai, ChatGPT және басқа веб-клиенттер үшін қашықтағы HTTP режимі
- [ ] Санаттар мен мемлекеттік органдарға арналған MCP-ресурстар
- [ ] Нәтижелер кэші
- [ ] Ыңғайлы геоіздеу («нүктеден 1 км радиустағы дәріханалар»)
- [ ] API-кілтпен `/api/v4` қолдауы
- [ ] ҚР басқа дереккөздерімен байланыстыру (stat.gov.kz, adilet.zan.kz)

## Лицензия

MIT. Деректер data.egov.kz-тегі жариялаушыларына тиесілі. Жоба Қазақстан Республикасының Үкіметімен байланысты емес.
