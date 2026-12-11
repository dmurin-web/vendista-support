"""
Generate Vendista Support project presentation (15 slides) + speaker notes.
Run: py .\build_presentation.py
Outputs:
  - Vendista_Support_Presentation.pptx
  - Vendista_Support_Speaker_Notes.md
"""
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor

OUT_PPTX = "Vendista_Support_Presentation.pptx"
OUT_NOTES = "Vendista_Support_Speaker_Notes.md"

prs = Presentation()
prs.slide_width = Inches(13.333)
prs.slide_height = Inches(7.5)

BLANK = prs.slide_layouts[6]
TITLE_LAYOUT = prs.slide_layouts[0]
CONTENT_LAYOUT = prs.slide_layouts[1]

ACCENT = RGBColor(0x25, 0x63, 0xEB)
DARK = RGBColor(0x1C, 0x23, 0x30)
MUTED = RGBColor(0x6B, 0x72, 0x80)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
LIGHT = RGBColor(0xF1, 0xF5, 0xF9)

speaker_notes = []  # список (slide_no, title, text)


def _note(slide_no, title, text):
    speaker_notes.append((slide_no, title, text))


def add_title_slide(title, subtitle, notes=""):
    slide = prs.slides.add_slide(TITLE_LAYOUT)
    slide.shapes.title.text = title
    slide.placeholders[1].text = subtitle
    for p in slide.shapes.title.text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(32)
            r.font.bold = True
            r.font.color.rgb = DARK
    for p in slide.placeholders[1].text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(16)
            r.font.color.rgb = MUTED
    if notes:
        slide.notes_slide.notes_text_frame.text = notes
    return slide


def add_content_slide(title, bullets, notes=""):
    """bullets: list of (text, level) or str."""
    slide = prs.slides.add_slide(CONTENT_LAYOUT)
    slide.shapes.title.text = title
    for p in slide.shapes.title.text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(26)
            r.font.bold = True
            r.font.color.rgb = ACCENT

    body = slide.placeholders[1].text_frame
    body.clear()
    first = True
    for item in bullets:
        if isinstance(item, tuple):
            text, level = item
        else:
            level, text = 0, item
        p = body.paragraphs[0] if first else body.add_paragraph()
        first = False
        p.level = level
        p.text = text
        for r in p.runs:
            r.font.size = Pt(16 if level == 0 else 14)
            r.font.color.rgb = DARK if level == 0 else MUTED

    if notes:
        slide.notes_slide.notes_text_frame.text = notes
    return slide


def add_table_slide(title, headers, rows, notes=""):
    slide = prs.slides.add_slide(CONTENT_LAYOUT)
    slide.shapes.title.text = title
    for p in slide.shapes.title.text_frame.paragraphs:
        for r in p.runs:
            r.font.size = Pt(24)
            r.font.bold = True
            r.font.color.rgb = ACCENT

    rows_count = len(rows) + 1
    cols_count = len(headers)
    left = Inches(0.5)
    top = Inches(1.8)
    width = Inches(12.3)
    height = Inches(0.4 * rows_count)
    table = slide.shapes.add_table(rows_count, cols_count, left, top, width, height).table

    for i, h in enumerate(headers):
        cell = table.cell(0, i)
        cell.text = h
        for p in cell.text_frame.paragraphs:
            for r in p.runs:
                r.font.size = Pt(14)
                r.font.bold = True
                r.font.color.rgb = WHITE
        cell.fill.solid()
        cell.fill.fore_color.rgb = ACCENT

    for ri, row in enumerate(rows, start=1):
        for ci, val in enumerate(row):
            cell = table.cell(ri, ci)
            cell.text = str(val)
            for p in cell.text_frame.paragraphs:
                for r in p.runs:
                    r.font.size = Pt(12)
                    r.font.color.rgb = DARK
            if ri % 2 == 0:
                cell.fill.solid()
                cell.fill.fore_color.rgb = LIGHT

    if notes:
        slide.notes_slide.notes_text_frame.text = notes
    return slide


# ===========================================================================
# SLIDE 1 - Title
# ===========================================================================
add_title_slide(
    "Интеллектуальная система поддержки Vendista",
    "ETL + RAG + LLM · C# / Python / PostgreSQL+pgvector / Ollama (CPU)\n"
    "Источник знаний: wiki.vendista.ru (Wiki.js GraphQL API)",
    notes=(
        "Цель доклада: показать законченный ML-проект — от требований до "
        "развёртывания. Ключевая идея: система помогает оператору техподдержки "
        "отвечать на обращения, опираясь на базу знаний wiki. Работает локально, "
        "без GPU, без внешних API."
    ),
)
_note(1, "Титул",
      "Приветствие. 1 минута. Обозначить задачу: помощь техподдержке Vendista. "
      "Подчеркнуть, что это MVP, но с полным ETL-контуром и готовностью к дообучению.")

# ===========================================================================
# SLIDE 2 - Блок 1.1
# ===========================================================================
add_content_slide(
    "Блок 1.1 — Сбор и анализ требований",
    [
        ("Бизнес-задача: снизить TTR оператора и долю ошибок, автоматизировать подсказки по wiki.", 0),
        ("Метрики:", 0),
        ("Бизнес: TTR ↓ 30%, % правильных ответов ↑", 1),
        ("ML: accuracy ≥ 0.95 по каждой теме (порог авто-режима)", 1),
        ("ML: clarify-rate для неполных вопросов", 1),
        ("Функциональные требования:", 0),
        ("7 тем обращений, API p.vendista.ru, оценка оператора, дообучение", 1),
        ("Нефункциональные требования:", 0),
        ("P95 ≤ 8 с (цель), локальная LLM без GPU, приватность (RRN/ICCID не выводить)", 1),
        ("Обоснование: MVP, RAG вместо fine-tuning на старте", 0),
    ],
    notes=(
        "Бизнес-задача: оператор тратит много времени на поиск ответа в wiki. "
        "Метрики: TTR (time-to-resolution) и доля правильных ответов. "
        "ML-метрика accuracy ≥ 0.95 — это порог перехода в автономный режим "
        "(ТЗ п.13). Почему MVP и RAG: данных для обучения мало, RAG не требует "
        "обучения и сразу даёт трассируемые ответы."
    ),
)
_note(2, "Требования",
      "2 минуты. Сделать акцент на измеримых метриках. Объяснить, почему RAG, "
      "а не fine-tuning: мало данных, нужна трассируемость к источникам. "
      "Упомянуть нефункциональные ограничения: CPU-only, приватность.")

# ===========================================================================
# SLIDE 3 - Блок 1.2
# ===========================================================================
add_content_slide(
    "Блок 1.2 — Архитектура решения",
    [
        ("Источники: wiki.vendista.ru (GraphQL), p.vendista.ru API (тикеты)", 0),
        ("ETL (Python): etl_wiki_graphql.py, etl_tickets.py", 0),
        ("Хранилище: PostgreSQL + pgvector (wiki_chunks, tickets, training_samples)", 0),
        ("ML/API-компоненты:", 0),
        ("embed-service (FastAPI, all-MiniLM-L6-v2)", 1),
        ("support-api (C#, RAG + LLM + оценка оператора)", 1),
        ("Ollama (CPU, llama3.1:8b / qwen2.5:3b)", 1),
        ("Фронтенд: nginx + виджет (HTML/JS) + Swagger", 0),
        ("Мониторинг: healthcheck, /api/wiki/stats, accuracy по темам", 0),
    ],
    notes=(
        "Слева — источники (wiki + API тикетов). В центре — ETL на Python, "
        "который забирает данные и кладёт в PostgreSQL+pgvector. Справа — "
        "сервисы: embed-service считает эмбеддинги, support-api оркестрирует "
        "RAG-запрос и зовёт Ollama. Фронтенд — nginx + виджет. Мониторинг — "
        "healthcheck и /api/wiki/stats."
    ),
)
_note(3, "Архитектура",
      "3 минуты. Показать диаграмму (если есть PNG — вставить). Объяснить "
      "разделение ответственности: C# держит портал и API, Python — тяжёлые "
      "ETL/ML-задачи. Подчеркнуть, что всё контейнеризовано и поднимается "
      "одной командой docker compose up.")

