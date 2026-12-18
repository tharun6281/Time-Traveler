# Coding Agent Rules — Time Traveler

1. Read `docs/SRS.md` and the current prompt before changing code.
2. Keep the implementation simple enough for an III-year CSE student to explain
   line by line. Follow existing names, formatting, and module boundaries.
3. Use Python 3.11+, Streamlit, FastAPI, SQLite, and the Gemini API through the
   approved OpenAI-compatible client. Do not change the required technology.
4. Do not add packages or change dependencies unless the user/team approves
   first. Use only packages already listed in `requirements.txt`.
5. Never hard-code, print, commit, or expose API keys or other secrets. Use
   environment variables locally and deployment secrets in production.
6. Use only public or appropriately licensed sample educational material. Do
   not collect or commit real personal data.
7. Use parameterized SQL for every value. Validate API/tool inputs and keep the
   timeline tool read-only and limited to the approved operation.
8. Keep documented facts, source citations, and fictional dialogue distinct.
   Never invent a citation or silently answer from model memory when retrieval
   finds no evidence.
9. Make only the changes requested by the current prompt and only in files
   named by it. If another file must change, explain why and ask before editing.
10. Preserve unrelated user changes. Do not delete, overwrite, or reformat
    unrelated files.
11. Handle expected errors explicitly. Do not hide broad exceptions, fabricate
    fallback answers, return false success, or include secrets in diagnostics.
12. Add a few focused tests for changed behavior. Run the smallest relevant test
    command and report its exact result; do not claim unrun checks passed.
13. Use comments sparingly and write any necessary comments in plain English.
14. For every build prompt, first explain the plan and wait for the user's
    “yes”. After implementation, explain each change line by line and give exact
    test steps before moving on.
