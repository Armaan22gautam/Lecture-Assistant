"""
LangGraph multi-node pipeline for lecture processing.

Nodes: asr → relevance → normalize → chunk → topic → summarize → keywords → validate → structure
"""

from __future__ import annotations

import os
import re
import json
import tempfile
from typing import TypedDict, Any
from pathlib import Path

import subprocess

from langgraph.graph import StateGraph, END
from langchain_mistralai import ChatMistralAI

import config


# ═══════════════════════════════════════════════════════════════════════════════
#  State schema
# ═══════════════════════════════════════════════════════════════════════════════

class PipelineState(TypedDict, total=False):
    file_path: str
    raw_transcript: str
    relevant_text: str
    normalized_text: str
    chunks: list[str]
    topics: list[dict[str, Any]]
    summaries: list[dict[str, Any]]
    keywords: list[dict[str, Any]]
    validated: list[dict[str, Any]]
    structured_notes: dict[str, Any]
    error: str | None


# ═══════════════════════════════════════════════════════════════════════════════
#  Helpers
# ═══════════════════════════════════════════════════════════════════════════════

def _get_llm() -> ChatMistralAI:
    return ChatMistralAI(
        model=config.MISTRAL_MODEL,
        api_key=config.MISTRAL_API_KEY,
        temperature=0.3,
        max_tokens=4096,
    )


def _llm_call(prompt: str) -> str:
    """Make a single LLM call and return the text content."""
    llm = _get_llm()
    response = llm.invoke(prompt)
    return response.content.strip()


def _extract_json(text: str) -> Any:
    """Try to extract JSON from LLM output (handles markdown fences)."""
    # Remove markdown code fences
    cleaned = re.sub(r"```(?:json)?\s*", "", text)
    cleaned = cleaned.strip().rstrip("`")
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to find JSON array or object
        match = re.search(r"[\[{].*[\]}]", cleaned, re.DOTALL)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                pass
    return None


# ═══════════════════════════════════════════════════════════════════════════════
#  Pipeline nodes
# ═══════════════════════════════════════════════════════════════════════════════

def asr_node(state: PipelineState) -> dict:
    """Transcribe audio/video file to text using faster-whisper."""
    file_path = state["file_path"]
    ext = Path(file_path).suffix.lower()

    # Convert non-wav formats to wav for whisper using ffmpeg
    audio_path = file_path
    tmp_wav = None
    if ext != ".wav":
        try:
            tmp_wav = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            tmp_wav.close()
            result = subprocess.run(
                ["ffmpeg", "-y", "-i", file_path, "-ar", "16000", "-ac", "1", tmp_wav.name],
                capture_output=True, text=True, timeout=300,
            )
            if result.returncode != 0:
                return {"error": f"Audio conversion failed: {result.stderr[:300]}"}
            audio_path = tmp_wav.name
        except FileNotFoundError:
            return {"error": "FFmpeg not found. Please install FFmpeg and add it to your PATH."}
        except Exception as e:
            return {"error": f"Audio conversion failed: {e}"}

    try:
        from faster_whisper import WhisperModel

        model = WhisperModel(
            config.WHISPER_MODEL_SIZE,
            device=config.WHISPER_DEVICE,
            compute_type=config.WHISPER_COMPUTE_TYPE,
        )
        segments, _info = model.transcribe(audio_path, beam_size=5)
        transcript = " ".join(seg.text for seg in segments).strip()

        if not transcript:
            return {"error": "Transcription produced empty output."}

        return {"raw_transcript": transcript}
    except Exception as e:
        return {"error": f"Transcription failed: {e}"}
    finally:
        if tmp_wav and os.path.exists(tmp_wav.name):
            os.unlink(tmp_wav.name)


def relevance_node(state: PipelineState) -> dict:
    """Filter non-lecture content (ads, off-topic chatter, filler)."""
    if state.get("error"):
        return {}

    transcript = state["raw_transcript"]

    # For short transcripts, skip filtering
    if len(transcript.split()) < 50:
        return {"relevant_text": transcript}

    prompt = f"""You are a lecture content filter. Given the following raw transcript, 
remove any non-lecture content such as advertisements, off-topic chatter, 
repeated filler phrases, or irrelevant tangents. Keep all educational content intact.

Return ONLY the cleaned lecture content, nothing else.

Transcript:
{transcript[:8000]}"""

    try:
        result = _llm_call(prompt)
        return {"relevant_text": result if result else transcript}
    except Exception:
        return {"relevant_text": transcript}