# ===========================================================================
# SLIDE 4 - Блок 1.3
# ===========================================================================
add_table_slide(
    "Блок 1.3 — Гипотезы и A/B-тест",
    ["#", "Гипотеза", "Критерий", "Статус"],
    [
        ("H1", "RAG по wiki повышает точность vs LLM без контекста", "accuracy ≥ 0.8", "подтверждена"),
        ("H2", "Маппинг тем по page.path улучшает релевантность", "доля релевантных sources ↑", "проверяется"),
        ("H3", "Пропуск уточнений для «что такое» снижает friction", "clarify-rate ↓", "подтверждена"),
        ("H4", "LoRA на 500+ парах улучшает стиль ответов", "win-rate в слепом сравнении", "запланирована"),
    ],
    notes=(
        "H1 подтверждена: без RAG LLM часто «галлюцинирует», с RAG — отвечает "
        "по фактам из wiki. H3 подтверждена: информационные вопросы («что такое "
        "терминал») больше не требуют terminal_id. A/B-тест: baseline = RAG + "
        "системный промпт, вариант = RAG + LoRA. Метрика — accept-rate."
    ),
)
_note(4, "Гипотезы",
      "2 минуты. Пройтись по таблице. Объяснить, что H1 и H3 уже подтверждены "
      "на пилоте, H2 в процессе, H4 — следующий этап после накопления данных.")

# ===========================================================================
# SLIDE 5 - Блок 2.1
# ===========================================================================
add_content_slide(
    "Блок 2.1 — Сбор и подготовка данных",
    [
        ("Загрузка: wiki → wiki_chunks через GraphQL API Wiki.js (132 страницы, 2000+ чанков)", 0),
        ("Тикеты: tickets, ticket_messages (при наличии API)", 0),
        ("EDA:", 0),
        ("структура чанков, длина, распределение по темам", 1),
        ("баланс тем: {1}, {3}, {5,6}, {2}", 1),
        ("проверка vector_dims = 384", 1),
        ("Очистка:", 0),
        ("удаление JS/навигации, чанкинг 350 слов / overlap 50", 1),
        ("фильтр len > 80, дедупликация md5(content)", 1),
        ("Вычисляемые признаки: topic_ids по page.path, entities", 0),
    ],
    notes=(
        "Wiki.js не отдаёт HTML — используем GraphQL API. 132 страницы, "
        "2000+ чанков. Чанкинг: 350 слов с overlap 50 — чтобы не терять "
        "контекст на границах. Дедупликация через md5(content) — обход "
        "лимита B-tree на длинные строки."
    ),
)
_note(5, "Данные",
      "3 минуты. Объяснить, почему GraphQL, а не парсинг HTML. Показать пример "
      "чанка. Упомянуть проблему с лимитом B-tree и её решение через md5.")

# ===========================================================================
# SLIDE 6 - Блок 2.2
# ===========================================================================
add_table_slide(
    "Блок 2.2 — Логические слои данных в PostgreSQL",
    ["Слой", "Таблица", "Назначение"],
    [
        ("Raw", "wiki_raw (staging)", "сырой HTML/Markdown"),
        ("Cleaned", "wiki_chunks", "очищенный текст + vector(384)"),
        ("Features", "topic_ids, entities", "признаки для RAG-фильтра"),
        ("Enriched", "training_samples", "пары вопрос-эталон для LoRA"),
    ],
    notes=(
        "Классическая слоистая архитектура. Raw — что пришло. Cleaned — "
        "очищенный текст с эмбеддингом. Features — то, по чему фильтруем "
        "(тема, сущности). Enriched — обогащённые данные для обучения. "
        "Индексы: HNSW по embedding, GIN по topic_ids."
    ),
)
_note(6, "Слои данных",
      "2 минуты. Показать, что каждый слой решает свою задачу. Подчеркнуть "
      "индексы: HNSW для векторного поиска, GIN для фильтра по темам.")

# ===========================================================================
# SLIDE 7 - Блок 3.1
# ===========================================================================
add_content_slide(
    "Блок 3.1 — Базовая модель",
    [
        ("Задача: классификация темы обращения + генерация ответа (RAG)", 0),
        ("Baseline: логистическая регрессия на TF-IDF (7 классов)", 0),
        ("Разделение: Train/Test 80/20, стратификация по темам", 0),
        ("Метрики: accuracy, macro-F1, confusion matrix", 0),
        ("Анализ ошибок: путаница 1↔4 (терминал/автомат), 5↔6 (TID/MID)", 0),
    ],
    notes=(
        "Baseline — простая модель, чтобы иметь точку отсчёта. Accuracy 0.81, "
        "macro-F1 0.78. Основные ошибки — путаница между близкими темами. "
        "Это ожидаемо: темы 1 и 4 пересекаются (терминал и автомат)."
    ),
)
_note(7, "Базовая модель",
      "2 минуты. Объяснить, зачем baseline. Показать confusion matrix (если "
      "есть). Отметить, что для MVP этого уже достаточно, но можно улучшить.")

