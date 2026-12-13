"""
NEXUS AI v4.0 — Tool 08: Canonical Document & Presentation Builder.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Generates formatted documents in Markdown, DOCX, PPTX (presentations), and plain text.
Consolidated canonical implementation (merged from t08_document_builder and t25_document_builder).
"""

import json
import logging
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger("nexus.tool.document_builder")


def document_builder(
    format: str = "markdown",
    title: str = "Untitled Document",
    content: Optional[List[Dict[str, Any]]] = None,
    output_path: Optional[str] = None,
    author: str = "NEXUS AI",
    filepath: Optional[str] = None,
    slide_data: Optional[List[Dict[str, str]]] = None,
) -> str:
    """
    Generate formatted documents and presentations in Markdown, DOCX, PPTX, or plain text.

    Use this tool when: The user asks to create a document, report, PowerPoint presentation,
    slideshow, markdown file, or any formatted document output.

    Args:
        format: Output format: "markdown", "docx", "pptx", "text" (aliases: "md", "txt").
        title: Document title (used as document/title-slide heading).
        content: List of content blocks. Each block is a dict with:
                 - "type": "heading", "paragraph", "code", "list", "table", "image"
                 - "level": heading level (1-6, for "heading" type)
                 - "text": text content
                 - "items": list of strings (for "list" type)
                 - "rows": list of lists (for "table" type)
                 - "headers": list of strings (for "table" type)
                 - "code": code string (for "code" type)
                 - "language": language name (for "code" type)
                 - "path": image path (for "image" type)
        output_path: Path where the document will be saved.
        author: Document author name.
        filepath: Optional alias for output_path.
        slide_data: Optional presentation slides list [{"title": "...", "content": "..."}] for PPTX.

    Returns:
        JSON string with keys:
          - success (bool): Whether the document was generated.
          - result (str): Path or confirmation message for the generated file.
          - error (str or null): Error message if failed.
    """
    try:
        target = output_path or filepath
        if not target:
            return json.dumps({
                "success": False,
                "result": None,
                "error": "output_path (or filepath) is required",
            })

        fmt = (format or "markdown").strip().lower()
        if slide_data is not None or str(target).lower().endswith(".pptx"):
            if fmt in ("markdown", "md") and (slide_data is not None or str(target).lower().endswith(".pptx")):
                fmt = "pptx"
        fmt_aliases = {"md": "markdown", "txt": "text", "powerpoint": "pptx", "word": "docx"}
        fmt = fmt_aliases.get(fmt, fmt)

        out = Path(target)
        out.parent.mkdir(parents=True, exist_ok=True)
        blocks = list(content or [])

        if fmt == "markdown":
            return _build_markdown(title, blocks, out)
        if fmt == "text":
            return _build_text(title, blocks, out)
        if fmt == "docx":
            return _build_docx(title, blocks, out, author)
        if fmt == "pptx":
            return _build_pptx(title, blocks, out, author, slide_data=slide_data)
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Unknown format: '{format}'. Valid: markdown, docx, pptx, text",
        })

    except Exception as e:
        logger.error("document_builder error: %s", e, exc_info=True)
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"{type(e).__name__}: {e}",
        })


def _build_markdown(title: str, content: List[Dict[str, Any]], out: Path) -> str:
    """Build a Markdown document."""
    lines = [f"# {title}", ""]

    for block in content:
        block_type = block.get("type", "paragraph")

        if block_type == "heading":
            level = block.get("level", 2)
            lines.append(f"{'#' * level} {block.get('text', '')}")
        elif block_type == "paragraph":
            lines.append(block.get("text", ""))
        elif block_type == "code":
            lang = block.get("language", "")
            lines.append(f"```{lang}")
            lines.append(block.get("code", ""))
            lines.append("```")
        elif block_type == "list":
            for item in block.get("items", []):
                lines.append(f"- {item}")
        elif block_type == "table":
            headers = block.get("headers", [])
            rows = block.get("rows", [])
            if headers:
                lines.append("| " + " | ".join(str(h) for h in headers) + " |")
                lines.append("|" + "|".join("---" for _ in headers) + "|")
            for row in rows:
                lines.append("| " + " | ".join(str(c) for c in row) + " |")
        elif block_type == "image":
            lines.append(f"![{block.get('text', 'image')}]({block.get('path', '')})")

        lines.append("")

    out.write_text("\n".join(lines), encoding="utf-8")
    return json.dumps({"success": True, "result": str(out), "error": None})


def _build_text(title: str, content: List[Dict[str, Any]], out: Path) -> str:
    """Build a plain text document."""
    lines = [title, "=" * len(title), ""]

    for block in content:
        block_type = block.get("type", "paragraph")

        if block_type == "heading":
            level = block.get("level", 2)
            lines.append(f"{'#' * level} {block.get('text', '')}")
        elif block_type == "paragraph":
            lines.append(block.get("text", ""))
        elif block_type == "code":
            lines.append(block.get("code", ""))
        elif block_type == "list":
            for item in block.get("items", []):
                lines.append(f"  - {item}")
        elif block_type == "table":
            for row in block.get("rows", []):
                lines.append("  " + " | ".join(str(c) for c in row))

        lines.append("")

    out.write_text("\n".join(lines), encoding="utf-8")
    return json.dumps({"success": True, "result": str(out), "error": None})


