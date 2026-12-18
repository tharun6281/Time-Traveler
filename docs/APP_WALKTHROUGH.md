# Inspected app walkthrough

The screenshots below were inspected on 2026-12-16. They contain sample UI
states only and no API keys or personal information.

## Streamlit Explore / Chat

![Streamlit Explore and Chat screen](../screenshots/streamlit-explore.png)

The inspected screen shows:

- the Time Traveler title and Explore / Chat heading;
- the local-history redeployment warning;
- an empty conversation state;
- the enabled Curated period selector with `Apollo 11` and `1776`;
- the Start a new session button; and
- the question form.

The app loads the checked-in corpus when it starts. Assistant responses are
rendered as separate refusal, documented answer, timeline, fictional dialogue,
and source sections when the corresponding response fields are present.

## FastAPI Swagger UI

![FastAPI Swagger documentation](../screenshots/fastapi-swagger.png)

The inspected Swagger page shows only the implemented routes:

- `POST /api/chat`
- `GET /api/sessions/{session_id}/messages`

The API supports:

- period validation for `Apollo 11` and `1776`;
- session lookup and period matching;
- safe `404`, `422`, `500`, and `503` responses;
- `/docs`, `/redoc`, and `/openapi.json`.
