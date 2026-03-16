"""
DOCX Export — generate formatted Word documents from structured notes.
"""

from __future__ import annotations

import io
from typing import Any
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_PARAGRAPH_ALIGNMENT


def _add_styled_heading(doc: Document, text: str, level: int = 1) -> None:
    """Add a heading with custom styling."""
    heading = doc.add_heading(text, level=level)
    for run in heading.runs:
        run.font.color.rgb = RGBColor(0x0A, 0x19, 0x29)


def _add_keyword_tags(doc: Document, keywords: list[str]) -> None:
    """Add keywords as inline styled tags."""
    if not keywords:
        return
    para = doc.add_paragraph()
    para.paragraph_format.space_before = Pt(6)
    para.paragraph_format.space_after = Pt(12)

    label = para.add_run("Keywords: ")
    label.bold = True
    label.font.size = Pt(10)
    label.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    for i, kw in enumerate(keywords):
        tag = para.add_run(f" {kw} ")
        tag.font.size = Pt(9)
        tag.font.color.rgb = RGBColor(0x1A, 0x73, 0xE8)
        tag.bold = True
        if i < len(keywords) - 1:
            sep = para.add_run("  •  ")
            sep.font.size = Pt(9)
            sep.font.color.rgb = RGBColor(0xAA, 0xAA, 0xAA)


def generate_docx(notes: dict[str, Any]) -> io.BytesIO:
    """
    Generate a formatted .docx file from structured notes.

    Args:
        notes: Structured notes dict with keys: title, topics, full_transcript

    Returns:
        BytesIO buffer containing the .docx file
    """
    doc = Document()

    # ── Style defaults ────────────────────────────────────────────────────
    style = doc.styles["Normal"]
    font = style.font
    font.name = "Calibri"
    font.size = Pt(11)
    font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    # ── Title ─────────────────────────────────────────────────────────────
    title = doc.add_heading(notes.get("title", "Lecture Notes"), level=0)
    title.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    for run in title.runs:
        run.font.color.rgb = RGBColor(0x0A, 0x19, 0x29)
        run.font.size = Pt(26)

    # ── Metadata ──────────────────────────────────────────────────────────
    meta = doc.add_paragraph()
    meta.alignment = WD_PARAGRAPH_ALIGNMENT.CENTER
    meta.paragraph_format.space_after = Pt(20)

    topic_count = notes.get("topic_count", len(notes.get("topics", [])))
    total_kw = notes.get("total_keywords", 0)
    info_run = meta.add_run(f"{topic_count} Topics  •  {total_kw} Keywords")
    info_run.font.size = Pt(10)
    info_run.font.color.rgb = RGBColor(0x77, 0x77, 0x77)
    info_run.italic = True

    doc.add_paragraph("─" * 60)

    # ── Table of Contents ─────────────────────────────────────────────────
    _add_styled_heading(doc, "Table of Contents", level=1)
    topics = notes.get("topics", [])
    for i, topic in enumerate(topics, 1):
        toc_item = doc.add_paragraph(f"{i}. {topic['name']}")
        toc_item.paragraph_format.space_before = Pt(2)
        toc_item.paragraph_format.space_after = Pt(2)
        for run in toc_item.runs:
            run.font.size = Pt(10)
            run.font.color.rgb = RGBColor(0x1A, 0x73, 0xE8)

    doc.add_paragraph("─" * 60)

    # ── Topics ────────────────────────────────────────────────────────────
    for i, topic in enumerate(topics, 1):
        _add_styled_heading(doc, f"{i}. {topic['name']}", level=2)

        if topic.get("description"):
            desc = doc.add_paragraph(topic["description"])
            desc.paragraph_format.space_after = Pt(6)
            for run in desc.runs:
                run.italic = True
                run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)

        # Summary
        if topic.get("summary"):
            summary_paragraphs = topic["summary"].split("\n\n")
            for para_text in summary_paragraphs:
                para_text = para_text.strip()
                if para_text:
                    p = doc.add_paragraph(para_text)
                    p.paragraph_format.space_after = Pt(8)

        # Keywords
        _add_keyword_tags(doc, topic.get("keywords", []))

        # Separator between topics
        if i < len(topics):
            doc.add_paragraph()

    # ── Full Transcript (collapsible-style section) ───────────────────────
    doc.add_page_break()
    _add_styled_heading(doc, "Full Transcript", level=1)

    transcript = notes.get("full_transcript", "")
    if transcript:
        # Split into paragraphs for readability
        paragraphs = transcript.split(". ")
        chunk_size = 5  # sentences per paragraph
        for i in range(0, len(paragraphs), chunk_size):
            text = ". ".join(paragraphs[i: i + chunk_size])
            if not text.endswith("."):
                text += "."
            p = doc.add_paragraph(text)
            p.paragraph_format.space_after = Pt(6)
            for run in p.runs:
                run.font.size = Pt(9)
                run.font.color.rgb = RGBColor(0x55, 0x55, 0x55)

    # ── Save to buffer ────────────────────────────────────────────────────
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer
