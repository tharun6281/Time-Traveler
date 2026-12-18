# Time Traveler

Time Traveler is a Python 3.11+ educational history prototype using Streamlit,
FastAPI, SQLite, and Gemini through an OpenAI-compatible client. Answers use
simple keyword retrieval over a small set of reviewed local source notes.

The baseline is a workshop application, not a scholarly archive or a permanent
hosted service. History is stored in a local SQLite database and may be lost
when deployment storage is reset.

## Requirements

- Python 3.11 or newer
- Streamlit
- FastAPI
- Uvicorn
- OpenAI-compatible Python client
- A private Gemini API key for live AI replies

Create and activate a virtual environment:

```bash
python3.11 -m venv .venv
source .venv/bin/activate
```

On Windows, use `py -3.11 -m venv .venv` and
`.venv\Scripts\activate` instead.

Install only the project dependencies:

```bash
python -m pip install -r requirements.txt
```

## Configure a local Gemini key

The key is optional for empty-retrieval refusals and API/schema testing, but
required for provider-backed chat replies.

Copy the example and replace the placeholder privately:

```bash
cp .env.example .env
```

In macOS/Linux, `.env` is loaded automatically if present, or you can load it into the current shell:

```bash
set -a
source .env
set +a
```

On Windows PowerShell, set the values separately:

```powershell
$env:GEMINI_API_KEY=""
$env:GEMINI_MODEL="gemini-3.5-flash-lite"
```

Never commit `.env`, print the key, or place it in source or screenshots.
`.env` and SQLite database files are ignored by Git.

## Load the reviewed corpus

Initialize or refresh the SQLite catalogue and chunks:

```bash
python -c "import backend; print(backend.load_corpus())"
```

The command reads only checked-in files from `data/`. It loads twenty documents
and twenty-one chunks. Loading again updates the existing rows without
duplicating documents or chunks.

## Run the Streamlit app

Start the app:

```bash
streamlit run app.py
```

Open the local URL printed by Streamlit, normally `http://localhost:8501`.

The Streamlit shell shows the Explore/Chat layout and blank conversation state
until a period is selected. It supports the reviewed `Apollo 11`, `1776`,
`Ancient Period` (`3000 BCE – 500 CE`), `Industrial Period`
(`1760 CE – 1900 CE`), `Modern Historical Period` (`1900 CE – 2000 CE`),
`Future Period` (`2000 CE onwards / Speculative`), `India 2050`, `India 2100`,
`India 2200`, `Tirumala Venkateswara Temple`, `Ayodhya Kingdom`,
`Mithila Kingdom`, `Chitrakoot Forest`, `Panchavati`, `Kishkindha Kingdom`,
`Rameswaram and Ram Setu`, `Lanka Kingdom`, `Rama Pattabhishekam`,
`Indian Freedom Struggle` (`1857–1947 CE`), and `Independence in 1947`
(`1947–2000 CE`) periods, loads the checked-in corpus at startup, and separates
documented answers, timelines, fictional dialogue, refusals, and citations.

## Run the FastAPI server

Start the API separately:

```bash
uvicorn api:app --reload
```

Open `http://127.0.0.1:8000/docs` for Swagger UI or
`http://127.0.0.1:8000/redoc` for ReDoc.

Supported chat periods are `Apollo 11`, `1776`, `Ancient Period`,
`Industrial Period`, `Modern Historical Period`, `Future Period`, `India 2050`,
`India 2100`, `India 2200`, `Tirumala Venkateswara Temple`, `Ayodhya Kingdom`,
`Mithila Kingdom`, `Chitrakoot Forest`, `Panchavati`, `Kishkindha Kingdom`,
`Rameswaram and Ram Setu`, `Lanka Kingdom`, `Rama Pattabhishekam`,
`Indian Freedom Struggle`, and `Independence in 1947`.

Send an authenticated chat request (after calling `/api/auth/register` or
`/api/auth/login` with your username/email and password to obtain a Bearer
token):

```bash
curl -X POST http://127.0.0.1:8000/api/chat \
  -H "Authorization: Bearer <access_token>" \
  -H "Content-Type: application/json" \
  -d '{"question":"Where did Apollo 11 land?","period":"Apollo 11","session_id":null}'
```

Read a session history by replacing `<session_id>`:

```bash
curl -H "Authorization: Bearer <access_token>" \
  http://127.0.0.1:8000/api/sessions/<session_id>/messages
```

The API returns `401` when Bearer authentication or login credentials are
missing/invalid, `403` when accessing another user's session, `404` for
unsupported periods or unknown sessions, `422` for invalid fields or a
mismatched session period, `503` for provider or malformed AI responses, and
`500` for database or stored-history failures. Error details do not include the
API key or private database text.

## Run tests

Run the focused backend and API tests:

```bash
python -m unittest discover -s tests -p 'test_*.py' -v
```

Compile the Python files:

```bash
python -m py_compile ai.py auth.py backend.py db.py api.py app.py tests/test_auth.py tests/test_backend.py tests/test_api.py
```

Live Gemini verification is optional and requires a valid private key. A live
check is not required for the repeatable mocked test suite.

## Streamlit Community Cloud deployment