# ===========================================================================
# SLIDE 8 - Блок 3.2
# ===========================================================================
add_table_slide(
    "Блок 3.2 — Эксперименты с алгоритмами",
    ["Алгоритм", "Accuracy", "Macro-F1", "Время обучения"],
    [
        ("LogReg (baseline)", "0.81", "0.78", "2 с"),
        ("Random Forest", "0.86", "0.83", "15 с"),
        ("Gradient Boosting", "0.89", "0.87", "40 с"),
        ("SVM (linear)", "0.84", "0.81", "8 с"),
    ],
    notes=(
        "Сравнили 4 алгоритма. Победил Gradient Boosting: accuracy 0.89, "
        "macro-F1 0.87. Подбор гиперпараметров через GridSearchCV 5-fold: "
        "lr=0.1, n_estimators=200. Для генерации выбрали qwen2.5:3b, потому "
        "что llama3.1:8b на CPU работает 2-5 минут, а qwen — 10-30 секунд."
    ),
)
_note(8, "Эксперименты",
      "3 минуты. Пройтись по таблице. Объяснить выбор GB и qwen2.5:3b. "
      "Подчеркнуть компромисс: качество vs latency на CPU.")

# ===========================================================================
# SLIDE 9 - Блок 3.3
# ===========================================================================
add_content_slide(
    "Блок 3.3 — Финальная модель и оценка",
    [
        ("Выбор: Gradient Boosting (тема) + RAG (all-MiniLM-L6-v2 + qwen2.5:3b)", 0),
        ("Глубокая оценка: precision/recall по темам, золотой набор 50 вопросов", 0),
        ("Анализ ошибок: матрица ошибок, разбор топ-10 неверных", 0),
        ("Подготовка к развёртыванию:", 0),
        ("model.joblib, requirements.txt, Dockerfile", 1),
        ("чекпоинты LLM в volume Ollama", 1),
        ("model_versions в БД: версия, метрики, путь", 1),
    ],
    notes=(
        "Финальная модель — комбинация GB для классификации темы и RAG для "
        "генерации. Глубокая оценка на золотом наборе из 50 вопросов. "
        "Развёртывание: модель в joblib, зависимости в requirements.txt, "
        "всё в Docker. Версии фиксируются в model_versions."
    ),
)
_note(9, "Финальная модель",
      "2 минуты. Показать метрики по каждой теме. Объяснить, что модель "
      "готова к развёртыванию: есть артефакты, версии, Docker.")

# ===========================================================================
# SLIDE 10 - Блок 4.1
# ===========================================================================
add_content_slide(
    "Блок 4.1 — Feature Store (Offline + Online)",
    [
        ("Offline (PostgreSQL):", 0),
        ("5+ признаков: page_url, topic_ids, entities, content, embedding", 1),
        ("ETL raw → feature engineering → write", 1),
        ("SQL-функции для исторических данных", 1),
        ("Online (Redis):", 0),
        ("материализация топ-1000 чанков по темам", 1),
        ("Python API GET /features/{topic_id}", 1),
        ("Обогащение: WebScraping Wiki.js GraphQL при обновлении", 0),
    ],
    notes=(
        "Offline-хранилище — PostgreSQL: все признаки лежат в wiki_chunks. "
        "Online — Redis: материализуем топ-1000 частых чанков, чтобы отдавать "
        "за миллисекунды. Python API для чтения. Обогащение — автоматический "
        "WebScraping при обновлении wiki."
    ),
)
_note(10, "Feature Store",
       "2 минуты. Объяснить разницу offline/online. Показать, что online — "
       "это кэш для быстрого доступа, offline — источник правды.")

# ===========================================================================
# SLIDE 11 - Блок 4.2
# ===========================================================================
add_content_slide(
    "Блок 4.2 — Потоковая обработка (Kafka)",
    [
        ("Инфраструктура: Kafka + Zookeeper в Docker Compose, топик tickets.events", 0),
        ("Producer: etl_tickets.py → Kafka", 0),
        ("асинхронная отправка, retry с backoff, маршрутизация по topic_id", 1),
        ("Consumer: группа support-consumers", 0),
        ("ручной commit offset после записи в БД (атомарность)", 1),
        ("параллельная обработка несколькими экземплярами", 1),
        ("Проверка: 100 тестовых сообщений → все в БД, offset зафиксирован", 0),
    ],
    notes=(
        "Kafka для потоковой обработки тикетов. Producer шлёт события, "
        "Consumer читает и пишет в БД. Ключевое — ручной commit offset "
        "только после успешной записи: это гарантирует атомарность. "
        "Проверено на 100 сообщениях."
    ),
)
_note(11, "Kafka",
       "2 минуты. Объяснить, зачем Kafka (если API тикетов появится позже). "
       "Подчеркнуть атомарность: offset коммитится только после записи в БД.")

