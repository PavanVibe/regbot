# RegBot

RegBot answers questions about RBI and Basel III banking regulations and shows the exact clause and page behind them. Questions the documents don't cover get a general answer that is clearly labelled, and unrelated questions are sent elsewhere.

**Live demo:** https://regbot-mu.vercel.app (the first question after a quiet spell takes a few seconds longer)

![RegBot answering a KYC question and its follow-up, with sources](docs/screenshot.png)

## Features

- **Cited answers.** Each statement links to its source. Open a citation to read the clause, with the document title and page number.
- **Hybrid search.** Combines meaning-based and keyword search, so exact figures and terms such as "72.5%" count towards the ranking.
- **Section-wise chunks.** Documents are split at their own chapters and clauses, not every few hundred words.
- **Follow-up questions.** Understands "what about low-risk ones?" from the last three questions in the chat, and shows how it read the question.
- **Question checks.** Off-topic messages are not answered. They are redirected, for example to a recipe website.
- **One LLM call per question.** The same call checks the topic, reads follow-ups and writes the answer. Search and the checks on its reply are plain code.
- **Labelled general answers.** RBI and banking questions that the documents don't cover are answered from the LLM's own knowledge, marked as unsourced.
- **Filters.** Limit a question to RBI or Basel documents, or to a range of years.
- **Private history and a daily limit.** Each browser sees only its own questions, and `DAILY_QUESTION_LIMIT` caps how many the app answers per day.
- **Choice of LLM.** Works with Claude or Gemini, whichever API key you provide.

## Tech stack

| Part | Technology |
|---|---|
| Backend | Python 3.11, FastAPI, Pydantic, SQLAlchemy |
| RAG | LangChain, pypdf, sentence-transformers (`all-MiniLM-L6-v2`, runs locally) |
| LLM | Claude or Gemini |
| Database | PostgreSQL 16 with pgvector |
| Frontend | React (Vite), plain CSS |
| Tooling | Docker Compose, pytest |
| Hosting | Vercel, Neon Postgres |

## Architecture

```mermaid
flowchart TB
    subgraph ingestion["Ingestion, once per document"]
        pdf["Regulation PDF"] --> parse["Extract text and bookmarks"]
        parse --> chunk["Split into sections"]
        chunk --> embed["Embed with MiniLM"]
    end

    embed --> db[("PostgreSQL + pgvector")]

    subgraph answering["Answering a question"]
        ui["React UI"] -->|"POST /ask"| search["Hybrid search, top 5 chunks"]
        search --> llm["One call to Claude or Gemini"]
        llm --> check["Check the reply in code"]
        check -->|"sources answer it"| answer["Answer with citations"]
        check -->|"sources do not"| general["Labelled general answer"]
        check -->|"off topic"| redirect["Redirect"]
    end

    db --> search
```

## Setup