def normalize_node(state: PipelineState) -> dict:
    """Clean text: fix typos, standardize punctuation, remove disfluencies."""
    if state.get("error"):
        return {}

    text = state["relevant_text"]

    prompt = f"""You are a text normalizer for lecture transcripts. Clean the following text:
- Fix obvious typos and grammatical errors
- Standardize punctuation (proper sentence endings, commas)
- Remove speech disfluencies (um, uh, like, you know)
- Maintain the original meaning and technical terms
- Break into proper paragraphs where appropriate

Return ONLY the normalized text.

Text:
{text[:8000]}"""

    try:
        result = _llm_call(prompt)
        return {"normalized_text": result if result else text}
    except Exception:
        return {"normalized_text": text}


def chunk_node(state: PipelineState) -> dict:
    """Split normalized text into overlapping chunks."""
    if state.get("error"):
        return {}

    text = state["normalized_text"]
    words = text.split()
    chunk_size = config.CHUNK_SIZE
    overlap = config.CHUNK_OVERLAP
    chunks = []

    i = 0
    while i < len(words):
        chunk = " ".join(words[i: i + chunk_size])
        chunks.append(chunk)
        i += chunk_size - overlap

    if not chunks:
        chunks = [text]

    return {"chunks": chunks}


def topic_node(state: PipelineState) -> dict:
    """Detect main topics/themes from the chunks."""
    if state.get("error"):
        return {}

    chunks = state["chunks"]
    combined = "\n\n---\n\n".join(chunks[:10])  # Use first 10 chunks max

    prompt = f"""Analyze the following lecture content and identify the main topics or themes discussed.

For each topic, provide:
- "name": A concise topic title
- "description": A one-sentence description
- "chunk_indices": Which chunk numbers (0-indexed) relate to this topic

Return your answer as a JSON array of objects.

Content:
{combined[:8000]}"""

    try:
        result = _llm_call(prompt)
        topics = _extract_json(result)

        if not topics or not isinstance(topics, list):
            topics = [{"name": "Main Content", "description": "Primary lecture content", "chunk_indices": list(range(len(chunks)))}]

        return {"topics": topics}
    except Exception:
        return {"topics": [{"name": "Main Content", "description": "Primary lecture content", "chunk_indices": list(range(len(chunks)))}]}


def summarize_node(state: PipelineState) -> dict:
    """Generate per-topic summaries."""
    if state.get("error"):
        return {}

    topics = state["topics"]
    chunks = state["chunks"]
    summaries = []

    for topic in topics:
        indices = topic.get("chunk_indices", list(range(len(chunks))))
        relevant_chunks = [chunks[i] for i in indices if i < len(chunks)]
        content = "\n\n".join(relevant_chunks) if relevant_chunks else "\n\n".join(chunks)

        prompt = f"""Summarize the following lecture content about "{topic['name']}".
Write a clear, comprehensive summary that captures the key points and explanations.
Use 3-5 paragraphs. Be detailed but concise.

Content:
{content[:6000]}"""

        try:
            summary = _llm_call(prompt)
            summaries.append({
                "topic_name": topic["name"],
                "description": topic.get("description", ""),
                "summary": summary,
                "chunk_indices": indices,
            })
        except Exception as e:
            summaries.append({
                "topic_name": topic["name"],
                "description": topic.get("description", ""),
                "summary": f"Summary generation failed: {e}",
                "chunk_indices": indices,
            })

    return {"summaries": summaries}


def keywords_node(state: PipelineState) -> dict:
    """Extract important keywords per topic."""
    if state.get("error"):
        return {}

    summaries = state["summaries"]
    chunks = state["chunks"]
    keywords_list = []

    for s in summaries:
        indices = s.get("chunk_indices", list(range(len(chunks))))
        relevant_chunks = [chunks[i] for i in indices if i < len(chunks)]
        content = s["summary"] + "\n\n" + "\n".join(relevant_chunks[:3])

        prompt = f"""Extract the most important keywords and key terms from the following 
lecture content about "{s['topic_name']}".

Return a JSON array of strings (5-15 keywords).

Content:
{content[:4000]}"""

        try:
            result = _llm_call(prompt)
            kw = _extract_json(result)
            if not kw or not isinstance(kw, list):
                kw = [s["topic_name"]]
            keywords_list.append({
                "topic_name": s["topic_name"],
                "keywords": kw,
            })
        except Exception:
            keywords_list.append({
                "topic_name": s["topic_name"],
                "keywords": [s["topic_name"]],
            })

    return {"keywords": keywords_list}