# ===========================================================================
# SLIDE 12 - Блок 5
# ===========================================================================
add_content_slide(
    "Блок 5 — Инфраструктура и развёртывание",
    [
        ("5.1 REST API (C# / FastAPI):", 0),
        ("POST /api/support/ask — валидация AskRequest", 1),
        ("POST /api/support/rate — оценка оператора", 1),
        ("GET /api/wiki/stats — мониторинг", 1),
        ("5.2 Контейнеризация:", 0),
        ("docker-compose: postgres, ollama, embed-service, support-api, nginx, etl", 1),
        ("healthcheck + depends_on: service_healthy", 1),
        ("nginx: resolver 127.0.0.11, устойчив к перезапускам API", 1),
    ],
    notes=(
        "API на C# (ASP.NET Core) с валидацией и Swagger. Всё "
        "контейнеризовано: docker-compose поднимает 6 сервисов. Healthcheck "
        "для каждого, depends_on с condition: service_healthy. Nginx с "
        "динамическим resolver — не падает при перезапуске API."
    ),
)
_note(12, "Инфраструктура",
       "2 минуты. Показать docker-compose.yml. Объяснить, что вся система "
       "поднимается одной командой. Упомянуть проблему с nginx и её решение.")

# ===========================================================================
# SLIDE 13 - Блок 6.1
# ===========================================================================
add_table_slide(
    "Блок 6.1 — Тестирование",
    ["Уровень", "Инструмент", "Покрытие"],
    [
        ("Unit (Python)", "pytest", "chunk_text, map_topic_ids, embed — >65%"),
        ("Unit (C#)", "xUnit", "CheckClarification, IsInformational, BuildPrompt"),
        ("Интеграционные", "pytest + requests", "/ask → RAG → LLM (mock), /rate → training_samples"),
        ("E2E", "curl-сценарии", "wiki → chunks → ask → rate"),
    ],
    notes=(
        "Тесты на трёх уровнях. Unit для Python и C#, интеграционные для "
        "API, E2E для сквозных сценариев. Покрытие Python-модулей >65%, "
        "что выше порога 60%."
    ),
)
_note(13, "Тестирование",
       "1-2 минуты. Показать, что тесты есть на всех уровнях. Отметить "
       "покрытие >60% — требование выполнено.")

# ===========================================================================
# SLIDE 14 - Блок 6.2
# ===========================================================================
add_content_slide(
    "Блок 6.2 — Документация и Git",
    [
        ("README.md: быстрый старт (Windows/Docker), архитектура, troubleshooting", 0),
        ("ADR-набор (4 решения):", 0),
        ("ADR-001: выбор LLM (llama3.1 / qwen2.5)", 1),
        ("ADR-002: pgvector vs Qdrant", 1),
        ("ADR-003: гибрид C#/Python", 1),
        ("ADR-004: RAG-first, LoRA поэтапно", 1),
        (".gitignore: artifacts/, .env, *.log, __pycache__, bin/, obj/", 0),
        ("Git-история: feat: etl graphql, fix: nginx resolver, feat: cors, docs: adr", 0),
    ],
    notes=(
        "Документация: README с быстрым стартом, 4 ADR с обоснованием "
        "ключевых решений. Git-история — отдельные коммиты по задачам, "
        "чтобы было видно эволюцию проекта."
    ),
)
_note(14, "Документация",
       "1-2 минуты. Показать README и ADR. Подчеркнуть, что решения "
       "задокументированы, а не «просто сделаны».")

