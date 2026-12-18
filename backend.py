import json
import re
import unicodedata
from collections.abc import Collection
from datetime import date
from pathlib import Path

from ai import get_gemini_reply
from db import (
    DEFAULT_DB_PATH,
    create_session,
    get_document_chunks,
    get_timeline_chunks,
    get_session,
    initialize_database,
    save_document,
    save_message,
)


DATA_DIR = Path(__file__).with_name("data")
CHUNK_SIZE = 600
CHUNK_OVERLAP = 80
MIN_CHUNK_SIZE = 500
MAX_CHUNK_SIZE = 800
MAX_REFERENCE_CONTEXT_CHARS = 16000
MAX_RETRIEVED_CHUNKS = 3
MAX_TIMELINE_EVENTS = 10
REQUIRED_SOURCE_FIELDS = {"id", "title", "citation", "verified_at"}
ALLOWED_SOURCE_FIELDS = REQUIRED_SOURCE_FIELDS | {"source_url"}
DATE_PATTERN = re.compile(
    r"\b(?:January|February|March|April|May|June|July|August|September|"
    r"October|November|December)\s+\d{1,2}(?:,\s+\d{4})?"
    r"|\b\d{1,4}\s+(?:BCE|CE)\b"
    r"|\b(?:17|18|19|20|21|22)\d{2}\b",
    re.IGNORECASE,
)
STOP_WORDS = {
    "a",
    "about",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "did",
    "do",
    "for",
    "from",
    "how",
    "in",
    "is",
    "it",
    "no",
    "of",
    "on",
    "or",
    "the",
    "to",
    "was",
    "were",
    "what",
    "when",
    "where",
    "which",
    "who",
    "why",
    "with",
}


def _validate_period(period: str, supported_periods: Collection[str]) -> str:
    if not isinstance(period, str):
        raise ValueError("Period must be text.")

    period = period.strip()
    if not period or len(period) > 100:
        raise ValueError("Period must contain 1–100 characters.")

    if not isinstance(supported_periods, Collection) or isinstance(
        supported_periods, (str, bytes)
    ):
        raise ValueError("Supported periods must be a collection of period names.")

    if not all(
        isinstance(name, str) and name.strip() for name in supported_periods
    ):
        raise ValueError("Supported periods must contain non-empty names.")

    if not supported_periods:
        raise ValueError("No verified periods are available.")

    if period not in {name.strip() for name in supported_periods}:
        raise ValueError("Selected period is not supported.")

    return period


def start_session(
    period: str,
    supported_periods: Collection[str],
    db_path: str | Path = DEFAULT_DB_PATH,
    user_id: str | None = None,
) -> str:
    period = _validate_period(period, supported_periods)
    return create_session(period, db_path, user_id=user_id)


def _format_assistant_content(response: dict[str, object]) -> str:
    parts = []

    documented_answer = response["documented_answer"]
    if isinstance(documented_answer, str) and documented_answer.strip():
        parts.append(documented_answer.strip())

    fictional_dialogue = response["fictional_dialogue"]
    if isinstance(fictional_dialogue, str) and fictional_dialogue.strip():
        fictional_notice = response["fictional_notice"]
        if not isinstance(fictional_notice, str):
            raise RuntimeError("AI response is missing the fictional dialogue label.")
        parts.append(fictional_notice)
        parts.append(fictional_dialogue.strip())

    timeline = response["timeline"]
    if isinstance(timeline, list):
        for event in timeline:
            if not isinstance(event, dict):
                raise RuntimeError("AI response contains an invalid timeline event.")
            source_ids = event["source_ids"]
            if not isinstance(source_ids, list):
                raise RuntimeError("AI response contains invalid timeline sources.")
            event_text = f"{event['date']} — {event['title']}\n{event['description']}"
            if source_ids:
                event_text += f"\nSources: {', '.join(source_ids)}"
            parts.append(event_text)

    refusal_reason = response["refusal_reason"]
    if isinstance(refusal_reason, str) and refusal_reason.strip():
        parts.append(refusal_reason.strip())

    if not parts:
        raise RuntimeError("AI response contains no displayable content.")
    return "\n\n".join(parts)


def _response_type(response: dict[str, object]) -> str:
    if response["status"] == "refused":
        return "none"

    has_documented_content = bool(response["documented_answer"]) or bool(
        response["timeline"]
    )
    has_fictional_content = bool(response["fictional_dialogue"])
    if has_documented_content and has_fictional_content:
        return "mixed"
    if has_fictional_content:
        return "fictional_dialogue"
    if has_documented_content:
        return "documented_fact"
    return "none"


def _keyword_terms(text: str) -> set[str]:
    return {
        term
        for term in re.findall(r"[a-z0-9]+", text.lower())
        if term not in STOP_WORDS
    }