def validate_node(state: PipelineState) -> dict:
    """Cross-check summaries against original transcript for accuracy."""
    if state.get("error"):
        return {}

    summaries = state["summaries"]
    transcript_excerpt = state["raw_transcript"][:4000]
    validated = []

    for s in summaries:
        prompt = f"""You are a fact-checker. Compare the following summary against the 
original transcript excerpt. 

If the summary is accurate, return it as-is.
If there are inaccuracies or hallucinations, correct them and return the corrected summary.

Original transcript excerpt:
{transcript_excerpt}

Summary for "{s['topic_name']}":
{s['summary']}

Return ONLY the validated/corrected summary text."""

        try:
            result = _llm_call(prompt)
            validated.append({
                **s,
                "summary": result if result else s["summary"],
            })
        except Exception:
            validated.append(s)

    return {"validated": validated}


def structure_node(state: PipelineState) -> dict:
    """Assemble final structured notes object."""
    if state.get("error"):
        return {}

    validated = state["validated"]
    keywords = state["keywords"]
    transcript = state["raw_transcript"]

    # Merge keywords into topics
    kw_map = {k["topic_name"]: k["keywords"] for k in keywords}

    topics = []
    for v in validated:
        topics.append({
            "name": v["topic_name"],
            "description": v.get("description", ""),
            "summary": v["summary"],
            "keywords": kw_map.get(v["topic_name"], []),
        })

    # Generate a title
    topic_names = ", ".join(t["name"] for t in topics[:5])
    try:
        title = _llm_call(
            f"Generate a concise, descriptive title for a lecture covering these topics: {topic_names}. "
            "Return ONLY the title, nothing else."
        )
    except Exception:
        title = "Lecture Notes"

    structured = {
        "title": title,
        "topics": topics,
        "full_transcript": transcript,
        "topic_count": len(topics),
        "total_keywords": sum(len(t["keywords"]) for t in topics),
    }

    return {"structured_notes": structured}


# ═══════════════════════════════════════════════════════════════════════════════
#  Build the graph
# ═══════════════════════════════════════════════════════════════════════════════

def _should_continue(state: PipelineState) -> str:
    """Route: stop if there's an error, otherwise continue."""
    if state.get("error"):
        return "error"
    return "continue"


def build_pipeline() -> StateGraph:
    """Construct and compile the LangGraph pipeline."""
    graph = StateGraph(PipelineState)

    # Add all nodes
    graph.add_node("asr", asr_node)
    graph.add_node("relevance", relevance_node)
    graph.add_node("normalize", normalize_node)
    graph.add_node("chunk", chunk_node)
    graph.add_node("topic", topic_node)
    graph.add_node("summarize", summarize_node)
    graph.add_node("keywords", keywords_node)
    graph.add_node("validate", validate_node)
    graph.add_node("structure", structure_node)

    # Set entry point
    graph.set_entry_point("asr")

    # Sequential edges with error checking after ASR
    graph.add_conditional_edges("asr", _should_continue, {"continue": "relevance", "error": END})
    graph.add_edge("relevance", "normalize")
    graph.add_edge("normalize", "chunk")
    graph.add_edge("chunk", "topic")
    graph.add_edge("topic", "summarize")
    graph.add_edge("summarize", "keywords")
    graph.add_edge("keywords", "validate")
    graph.add_edge("validate", "structure")
    graph.add_edge("structure", END)

    return graph.compile()


def run_pipeline(file_path: str) -> dict[str, Any]:
    """Run the full pipeline on an audio/video file and return structured notes."""
    pipeline = build_pipeline()
    initial_state: PipelineState = {"file_path": file_path}
    result = pipeline.invoke(initial_state)

    if result.get("error"):
        raise RuntimeError(result["error"])

    return result.get("structured_notes", {})