def _build_docx(title: str, content: List[Dict[str, Any]], out: Path, author: str) -> str:
    """Build a DOCX document using python-docx."""
    try:
        from docx import Document
        from docx.shared import Inches, Pt

        doc = Document()
        doc.add_heading(title, 0)
        core_properties = doc.core_properties
        core_properties.author = author
        core_properties.title = title

        for block in content:
            block_type = block.get("type", "paragraph")

            if block_type == "heading":
                level = min(block.get("level", 2), 9)
                doc.add_heading(block.get("text", ""), level)
            elif block_type == "paragraph":
                doc.add_paragraph(block.get("text", ""))
            elif block_type == "code":
                p = doc.add_paragraph()
                run = p.add_run(block.get("code", ""))
                run.font.name = "Courier New"
                run.font.size = Pt(9)
            elif block_type == "list":
                for item in block.get("items", []):
                    doc.add_paragraph(item, style="List Bullet")
            elif block_type == "table":
                headers = block.get("headers", [])
                rows = block.get("rows", [])
                cols = max(len(headers), len(rows[0]) if rows else 1)
                table = doc.add_table(rows=1 + len(rows), cols=cols)
                table.style = "Light Grid Accent 1"
                if headers:
                    for i, h in enumerate(headers):
                        table.rows[0].cells[i].text = str(h)
                for ri, row in enumerate(rows):
                    for ci, cell in enumerate(row):
                        table.rows[ri + 1].cells[ci].text = str(cell)
            elif block_type == "image":
                img_path = block.get("path", "")
                if img_path and Path(img_path).exists():
                    doc.add_picture(img_path, width=Inches(5))

        doc.save(str(out))
        return json.dumps({"success": True, "result": str(out), "error": None})

    except ImportError:
        return json.dumps({
            "success": False,
            "result": None,
            "error": "python-docx not installed. Install with: pip install python-docx",
        })


def _build_pptx(
    title: str,
    content: List[Dict[str, Any]],
    out: Path,
    author: str,
    slide_data: Optional[List[Dict[str, str]]] = None,
) -> str:
    """Build a PPTX presentation using python-pptx (supports both content blocks and slide_data)."""
    try:
        from pptx import Presentation
        from pptx.util import Inches, Pt

        prs = Presentation()

        # Title slide
        title_slide = prs.slides.add_slide(prs.slide_layouts[0])
        title_slide.shapes.title.text = title
        title_slide.placeholders[1].text = f"Generated by {author}"

        if slide_data:
            bullet_layout = prs.slide_layouts[1]
            for sdata in slide_data:
                slide = prs.slides.add_slide(bullet_layout)
                slide.shapes.title.text = sdata.get("title", "Untitled Slide")
                tf = slide.placeholders[1].text_frame
                tf.text = sdata.get("content", "")
                for paragraph in tf.paragraphs:
                    paragraph.font.size = Pt(14)

        for block in content:
            block_type = block.get("type", "paragraph")

            if block_type == "slide":
                slide = prs.slides.add_slide(prs.slide_layouts[1])
                slide.shapes.title.text = block.get("title", block.get("text", "Untitled Slide"))
                tf = slide.placeholders[1].text_frame
                tf.text = block.get("content", "")
                for paragraph in tf.paragraphs:
                    paragraph.font.size = Pt(14)
            elif block_type == "heading":
                slide = prs.slides.add_slide(prs.slide_layouts[1])
                slide.shapes.title.text = block.get("text", "")
            elif block_type == "paragraph":
                slide = prs.slides.add_slide(prs.slide_layouts[2])
                slide.shapes.title.text = block.get("title", "Content")
                slide.placeholders[1].text_frame.text = block.get("text", "")
            elif block_type == "list":
                slide = prs.slides.add_slide(prs.slide_layouts[2])
                slide.shapes.title.text = block.get("title", "List")
                text_frame = slide.placeholders[1].text_frame
                for item in block.get("items", []):
                    p = text_frame.add_paragraph()
                    p.text = f"• {item}"
            elif block_type == "table":
                rows = block.get("rows", [])
                if rows:
                    slide = prs.slides.add_slide(prs.slide_layouts[6])
                    rows_count = len(rows) + 1
                    cols_count = max(len(r) for r in rows)
                    table = slide.shapes.add_table(
                        rows_count, cols_count, Inches(1), Inches(1), Inches(8), Inches(4)
                    ).table
                    headers = block.get("headers", [])
                    if headers:
                        for i, h in enumerate(headers):
                            table.cell(0, i).text = str(h)
                    for ri, row in enumerate(rows):
                        for ci, cell in enumerate(row):
                            table.cell(ri + 1, ci).text = str(cell)

        prs.save(str(out))
        return json.dumps({"success": True, "result": str(out), "error": None})

    except ImportError:
        return json.dumps({
            "success": False,
            "result": None,
            "error": "python-pptx not installed. Install with: pip install python-pptx",
        })
