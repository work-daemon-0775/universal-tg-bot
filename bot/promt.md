
Assume you are an experienced Python developer who must design and implement a Telegram bot according to the following requirements.  
You need to provide:

1. Project architecture (directory and file structure).
2. Database schema (PostgreSQL) with table descriptions.
3. `graph.yaml` format (with an example file).
4. Example configuration for `Dockerfile` and `docker-compose.yml`.
5. Bot source code (Python) with comments.
6. A run/deployment guide.

Write the code fully, without omissions or `...`. You may use only publicly available libraries installable via `pip`.

---

### 1. General bot requirements

- The bot is written in Python (version 3.10 or higher).
- There is exactly **one Telegram bot** (one token).
- The bot works only in **private 1:1 chats** with a user.  
  All messages from groups, channels, etc. can be ignored.
- The update retrieval method: **long polling or webhook — at your discretion**.  
  If you choose a webhook, show how to deploy this in docker-compose (e.g., with nginx or another solution), but you may choose the simpler long polling option as well.

---

### 2. Bot logic and scenario graph

The bot works based on a scenario described as a directed dialogue graph.

1. The **graph is defined in the `graph.yaml` file**.
2. A **graph node** is a dialogue state:
   - It has a unique `id`.
   - It contains the bot’s response text (can be multi-line).
   - It may optionally contain a list of buttons (transition options).
3. A **graph edge** is a transition between nodes:
   - Implemented as a button that the user sees and presses.
   - Each button has:
     - `text` — the button label;
     - `next_node_id` — the id of the next node.
4. There must be a **clearly defined start node** (for example, `start_node_id` in the root of `graph.yaml`).
5. On `/start`:
   - The user is moved to the start node of the scenario.
   - They receive the corresponding text and buttons.

**Requirements for `graph.yaml` format:**

- Clearly describe the format and provide a working example file that:
  - has at least 4–5 nodes,
  - includes a branching via buttons,
  - includes a terminal node without buttons.

---

### 3. Scenarios and daily limit

In this specification, a “scenario” means a **full run from the start node to one of the terminal nodes**, after which:

- The user has “completed” that run.
- To start a new run, the user must initiate the scenario again (for example, via `/start` or a special button that you provide).

**Daily limit:**

- The limit is set via an environment variable (e.g. `DAILY_SCENARIO_LIMIT`).
- The **limit applies not to the number of messages, but to the number of completed scenario runs per day** for a single user.
- You may count the day either in UTC or `Europe/Moscow` — choose one and document it explicitly.
- If the user has exceeded the limit:
  - When they attempt to start a new scenario (e.g. `/start`), the bot must send a polite message about the limit being exceeded and must not start a new run.
- Messages that **do not belong to a scenario run** (e.g. commands like `/help` or technical messages outside the graph) **must not consume** the limit.  
  In the code, clearly define what exactly is considered “a new scenario run”.

Propose and implement a simple model for user state:

- How the user’s current node in the graph is stored.
- How you determine that a “scenario run is completed”.
- How the number of completed runs per day is counted.

---

### 4. User handling and logging

#### 4.1. Storing user information

On the first `/start` and on subsequent interactions if data isn’t present yet, the `users` table must store **the maximum available information** about the user:

- `telegram_user_id`
- `username`
- `first_name`
- `last_name`
- `language_code`
- date/time of the first `/start`
- date/time of the last interaction

On repeated `/start`:

- Update the user’s current data (username, names, language).
- Decide whether to reset previous scenario progress or not.  
  **Implement it so that `/start` always starts the scenario from the beginning** (a new run).

#### 4.2. Logging all messages

The `messages` table logs **the entire dialogue between the user and the bot**, i.e.:

- all incoming messages from the user:
  - text,
  - photo,
  - document,
  - voice,
  - and any other Telegram message types (at least at basic-attribute level),
- all outgoing messages from the bot to the user.

At minimum for each message:

- unique record id,
- `user_id` (foreign key to `users`),
- `direction` (incoming/outgoing),
- `telegram_message_id`,
- `message_type` (text/photo/document/voice/etc),
- content/description (text, file_id, etc.),
- timestamp,
- when applicable — `node_id` of the graph node in whose context the message occurred.

Design the table so that it is possible to reconstruct the full conversation later.

---

### 5. Admin notifications