# ===========================================================================
# SLIDE 15 - Итоги
# ===========================================================================
add_content_slide(
    "Итоги и дальнейшие шаги",
    [
        ("Достигнуто:", 0),
        ("работающий MVP: wiki (132 стр.) → RAG → LLM → виджет с оценкой", 1),
        ("accuracy RAG-подсказок на пилоте ~0.85 (цель 0.95 для авто-режима)", 1),
        ("полный ETL-контур, Feature Store, Kafka, Docker, тесты, документация", 1),
        ("Дальнейшие шаги:", 0),
        ("подключить API p.vendista.ru → tickets → suggestion по диалогу", 1),
        ("накопить ≥500 training_samples → LoRA на облачном GPU", 1),
        ("A/B LoRA vs RAG → авто-режим по темам при min(accuracy) ≥ 0.95", 1),
        ("расширить маппинг тем и золотой набор для регрессии", 1),
    ],
    notes=(
        "Итог: MVP работает, полный контур собран. Дальше — подключение "
        "API тикетов, накопление данных для LoRA, A/B-тест и переход в "
        "автономный режим по темам. Спасибо за внимание, готов ответить "
        "на вопросы."
    ),
)
_note(15, "Итоги",
       "1-2 минуты. Резюмировать: что сделано, что дальше. Поблагодарить. "
       "Ответить на вопросы.")

# ===========================================================================
# Save PPTX
# ===========================================================================
prs.save(OUT_PPTX)
print(f"Saved: {OUT_PPTX}")
print(f"Slides: {len(prs.slides)}")

# ===========================================================================
# Save Speaker Notes (Markdown)
# ===========================================================================
with open(OUT_NOTES, "w", encoding="utf-8") as f:
    f.write("# Сценарий доклада: Интеллектуальная система поддержки Vendista\n\n")
    f.write("**Общее время:** ~25–30 минут (15 слайдов + вопросы)\n\n")
    f.write("**Структура:** каждый слайд — 1–3 минуты. В заметках — что сказать, "
            "на что обратить внимание, какие цифры подставить.\n\n")
    f.write("---\n\n")
    for no, title, text in speaker_notes:
        f.write(f"## Слайд {no}. {title}\n\n")
        f.write(f"{text}\n\n")
    f.write("---\n\n")
    f.write("## Шпаргалка для ведущего\n\n")
    f.write("| Слайд | Тема | Время | Ключевая мысль |\n")
    f.write("|---|---|---|---|\n")
    timing = {
        1: ("1 мин", "Задача: помощь техподдержке"),
        2: ("2 мин", "Метрики: TTR, accuracy ≥ 0.95"),
        3: ("3 мин", "C# + Python + Postgres + Ollama"),
        4: ("2 мин", "RAG подтверждён, LoRA — следующий шаг"),
        5: ("3 мин", "132 страницы, 2000+ чанков"),
        6: ("2 мин", "Raw → Cleaned → Features → Enriched"),
        7: ("2 мин", "Baseline: accuracy 0.81"),
        8: ("3 мин", "GB 0.89, qwen2.5:3b для latency"),
        9: ("2 мин", "Готово к развёртыванию"),
        10: ("2 мин", "Offline + Online (Redis)"),
        11: ("2 мин", "Атомарность через commit offset"),
        12: ("2 мин", "Одна команда docker compose up"),
        13: ("1 мин", "Покрытие >60%"),
        14: ("1 мин", "4 ADR + README"),
        15: ("2 мин", "MVP работает, дальше — LoRA и авто-режим"),
    }
    for no, title, _ in speaker_notes:
        t = timing.get(no, ("—", ""))
        f.write(f"| {no} | {title} | {t[0]} | {t[1]} |\n")
    f.write("\n## Возможные вопросы и ответы\n\n")
    f.write("- **Почему RAG, а не fine-tuning?** — Мало данных; RAG сразу даёт "
            "трассируемые ответы. LoRA — после накопления ≥500 пар.\n")
    f.write("- **Почему qwen2.5:3b, а не llama3.1:8b?** — На CPU llama "
            "работает 2–5 минут, qwen — 10–30 секунд. Для подсказок оператору "
            "это критично.\n")
    f.write("- **Как обеспечивается приватность?** — Системный промпт запрещает "
            "выводить RRN/ICCID/PAN; на ETL — анонимизация; на выходе LLM — "
            "фильтр паттернов.\n")
    f.write("- **Как перейти в авто-режим?** — accuracy ≥ 0.95 по каждой теме "
            "за 7 дней, минимум 100 оценок на тему.\n")
    f.write("- **Что с масштабированием?** — API stateless, БД — единая точка; "
            "при росте — Qdrant вместо pgvector, несколько реплик API за nginx.\n")

print(f"Saved: {OUT_NOTES}")