def _is_timeline_request(question: str) -> bool:
    return bool(_keyword_terms(question) & {"event", "events", "timeline"})


def retrieve_relevant_chunks(
    question: str,
    db_path: str | Path = DEFAULT_DB_PATH,
    limit: int = MAX_RETRIEVED_CHUNKS,
    extra_text: str = "",
) -> list[dict[str, object]]:
    if not isinstance(question, str) or not question.strip():
        raise ValueError("Question must not be empty.")
    if len(question.strip()) > 2000:
        raise ValueError("Question must contain at most 2000 characters.")
    if isinstance(limit, bool) or not isinstance(limit, int) or not 1 <= limit <= 3:
        raise ValueError("Retrieval limit must be between 1 and 3.")
    if not isinstance(extra_text, str):
        raise ValueError("Extra retrieval text must be text.")

    query_terms = _keyword_terms(question) | _keyword_terms(extra_text)
    if not query_terms:
        return []

    ranked_chunks = []
    for chunk in get_document_chunks(db_path):
        text = chunk["text"]
        if not isinstance(text, str):
            raise RuntimeError("A stored reference chunk is not text.")
        score = len(query_terms & _keyword_terms(text))
        if score > 0:
            ranked_chunks.append({**chunk, "score": score})

    ranked_chunks.sort(
        key=lambda chunk: (
            -int(chunk["score"]),
            str(chunk["document_id"]),
            int(chunk["chunk_index"]),
        )
    )
    return ranked_chunks[:limit]


def _format_reference_notes(chunks: list[dict[str, object]]) -> str:
    """Format retrieved evidence within a 16,000-character context limit."""
    sections = []
    used_chars = 0
    for chunk in chunks:
        header = (
            f"Source ID: {chunk['document_id']}\n"
            f"Title: {chunk['title']}\n"
            f"Citation: {chunk['citation']}\n"
            "Note:\n"
        )
        separator = "\n\n" if sections else ""
        available_chars = MAX_REFERENCE_CONTEXT_CHARS - used_chars - len(
            separator
        )
        if available_chars <= len(header):
            break
        text = chunk["text"]
        if not isinstance(text, str):
            raise RuntimeError("A stored reference chunk is not text.")
        section = header + text[: available_chars - len(header)]
        sections.append(section)
        used_chars += len(separator) + len(section)
        if len(section) < len(header) + len(text):
            break
    if not sections:
        raise RuntimeError("Retrieved source metadata exceeds the context limit.")
    return "\n\n".join(sections)


def _validate_response_sources(
    response: dict[str, object],
    chunks: list[dict[str, object]],
    timeline_source_ids: set[str] | None = None,
    timeline_events: list[dict[str, object]] | None = None,
) -> None:
    allowed_sources = {
        str(chunk["document_id"]): {
            "id": str(chunk["document_id"]),
            "title": str(chunk["title"]),
            "citation": str(chunk["citation"]),
        }
        for chunk in chunks
    }
    response_sources = response["sources"]
    if not isinstance(response_sources, list):
        raise RuntimeError("AI response contains invalid sources.")

    response_source_ids = set()
    for source in response_sources:
        if not isinstance(source, dict):
            raise RuntimeError("AI response contains an invalid source.")
        source_id = source.get("id")
        if (
            not isinstance(source_id, str)
            or source_id not in allowed_sources
            or source != allowed_sources[source_id]
        ):
            raise RuntimeError("AI response cited a source that was not retrieved.")
        response_source_ids.add(source_id)

    timeline = response["timeline"]
    if not isinstance(timeline, list):
        raise RuntimeError("AI response contains an invalid timeline.")
    returned_events = timeline_events if timeline_events is not None else []
    exact_returned_events = {
        (
            str(event["date"]),
            str(event["note"]),
            str(event["source_id"]),
        )
        for event in returned_events
        if (
            isinstance(event, dict)
            and isinstance(event.get("date"), str)
            and isinstance(event.get("note"), str)
            and isinstance(event.get("source_id"), str)
        )
    }
    for event in timeline:
        if not isinstance(event, dict):
            raise RuntimeError("AI response contains an invalid timeline event.")
        source_ids = event["source_ids"]
        if (
            not isinstance(source_ids, list)
            or not source_ids
            or any(
                not isinstance(source_id, str)
                or source_id not in response_source_ids
                for source_id in source_ids
            )
        ):
            raise RuntimeError("AI response cited an unverified timeline source.")
        if timeline_source_ids is not None and any(
            source_id not in timeline_source_ids for source_id in source_ids
        ):
            raise RuntimeError("AI response added an event not returned by the tool.")
        if timeline_events is not None:
            event_key = (
                event["date"],
                event["description"],
                source_ids[0] if len(source_ids) == 1 else "",
            )
            if event_key not in exact_returned_events:
                raise RuntimeError(
                    "AI response changed an event not returned by the tool."
                )

    if response["status"] == "answered" and (
        response["documented_answer"] or timeline
    ):
        if not response_source_ids:
            raise RuntimeError("AI response made documented claims without sources.")


