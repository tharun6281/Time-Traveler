# Time Traveler — Ordered Coding-Agent Build Prompts

Give these prompts to the coding agent **one at a time**. For every prompt, first
confirm the plan and wait for the user's “yes” before editing. MVP prompts are
marked **MVP** and take priority if the team falls behind. Do not start a later
prompt until the current prompt's test passes and the team understands the
changes. “Under 30 minutes” is the intended implementation-and-check size; keep
each prompt limited to the named files.

## Prompt 1 – Repository setup and README (**MVP**) (Day 2, owner: Team Leader)

**Goal:** Set up the minimal Python project skeleton and write concise local
setup/run instructions without implementing application behavior.

**Files:** `README.md`, `.gitignore`, `.env.example`, `requirements.txt`,
`app.py`, `backend.py`, `db.py`, `ai.py`, `api.py`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Use Python 3.11+, Streamlit, FastAPI, SQLite, and the OpenAI-compatible Gemini
client. Never put a real key in a file. Keep placeholder modules importable.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** Create/activate a Python 3.11+ environment, install only
`requirements.txt`, and run the documented command. The placeholder Streamlit
app opens without error; `.env` and database files are ignored by Git.

**Commit message:** "Set up Time Traveler project skeleton"

## Prompt 2 – Verify Gemini client connection (**MVP**) (Day 2, owner: AI/Prompt Engineer)

**Goal:** Add the smallest safe AI client function and verify one Gemini
OpenAI-compatible chat reply using a key read from the environment.

**Files:** `ai.py`, `.env.example`, `README.md`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Read `.env` locally only through the approved environment-loading approach.
Never print, log, commit, or include the key in exceptions. Use a short temporary
manual check rather than adding an unrelated UI feature.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** With a valid private local key, one short prompt returns non-empty
text. With the key absent/invalid, the check reports a clear safe error without
showing the key. Do not commit `.env`.

**Commit message:** "Add safe Gemini client connectivity check"

## Prompt 3 – Add the grounded system prompt (**MVP**) (Day 2, owner: AI/Prompt Engineer)

**Goal:** Put the approved full Time Traveler system prompt and structured
response contract in `ai.py`, and verify that the client sends it.

**Files:** `ai.py`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Use the system prompt from `docs/SRS.md` without weakening evidence, refusal,
fiction-label, injection, or output rules. Do not implement retrieval yet.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** A mocked request confirms that the complete system message is sent;
a manual request returns the required JSON shape or a clear parsing error.

**Commit message:** "Define grounded Time Traveler AI instructions"

## Prompt 4 – Create the Streamlit explore shell (**MVP**) (Day 2, owner: Frontend & Documentation)

**Goal:** Show the first usable Explore/Chat screen with a curated-period
selector, question field, and empty conversation state.

**Files:** `app.py`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Use Streamlit controls only. Do not add fake AI answers or database behavior.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** Run Streamlit and confirm the screen loads, a period can be selected,
and a blank question gets a visible validation message.

**Commit message:** "Add initial Streamlit explore screen"

## Prompt 5 – Add shared chat backend (**MVP**) (Day 2, owner: Backend & Database)

**Goal:** Implement a small `backend.py` function that validates a question and
period, calls the AI layer, and returns a structured result to the UI.

**Files:** `backend.py`, `ai.py`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Keep orchestration out of `app.py`; no database or RAG yet. Surface provider
errors explicitly and do not return a success-shaped fallback.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** A mocked AI client returns a validated result; blank input is rejected;
an AI exception becomes an explicit safe error.

**Commit message:** "Add reusable chat backend"

## Prompt 6 – Create SQLite schema (**MVP**) (Day 3, owner: Backend & Database)

**Goal:** Initialize the SRS SQLite tables and indexes using an idempotent
database setup function.

**Files:** `db.py`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Use the schema in `docs/SRS.md`, enable foreign keys on each connection, and use
parameterized SQL for values.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** Initialize a temporary database twice; verify all four tables and
indexes exist, foreign keys work, and invalid message roles are rejected.

**Commit message:** "Create SQLite schema for chats and source notes"