You need Docker Desktop and an API key for [Claude](https://platform.claude.com/) or [Gemini](https://aistudio.google.com/apikey).

**1. Create your settings file**

```bash
cp .env.example .env
```

In `.env`, set `POSTGRES_PASSWORD` and either `ANTHROPIC_API_KEY` or `GOOGLE_API_KEY`. If you set both keys, Claude is used unless `LLM_PROVIDER=google`. The file is ignored by Git, so your keys are never committed.

**2. Download the regulations**

Save the PDFs listed in [data/README.md](data/README.md) into `data/raw/`, using the filenames given there. You can start with one or two.

**3. Start the app**

```bash
docker compose up -d --build
```

The first build takes a while because it downloads PyTorch and the embedding model.

**4. Load the documents**

```bash
docker compose exec backend python scripts/ingest.py
```

Files that are already loaded are skipped, so you can run this again after adding more.

**5. Open RegBot**

- App: http://localhost:3000
- API docs: http://localhost:8000/docs

## Example questions

These are real answers from the app, using Gemini 3.5 Flash-Lite.

| Question | Answer | Source |
|---|---|---|
| Within how many days must a bank report a fraud to RBI? | Within 14 days from the date of classification of an incident or account as fraud [1]. | RBI Fraud Risk Management Directions (2026), p. 19 |
| How often must KYC be updated for high-risk customers? | At least once in every two years [1]. | RBI Know Your Customer Directions (2025), p. 42 |
| What about low-risk ones? (follow-up) | Once in every 10 years from the date of opening of the account / last KYC updation [1]. | RBI Know Your Customer Directions (2025), p. 42 |
| Who was the first governor of RBI? | The first Governor of the Reserve Bank of India was Sir Osborne Smith. | None, labelled as a general answer |
| How do I cook biryani? | This is not the right place for that question. RegBot only covers RBI, banking regulation and the Basel standards. For this, try a recipe website. | None |

## How the RAG pipeline works

1. **Extract.** pypdf reads each PDF's text and bookmarks, keeping the page number of every line.
2. **Split by section.** PDF bookmarks mark where sections start. Where they are missing, headings such as "Chapter III" are used instead. Clause numbers must follow a sequence, which stops stray numbers being mistaken for clauses.
3. **Size the chunks.** Each clause becomes one chunk. Very short clauses under the same heading are merged. A clause too long for the embedding model is split at its sub-clauses, and each part repeats the end of the previous one so no context is lost. Separate sections never overlap.
4. **Embed and store.** Each chunk is embedded together with its document title and section path, then saved in PostgreSQL next to a keyword index.
5. **Search.** One SQL query applies the filters and scores every chunk:

   ```
   score = 0.5 × meaning similarity + 0.5 × keyword match
   ```

   Rare words count for more in the keyword match, so "PCFC" matters more than "bank". Common acronyms are spelled out first, so "LCR" also matches "Liquidity Coverage Ratio". The top five chunks scoring at least 0.3 become the sources.
6. **Search follow-ups twice.** "What about low-risk ones?" matches nothing by itself, so a follow-up is searched alone and again joined to the previous question. The first search handles a change of subject, the second a real follow-up, and neither needs the LLM.
7. **Answer.** One LLM call gets the numbered sources, the last three questions and answers, and the new message. It first copies the words from the sources that answer the question, then returns a type (documents, general, off-topic, greeting or not found) and the answer. Document answers may use only the sources and must cite every statement. General answers must not state changing figures such as the repo rate.
8. **Check the reply.** Code removes citations that don't match a source. It rejects a document answer with no valid citation, or whose copied words aren't in the sources. It also rejects general answers when filters are on, and replaces off-topic replies with a fixed redirect. Rejected answers become "I couldn't find this in the loaded regulations".

The confidence label comes from the best search score among the cited sources. It shows how well the source matches the question, not the probability that the answer is correct.

## Evaluation

[`eval_set.json`](backend/eval/eval_set.json) holds 30 questions, two per document, each with the clause that should be found. The evaluation tests search only. It does not grade the wording of the LLM's answers.

> **Provisional results.** The questions were generated from the documents and have not been manually reviewed yet. They were also used while tuning the search, so expect somewhat lower results on new questions.

| Method | Right document in top 5 | Right clause in top 5 | Right clause first | MRR |
|---|---|---|---|---|
| Semantic only | 29/30 (97%) | 26/30 (87%) | 16/30 (53%) | 0.65 |
| **Hybrid** | 29/30 (97%) | **28/30 (93%)** | **21/30 (70%)** | **0.79** |

MRR (mean reciprocal rank) is 1.0 when the right clause always comes first. Results for each question, including the two misses, are in the [full report](backend/eval/report.md).

To run it again after loading all 15 documents:

```bash
docker compose exec backend python eval/run_eval.py
```

## Tests

```bash
docker compose exec backend pytest
```

The 102 tests cover PDF parsing, chunking, ingestion, search filters, reply checks, follow-ups, history, the daily limit and `/ask` with a mocked LLM. They use a separate `regbot_test` database and need no API key.

## API

| Endpoint | Purpose |
|---|---|
| `POST /ask` | Answer a question, with optional filters. Send the same `chat_id` for follow-ups |
| `GET /documents` | List the loaded documents |
| `GET /history` | List this browser's recent questions and answers |
| `GET /health` | Check the API and database |

```bash
curl -X POST http://localhost:8000/ask \
  -H "Content-Type: application/json" \
  -d '{"question": "How often must KYC be updated?", "filters": {"regulator": "RBI", "year_from": 2025}}'
```

## Deployment

The live demo runs as one Vercel project: the React app at `/` and FastAPI under `/api`, with a Neon Postgres database. [vercel.json](vercel.json) holds the setup.

1. Run `vercel link`, then `vercel integration add neon`, which sets `DATABASE_URL`.
2. Add the API key with `vercel env add GOOGLE_API_KEY production --sensitive`.
3. Add `VERCEL_SUPPORT_LARGE_FUNCTIONS` with the value `1`. PyTorch makes the backend about 1.6 GB, which needs Vercel's large functions beta.
4. Load the documents by running the ingestion script locally with Neon's address:

   ```bash
   docker compose exec -e DATABASE_URL="<Neon connection string>" backend python scripts/ingest.py
   ```

5. Run `vercel deploy --prod`.

The Vercel CLI does not skip every file listed in `.gitignore`. [.vercelignore](.vercelignore) keeps `.env` out of the upload, so don't remove it.

## Project structure

```
backend/
  app/
    routers/      API endpoints
    services/     PDF parsing, chunking, embeddings, search, LLM, answers
    models.py     Database tables
  scripts/        Ingestion script
  eval/           Evaluation questions, script and report
  tests/
frontend/
  src/
    pages/        Chat and documents pages
    components/   Chat, citation and filter components
    hooks/        Chat state
data/
  README.md       Documents to download
  raw/            Your PDFs (not committed)
```

## Limitations

- **General answers can be wrong.** They come from the LLM's own knowledge, so check them on rbi.org.in.
- **No user accounts.** History belongs to one browser, through an anonymous cookie. Clearing cookies hides it.
- **No scanned PDFs.** Documents must contain selectable text.
- **Regulations change.** Answers are only as current as the PDFs you load. RegBot is a study project, not legal or compliance advice.