def split_into_chunks(
    text: str,
    chunk_size: int = CHUNK_SIZE,
    overlap: int = CHUNK_OVERLAP,
) -> list[str]:
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Source text must not be empty.")
    if not MIN_CHUNK_SIZE <= chunk_size <= MAX_CHUNK_SIZE:
        raise ValueError("Chunk size must be between 500 and 800 words.")
    if not 0 <= overlap < chunk_size:
        raise ValueError("Chunk overlap must be smaller than the chunk size.")

    words = text.split()
    if len(words) < MIN_CHUNK_SIZE:
        raise ValueError("Source notes must contain at least 500 words.")
    if len(words) <= MAX_CHUNK_SIZE:
        return [" ".join(words)]

    chunks = []
    start = 0
    while start < len(words):
        end = min(start + chunk_size, len(words))
        current_overlap = overlap
        if end < len(words) and len(words) - (end - overlap) < MIN_CHUNK_SIZE:
            if len(words) - start <= MAX_CHUNK_SIZE:
                end = len(words)
            else:
                adjusted_end = len(words) - MIN_CHUNK_SIZE + overlap
                if adjusted_end - start >= MIN_CHUNK_SIZE:
                    end = adjusted_end
                else:
                    end = start + MIN_CHUNK_SIZE
                    current_overlap = end - (len(words) - MIN_CHUNK_SIZE)
        chunks.append(" ".join(words[start:end]))
        if end == len(words):
            break
        start = end - current_overlap
    return chunks


def _read_source_file(path: Path) -> tuple[dict[str, str], str]:
    lines = path.read_text(encoding="utf-8").splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError(f"{path.name} must start with a metadata block.")

    try:
        separator = lines.index("---", 1)
    except ValueError:
        raise ValueError(f"{path.name} has no metadata closing marker.") from None

    metadata = {}
    for line in lines[1:separator]:
        if not line.strip():
            continue
        if ":" not in line:
            raise ValueError(f"{path.name} contains an invalid metadata line.")
        key, value = line.split(":", 1)
        key = key.strip()
        if key in metadata:
            raise ValueError(f"{path.name} repeats metadata field {key}.")
        metadata[key] = value.strip()

    if not REQUIRED_SOURCE_FIELDS <= metadata.keys():
        raise ValueError(f"{path.name} is missing required source metadata.")
    if not metadata.keys() <= ALLOWED_SOURCE_FIELDS:
        raise ValueError(f"{path.name} contains unsupported source metadata.")
    if any(not metadata[field] for field in REQUIRED_SOURCE_FIELDS):
        raise ValueError(f"{path.name} contains empty required source metadata.")
    if "source_url" in metadata and metadata["source_url"]:
        if not metadata["source_url"].startswith("https://"):
            raise ValueError(f"{path.name} source_url must use HTTPS.")

    try:
        date.fromisoformat(metadata["verified_at"])
    except ValueError:
        raise ValueError(f"{path.name} verified_at must be an ISO date.") from None

    body = "\n".join(lines[separator + 1 :]).strip()
    if not body:
        raise ValueError(f"{path.name} has no source text.")
    return metadata, body


def load_corpus(
    data_dir: str | Path = DATA_DIR,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, int]:
    data_dir = Path(data_dir)
    source_files = sorted(data_dir.glob("*.txt"))
    if not source_files:
        raise ValueError(f"No source text files found in {data_dir}.")

    documents = []
    document_ids = set()
    for path in source_files:
        metadata, body = _read_source_file(path)
        if metadata["id"] in document_ids:
            raise ValueError(f"Duplicate source ID {metadata['id']} in {data_dir}.")
        document_ids.add(metadata["id"])
        chunks = split_into_chunks(body)
        documents.append((path, metadata, chunks))

    initialize_database(db_path)
    chunk_count = 0
    for path, metadata, chunks in documents:
        file_path = f"{data_dir.name}/{path.name}"
        save_document(
            document_id=metadata["id"],
            title=metadata["title"],
            citation=metadata["citation"],
            source_url=metadata.get("source_url") or None,
            verified_at=metadata["verified_at"],
            file_path=file_path,
            chunks=chunks,
            db_path=db_path,
        )
        chunk_count += len(chunks)

    return {"documents": len(documents), "chunks": chunk_count}