Deployment has not been completed from this workspace. The local folder is not
a Git repository and does not have a GitHub remote, so it cannot currently be
deployed from GitHub. The UI now supports both reviewed periods, but deployed
grounded and timeline browser verification still requires GitHub/Streamlit
access and a private Gemini key.

Before deployment, push this project to a GitHub repository and ensure the
repository is public or that the Streamlit account can access it privately.
Do not commit `.env`, SQLite files, secrets, screenshots, or sample personal
data.

When the Git/Streamlit blockers are resolved:

1. Open Streamlit Community Cloud and create an app.
2. Select the GitHub repository, branch, and `app.py` as the main file.
3. Add this in the app's Secrets settings:

```toml
GEMINI_API_KEY = "replace-with-your-private-key"
GEMINI_MODEL = "gemini-3.5-flash-lite"
```

4. Deploy the app and open the resulting URL in a private browser.
5. Verify one grounded answer and one timeline request only after the
   Streamlit period selector is connected to reviewed periods.
6. Check source citations and confirm that missing or invalid secrets produce
   the application's safe configuration error.
7. Add the verified URL to this README only after those checks pass.

The deployment reads the key through the Gemini client. No key is stored in
this repository or in deployment screenshots.

FastAPI is local-development software in this baseline. Streamlit Community
Cloud does not provide the separate Uvicorn/FastAPI service unless it is
deployed and configured independently. Do not describe the Streamlit URL as
hosting the FastAPI routes.

## Corpus provenance

The sample sources are original educational summaries rather than copied
passages. Attribution and file-format details are in `data/README.md`. The
loader reads checked-in text files only; it does not fetch URLs at runtime.

## Limitations

- Keyword RAG is deterministic and does not perform unrestricted web search.
- Answers require retrieved source chunks; an unrelated question is refused
  rather than answered from model memory.
- Hosted or redeployed storage may lose the SQLite database.
- This prototype uses built-in local SQLite accounts with username/email
  login and registration and has no uploads or analytics.
- Fictional dialogue is separate from documented facts and must be labelled.

## Six-day demo script

Target duration: 5–7 minutes. Run from the project directory and open both
local Swagger UI and the Streamlit app before the audience joins.

1. **Opening — Team Leader, 30 seconds:** Introduce Time Traveler as an
   educational history prototype. State that answers are limited to reviewed
   local notes and that the SQLite history is not permanent.
2. **Backend and retrieval — Backend & Database, 60 seconds:** Run
   `python -c "import backend; print(backend.load_corpus())"` and show the
   result of two documents and three chunks. Explain that keyword RAG returns
   at most three cited chunks and refuses unrelated questions.
3. **API walkthrough — Backend & Database, 60 seconds:** Open
   `http://127.0.0.1:8000/docs`. Show `POST /api/chat` and
   `GET /api/sessions/{session_id}/messages`. Identify the `404`, `422`,
   `500`, and `503` safety paths without presenting example secrets.
4. **Grounded question — AI/Prompt Engineer, 60 seconds:** In a live Gemini
   demo, only if the private key is valid, use the API or an enabled UI period
   to ask, "Where did Apollo 11 land?" Point out the source citation and explain
   that off-topic or unsupported requests do not fall back to model memory.
   The timeline question, "Create a timeline for Apollo 11," should be shown
   only as a grounded tool result.
5. **Fact and fiction — Frontend & Documentation, 45 seconds:** Explain that
   documented facts, source references, and generated fictional dialogue are
   separate response fields. Show the walkthrough or the labelling contract,
   but do not claim a live fiction example has been generated unless one has
   been inspected.
6. **History and persistence — Frontend & Documentation, 45 seconds:** Open
   saved history in Swagger or SQLite-backed UI and explain chronological
   session storage. Do not claim hosted history is permanent.
7. **Tests and handoff — Team Leader, 60 seconds:** Run
   `python -m unittest discover -s tests -p 'test_*.py' -v`. Identify these
   four speaking areas:
   - **AI/Prompt Engineer:** prompt, provider errors, citations, and timeline
     tool.
   - **Backend & Database:** retrieval, SQLite, and API orchestration.
   - **Frontend & Documentation:** Streamlit UI, screenshots, and setup notes.
   - **Team Leader:** scope, test result, limitations, and release decisions.

### Demo fallback

If Gemini is unavailable or the key is missing or invalid, do not present a
mocked answer as live. Instead:

- show the safe missing-key or provider-error message;
- run the documented unit suite and explain that AI, tool, and persistence
  behavior is covered with mocks;
- show the inspected Streamlit and Swagger screenshots;
- demonstrate an unrelated-question refusal or malformed-response test; and
- state that deployment is still blocked until GitHub/Streamlit setup is
  complete.

The backup therefore demonstrates real application behavior or test evidence,
not invented AI output.

## Documentation and screenshots

- Software requirements: `docs/SRS.md`
- Build sequence: `docs/BUILD_PROMPTS.md`
- App walkthrough: `docs/APP_WALKTHROUGH.md`
- Inspected screenshots:
  - `screenshots/streamlit-explore.png`
  - `screenshots/fastapi-swagger.png`