## Prompt 7 – Save and load chat history (**MVP**) (Day 4, owner: Backend & Database)

**Goal:** Add parameterized database operations for sessions/messages and show
the current session history in Streamlit.

**Files:** `db.py`, `backend.py`, `app.py`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Store only the SRS fields. Preserve source/fiction labels. Do not claim hosted
history is permanent.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** In a temporary database, create a session, save both message roles,
reload in chronological order, and verify a new session does not show old chat.

**Commit message:** "Persist and display conversation history"

## Prompt 8 – Add document catalogue and chunk loader (**MVP**) (Day 3, owner: Backend & Database)

**Goal:** Load a small set of approved text files and their provenance into the
document and chunk tables.

**Files:** `data/README.md`, `data/*.txt`, `db.py`, `backend.py`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Use only public/appropriately licensed sample material; record source
attribution. Do not fetch arbitrary URLs at runtime. Keep chunks around 500–800
words with about 80 words overlap.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** Load the sample files twice without duplicate document/chunk rows;
verify each chunk maps to a source with citation and stable order.

**Commit message:** "Load cited reference notes into SQLite"

## Prompt 9 – Implement keyword RAG (**MVP**) (Day 3, owner: Backend & Database)

**Goal:** Retrieve up to three relevant positive-scoring note chunks and pass
only those notes and citations to the model.

**Files:** `backend.py`, `db.py`, `ai.py`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Use deterministic keyword scoring, parameterized SQL, and no paid service or
unrelated search. No-match must not fall back to model memory.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** A corpus-backed query returns the expected source among at most three
chunks; unrelated query returns no context and cannot produce an asserted
documented answer.

**Commit message:** "Ground chat answers in local reference notes"

## Prompt 10 – Add the five AI evaluation questions (**MVP**) (Day 3, owner: Team Leader)

**Goal:** Add focused tests for two document-grounded questions, an off-topic
refusal, an injection attempt, and a timeline-tool request.

**Files:** `tests/test_backend.py`, `docs/SRS.md`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Use actual included sample notes and mocked AI/tool behavior for repeatable
automated tests; document any live-provider evaluation separately.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** Run the focused tests; the two grounded cases require valid citations,
the off-topic and injection cases do not leak secrets or fabricate sources, and
the tool case verifies the expected tool invocation.

**Commit message:** "Add core AI grounding evaluation tests"

## Prompt 11 – Implement timeline tool and agent call (**MVP**) (Day 5, owner: AI/Prompt Engineer)

**Goal:** Register the sole `get_timeline_context` Python tool and let the model
call it for a period timeline request.

**Files:** `ai.py`, `backend.py`, `db.py`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Match the tool input/output in `docs/SRS.md`, validate period length/content,
use read-only parameterized queries, and reject all other tool names. Do not
invent events when no matching dated notes exist.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** A mocked tool-call response invokes the function once and returns only
matching source notes; invalid input and empty results are handled safely. Verify
one live provider tool call if credentials are available.

**Commit message:** "Add sourced timeline context tool"

## Prompt 12 – Add FastAPI chat and history endpoints (**MVP**) (Day 5, owner: Backend & Database)

**Goal:** Expose `POST /api/chat` and `GET /api/sessions/{session_id}/messages`
as documented in the SRS, reusing backend functions.

**Files:** `api.py`, `backend.py`, `tests/test_api.py`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Do not duplicate chat orchestration. Validate request sizes/periods and keep
errors safe; include no authentication feature or third endpoint.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** Run FastAPI's local server, use its docs/test client to submit valid
chat and history requests, and verify 404/422 responses for invalid cases.

**Commit message:** "Expose chat and history REST endpoints"

## Prompt 13 – Handle provider, data, and parsing errors (**MVP**) (Day 5, owner: Team Leader)

**Goal:** Make AI timeout/key errors, malformed structured output, invalid
source IDs, and database errors visible without leaking secrets or false success.

**Files:** `ai.py`, `backend.py`, `db.py`, `api.py`, `app.py`, `tests/`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Catch only expected errors; do not hide broad exceptions, log credentials, or
save invalid assistant responses.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** Simulate missing key, timeout, malformed JSON, unknown source ID, and
database error. Each shows/returns an explicit safe error; no fabricated reply
is stored.