def get_timeline_context(
    period: str,
    db_path: str | Path = DEFAULT_DB_PATH,
) -> dict[str, object]:
    if not isinstance(period, str):
        raise ValueError("Timeline period must be text.")
    if any(unicodedata.category(character) == "Cc" for character in period):
        raise ValueError("Timeline period must not contain control characters.")

    period = period.strip()
    if not period or len(period) > 100:
        raise ValueError("Timeline period must contain 1–100 characters.")

    period_terms = _keyword_terms(period)
    if not period_terms:
        return {"period": period, "events": []}

    candidate_chunks = []
    for chunk in get_timeline_chunks(sorted(period_terms), db_path):
        text = chunk["text"]
        source_id = chunk["document_id"]
        if not isinstance(text, str) or not isinstance(source_id, str):
            raise RuntimeError("A stored timeline source is invalid.")
        candidate_chunks.append((chunk, _keyword_terms(text)))

    named_terms = {term for term in period_terms if not term.isdigit()}
    if any(named_terms & terms for _, terms in candidate_chunks):
        matching_terms = named_terms
    else:
        matching_terms = period_terms

    events = []
    seen_events = set()
    for chunk, chunk_terms in candidate_chunks:
        text = chunk["text"]
        source_id = chunk["document_id"]
        if not matching_terms.intersection(chunk_terms):
            continue

        sentences = re.split(r"(?<=[.!?])\s+", text)
        for sentence in sentences:
            sentence = sentence.strip()
            for match in DATE_PATTERN.finditer(sentence):
                event = {
                    "date": match.group(0),
                    "note": sentence,
                    "source_id": source_id,
                }
                event_key = (event["date"], event["note"], source_id)
                if event_key in seen_events:
                    continue
                seen_events.add(event_key)
                events.append(event)
                if len(events) == MAX_TIMELINE_EVENTS:
                    return {"period": period, "events": events}

    return {"period": period, "events": events}


def answer_question(
    question: str,
    period: str,
    supported_periods: Collection[str],
    session_id: str | None = None,
    db_path: str | Path = DEFAULT_DB_PATH,
    user_id: str | None = None,
) -> dict[str, object]:
    if not isinstance(question, str):
        raise ValueError("Question must be text.")

    question = question.strip()
    if not question or len(question) > 2000:
        raise ValueError("Question must contain 1–2000 characters.")

    period = _validate_period(period, supported_periods)
    if session_id is not None:
        if not isinstance(session_id, str) or not session_id.strip():
            raise ValueError("Session ID must not be empty.")
        session_id = session_id.strip()
        session = get_session(session_id, db_path)
        if session is None:
            raise ValueError("Session was not found.")
        if user_id is not None and session.get("user_id") != user_id:
            raise PermissionError("Session belongs to another user.")
        if session["period"] != period:
            raise ValueError("Selected period does not match the session.")

    prompt = f"Selected historical period: {period}\nQuestion: {question}"
    extra_retrieval_text = period if _is_timeline_request(question) else ""
    retrieved_chunks = retrieve_relevant_chunks(
        question,
        db_path,
        extra_text=extra_retrieval_text,
    )
    if retrieved_chunks:
        reference_notes = _format_reference_notes(retrieved_chunks)
        timeline_events = []
        selected_period = period

        def timeline_tool(requested_period: str) -> dict[str, object]:
            if requested_period.strip() != selected_period:
                raise ValueError(
                    "Timeline tool period must match the selected historical period."
                )
            result = get_timeline_context(requested_period, db_path)
            timeline_events.extend(result["events"])
            return result

        response = get_gemini_reply(
            prompt,
            reference_notes=reference_notes,
            timeline_tool=timeline_tool,
        )
        timeline_source_ids = {
            event["source_id"] for event in timeline_events
        }
        validation_chunks = list(retrieved_chunks)
        if timeline_source_ids:
            validation_chunks.extend(
                chunk
                for chunk in get_document_chunks(db_path)
                if chunk["document_id"] in timeline_source_ids
            )
        _validate_response_sources(
            response,
            validation_chunks,
            timeline_source_ids=timeline_source_ids,
            timeline_events=timeline_events,
        )
    else:
        response = {
            "status": "refused",
            "documented_answer": None,
            "fictional_dialogue": None,
            "fictional_notice": None,
            "timeline": [],
            "sources": [],
            "refusal_reason": (
                "The local reference collection cannot verify this question. "
                "Try a narrower question supported by the available notes."
            ),
        }
    assistant_content = _format_assistant_content(response)
    response_type = _response_type(response)
    sources_json = json.dumps(response["sources"], ensure_ascii=False)

    if session_id is None:
        session_id = create_session(period, db_path, user_id=user_id)

    user_message_id = save_message(
        session_id,
        "user",
        question,
        db_path=db_path,
    )
    assistant_message_id = save_message(
        session_id,
        "assistant",
        assistant_content,
        response_type=response_type,
        sources_json=sources_json,
        db_path=db_path,
    )

    return {
        "session_id": session_id,
        "user_message_id": user_message_id,
        "assistant_message_id": assistant_message_id,
        **response,
    }
