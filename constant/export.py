"""Export formats and their media type and extension metadata."""

from __future__ import annotations

from enum import StrEnum


class ExportFormat(StrEnum):
    """Supported export formats."""

    json = "json"
    csv = "csv"
    xml = "xml"
    markdown = "markdown"
    pdf = "pdf"


EXPORT_MEDIA_TYPES: dict[ExportFormat, str] = {
    ExportFormat.json: "application/json",
    ExportFormat.csv: "text/csv",
    ExportFormat.xml: "application/xml",
    ExportFormat.markdown: "text/markdown",
    ExportFormat.pdf: "application/pdf",
}

EXPORT_EXTENSIONS: dict[ExportFormat, str] = {
    ExportFormat.json: "json",
    ExportFormat.csv: "csv",
    ExportFormat.xml: "xml",
    ExportFormat.markdown: "md",
    ExportFormat.pdf: "pdf",
}

EXPORT_LABELS: dict[ExportFormat, str] = {
    ExportFormat.json: "JSON",
    ExportFormat.csv: "CSV",
    ExportFormat.xml: "XML",
    ExportFormat.markdown: "Markdown",
    ExportFormat.pdf: "PDF",
}


def normalize_export_format(value: str) -> ExportFormat:
    """Normalize aliases such as `md` to a canonical export format.

    Args:
        value: User-supplied format name.

    Returns:
        The matching export format.

    Raises:
        ValueError: If the value is not a supported format.
    """
    cleaned = value.strip().lower()
    if cleaned in {"md", "markdown", "mdown"}:
        return ExportFormat.markdown
    return ExportFormat(cleaned)