- An environment variable (e.g. `ADMIN_CHAT_IDS`) stores a **list of admin chat_ids** (comma-separated).
- The bot must **send admins the user’s full conversation with the bot in a final report format**, meaning:

  1. When a user **completes a scenario run** (reaches a terminal node), the bot generates a final report of the dialogue:
     - who the user is (id, username, first_name/last_name),
     - start and end date/time of the run,
     - sequence of steps/messages by the user and the bot.
  2. This report is sent to each admin (each `chat_id` from the list) in a convenient text format (Markdown formatting is acceptable).

- Important:  
  The conversation is stored in the DB in any case; sending to admins is an additional feature.

---

### 6. Database and infrastructure

We use **PostgreSQL**.

1. The database runs in a **separate container** in `docker-compose.yml`.
2. `docker-compose.yml` must also include a container for **pgAdmin 4** for convenient DB inspection.
3. There must be a separate `Dockerfile` for the Python application (the bot).
4. All DB connection parameters are set via env variables:
   - `DB_HOST`
   - `DB_PORT`
   - `DB_NAME`
   - `DB_USER`
   - `DB_PASSWORD`
5. Configure `docker-compose.yml` so that:
   - the bot service depends on the DB service,
   - PostgreSQL uses a volume for data persistence,
   - pgAdmin uses a volume for its configuration.
6. Propose and implement a DB migration strategy:
   - this can be `alembic`, or a simple initialization script that runs on startup, but using a standard migration approach is preferred.

Describe and implement the **DB schema**, at minimum:

- `users` — users,
- `messages` — all messages (incoming/outgoing),
- `sessions` or similar — to track scenario runs (start/end, status, and for counting limit),
- optionally — a table for graph storage (though the graph is defined in `graph.yaml`, so logs and users may be enough).

---

### 7. Environment-based configuration

Define and use the following environment variables:

- `TELEGRAM_BOT_TOKEN` — bot token.
- `DAILY_SCENARIO_LIMIT` — integer: maximum number of full scenario runs per user per day.
- `ADMIN_CHAT_IDS` — comma-separated list of admin chat_ids.
- `DB_HOST`, `DB_PORT`, `DB_NAME`, `DB_USER`, `DB_PASSWORD` — DB parameters.
- Optionally:
  - `TZ` — time zone.
  - `LOG_LEVEL` — logging level.

Define the behavior:

- what happens if `DAILY_SCENARIO_LIMIT` is not set or is invalid (e.g. use a default value),
- what happens if `ADMIN_CHAT_IDS` is empty (in that case, admin notifications are disabled).

---

### 8. Technical implementation details

1. Choose and clearly specify a Telegram library:
   - for example, `aiogram` or `python-telegram-bot`.
2. Organize the code into modules:
   - `config` — env handling,
   - `db` — models/migrations/connection,
   - `bot` — Telegram update handlers,
   - `graph` — loading and working with `graph.yaml`,
   - `services` — logic for limits, sessions, report generation for admins.
3. On application startup:
   - load configuration,
   - connect to the DB,
   - run migrations/initialization,
   - read `graph.yaml` and validate it (e.g. ensure that all `next_node_id` values refer to existing nodes).
4. On critical errors (cannot connect to DB, invalid `graph.yaml`):
   - the application must **terminate gracefully** instead of continuing in a broken state.

---

### 9. Error handling and unexpected input

- If the user sends something **off-scenario** (e.g. text when a button selection is expected):
  - the bot may:
    - ask the user to use buttons, or
    - treat free text in some fallback way — choose an approach and document it in code and comments.
- All supported Telegram message types that you log must at least:
  - be stored in the DB (with all available relevant fields),
  - not break the scenario logic.
- Provide basic logging of errors and bot activity (via standard `logging`).

---

### 10. Expected output

Your answer must include:

1. **Project structure** (tree of folders and files).
2. **Full example of `graph.yaml`**.
3. **DB schema**:
   - description of tables, fields, and relationships,
   - SQL or declarative models (e.g., SQLAlchemy).
4. **Full application code**:
   - configuration,
   - DB connection,
   - graph loading/validation,
   - Telegram message/command/button handlers,
   - scenario and limit logic,
   - dialogue report generation and sending to admins.
5. Application **`Dockerfile`**.
6. **`docker-compose.yml`** with services:
   - bot,
   - PostgreSQL,
   - pgAdmin 4.
7. **Run/deployment guide**:
   - which env variables must be set,
   - which commands to run (e.g., `docker-compose up --build`),
   - how to access pgAdmin,
   - how to test the bot.

Make everything **as self-contained as possible**: after copying the files and setting environment variables, everything should build and run without further modifications.
