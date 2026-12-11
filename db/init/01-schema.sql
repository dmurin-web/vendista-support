CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE IF NOT EXISTS support_topics (
  topic_id int PRIMARY KEY,
  name text NOT NULL,
  required_fields jsonb NOT NULL DEFAULT '[]'::jsonb,
  clarification_template text
);

INSERT INTO support_topics (topic_id, name, required_fields, clarification_template) VALUES
(1, 'Техническая поддержка',
    '["terminal_id","imei","symptom","last_ping_time"]',
    'Для решения вопроса не хватает данных: terminal_id, IMEI, симптомы и время последней связи. Пожалуйста, уточните.'),
(2, 'Прочие', '[]',
    'Пожалуйста, опишите проблему подробнее.'),
(3, 'Проблема с сотовой связью',
    '["rssi","balance","operator","iccid"]',
    'Уточните уровень сигнала (RSSI), баланс SIM, оператора и ICCID.'),
(4, 'Настройка автоматов',
    '["machine_model","address","terminal_id","matrix_version"]',
    'Нужны модель автомата, адрес, ID терминала и версия товарной матрицы.'),
(5, 'Дополнительные ТИДы',
    '["tid","mid","bank","processing"]',
    'Укажите TID, MID, банк-эквайер и процессинг.'),
(6, 'Заведение ТИДов',
    '["client_name","inn","tid","mid"]',
    'Требуется название клиента, ИНН, TID и MID.'),
(7, 'Перенос Терминалов',
    '["old_location","new_location","terminal_id"]',
    'Укажите старое и новое место установки, а также ID терминала.')
ON CONFLICT (topic_id) DO NOTHING;

CREATE TABLE IF NOT EXISTS tickets (
  ticket_id bigint PRIMARY KEY,
  client_id int,
  topic_id int REFERENCES support_topics(topic_id),
  status text,
  auto_response_enabled boolean DEFAULT false
);

CREATE TABLE IF NOT EXISTS ticket_messages (
  message_id bigint PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
  ticket_id bigint REFERENCES tickets(ticket_id),
  sender text NOT NULL CHECK (sender IN ('user','operator','system')),
  content text NOT NULL,
  created_at timestamptz NOT NULL DEFAULT now(),
  system_response_rating jsonb
);
CREATE INDEX IF NOT EXISTS idx_ticket_messages_ticket
  ON ticket_messages (ticket_id, created_at);

CREATE TABLE IF NOT EXISTS wiki_chunks (
  chunk_id bigint PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
  page_url text,
  topic_ids int[],
  entities jsonb,
  content text NOT NULL,
  embedding vector(384),
  UNIQUE (page_url, content)
);
CREATE INDEX IF NOT EXISTS idx_wiki_chunks_embedding
  ON wiki_chunks USING hnsw (embedding vector_cosine_ops);
CREATE INDEX IF NOT EXISTS idx_wiki_chunks_topic
  ON wiki_chunks USING gin (topic_ids);

CREATE TABLE IF NOT EXISTS training_samples (
  sample_id bigint PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
  ticket_id bigint REFERENCES tickets(ticket_id),
  question text,
  context text,
  reference_answer text,
  can_use_for_training boolean DEFAULT false,
  created_at timestamptz DEFAULT now()
);

CREATE TABLE IF NOT EXISTS model_versions (
  version_id bigint PRIMARY KEY GENERATED ALWAYS AS IDENTITY,
  base_model text NOT NULL,
  lora_path text,
  metrics jsonb,
  created_at timestamptz DEFAULT now(),
  is_active boolean DEFAULT false
);

CREATE TABLE IF NOT EXISTS support_config (
  config_key text PRIMARY KEY,
  config_value jsonb NOT NULL
);
INSERT INTO support_config (config_key, config_value) VALUES
  ('auto_mode_enabled', 'false'::jsonb),
  ('current_model_version', 'null'::jsonb),
  ('accuracy_threshold', '0.95'::jsonb)
ON CONFLICT (config_key) DO NOTHING;