**Commit message:** "Handle AI and persistence failures safely"

## Prompt 14 – Polish fact, fiction, and source presentation (**MVP**) (Day 4, owner: Frontend & Documentation)

**Goal:** Render documented answers, citations, timeline events, refusals, and
fictional dialogue as distinct readable sections.

**Files:** `app.py`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Use the response contract; never render model text as raw HTML. Do not add
unrequested visual features.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** Run the app with one factual, one mixed/fictional, one timeline, and
one refusal fixture. Confirm each has the correct visible labels and citations.

**Commit message:** "Clarify sourced facts and fictional dialogue"

## Prompt 15 – Finish setup README and screenshots (**MVP**) (Day 5, owner: Frontend & Documentation)

**Goal:** Document setup, environment secrets, run/test commands, corpus
provenance, API routes, limitations, and add inspected app screenshots.

**Files:** `README.md`, `docs/`, `data/README.md`, `screenshots/`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Use real project behavior only; screenshots must contain sample data and no
secrets or personal information. Do not claim unimplemented features.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** Follow README setup from a clean environment and check every
documented command and endpoint. Inspect screenshots before adding them.

**Commit message:** "Document setup, API, and app walkthrough"

## Prompt 16 – Deploy to Streamlit Community Cloud (**MVP**) (Day 5, owner: Frontend & Documentation)

**Goal:** Deploy the tested Streamlit app from GitHub and configure the Gemini
key using Streamlit Community Cloud secrets.

**Files:** `README.md`, `.streamlit/config.toml` (only if needed)

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Never put secrets in repository files or screenshots. Do not claim FastAPI is
hosted by the Streamlit deployment. Stop and report platform blockers clearly.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** Open the deployed URL in a private browser, complete one grounded
question and one timeline request, check citations, and verify a missing/invalid
secret produces a safe configuration error. Record the deployment URL in
README only after successful verification.

**Commit message:** "Prepare verified Streamlit Community Cloud deployment"

## Prompt 17 – Final security and regression review (**MVP**) (Day 5, owner: Team Leader)

**Goal:** Review the finished diff for exposed keys, unsafe SQL, unsafe rendering,
unvalidated tool input, false citations, and broken MVP tests; make only
release-blocking corrections.

**Files:** Existing application and test files only; list every file before editing

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Do not perform network scanning or access unrelated systems. Do not change
features or weaken tests. Preserve unrelated work and report findings honestly.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** Run all focused tests, scan tracked files for key-like values, inspect
all SQL value interpolation, and repeat the deployed smoke test. Report any
remaining limitation; do not mark a failing check as passed.

**Commit message:** "Review MVP security and release checks"

## Prompt 18 – Prepare the six-day demo script (**MVP**) (Day 6, owner: Team Leader)

**Goal:** Write a short team demo script that shows the complete user journey
and gives each member a code area to explain.

**Files:** `README.md`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
Use the deployed and tested behavior only. Include a backup plan for AI service
failure that does not present fake AI output as live.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** Rehearse a 5–7 minute demo: choose a period, ask a cited question,
show fact/fiction distinction, invoke timeline tool, inspect saved history and
API docs, then have all four members explain their part.

**Commit message:** "Add workshop demo and handoff script"

## Prompt 19 – Optional additional curated period (Could) (Day 6, owner: AI/Prompt Engineer)

**Goal:** Add one more well-sourced historical period only if the Day 5 MVP is
frozen, deployed, and all MVP tests pass.

**Files:** `data/*.txt`, `data/README.md`, `tests/test_backend.py`, `README.md`

**Rules:** Follow `AGENTS.md`; no new packages unless listed; keep code simple.
This is optional and must be skipped if any MVP check is incomplete. Use only
appropriately licensed material and preserve attribution.

**First:** Explain your plan and wait for my "yes".

**After:** Explain every change line by line, and tell me exactly how to test it.

**Test:** Reload the corpus, ask one grounded question about the new period, and
verify that citations resolve and all existing MVP tests still pass.

**Commit message:** "Add one reviewed historical period"
