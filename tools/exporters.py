"""Export weather payloads as JSON, CSV, XML, Markdown, and PDF."""

from __future__ import annotations

import csv
import io
import json
import xml.etree.ElementTree as ET
from typing import Any
from xml.sax.saxutils import escape as xml_escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from util.text import escape_markdown_cell

CSV_COLUMNS = [
    "record_id",
    "location_query",
    "resolved_name",
    "country",
    "admin1",
    "latitude",
    "longitude",
    "elevation_m",
    "timezone",
    "start_date",
    "end_date",
    "notes",
    "created_at",
    "updated_at",
    "refreshed_at",
    "current_observed_at",
    "current_temperature_c",
    "current_apparent_c",
    "current_humidity",
    "current_precipitation_mm",
    "current_wind_speed_kmh",
    "current_weather_code",
    "us_aqi",
    "european_aqi",
    "pm2_5",
    "pm10",
    "date",
    "temp_max_c",
    "temp_min_c",
    "temp_mean_c",
    "precipitation_mm",
    "weather_code",
    "weather_description",
    "sunrise",
    "sunset",
]


def export_json(payload: dict[str, Any]) -> bytes:
    """Serialize the export payload as pretty JSON."""
    return json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")


def export_csv(payload: dict[str, Any]) -> bytes:
    """Serialize the payload as one CSV row per day.

    Args:
        payload: Canonical export payload.

    Returns:
        UTF-8 encoded CSV content.
    """
    record = payload["record"]
    current = record["current"]
    air = record["air_quality"]
    # Emit one metadata row even when the record has no daily observations.
    days = record["daily"] or [{}]

    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=CSV_COLUMNS, extrasaction="ignore", lineterminator="\n")
    writer.writeheader()

    for day in days:
        writer.writerow(
            {
                "record_id": record["id"],
                "location_query": record["location_query"],
                "resolved_name": record["resolved_name"],
                "country": record["country"],
                "admin1": record["admin1"],
                "latitude": record["latitude"],
                "longitude": record["longitude"],
                "elevation_m": record["elevation"],
                "timezone": record["timezone"],
                "start_date": record["start_date"],
                "end_date": record["end_date"],
                "notes": record["notes"],
                "created_at": record["created_at"],
                "updated_at": record["updated_at"],
                "refreshed_at": record["refreshed_at"],
                "current_observed_at": current["observed_at"],
                "current_temperature_c": current["temperature_c"],
                "current_apparent_c": current["apparent_c"],
                "current_humidity": current["humidity"],
                "current_precipitation_mm": current["precipitation_mm"],
                "current_wind_speed_kmh": current["wind_speed_kmh"],
                "current_weather_code": current["weather_code"],
                "us_aqi": air["us_aqi"],
                "european_aqi": air["european_aqi"],
                "pm2_5": air["pm2_5"],
                "pm10": air["pm10"],
                "date": day.get("date"),
                "temp_max_c": day.get("temp_max_c"),
                "temp_min_c": day.get("temp_min_c"),
                "temp_mean_c": day.get("temp_mean_c"),
                "precipitation_mm": day.get("precipitation_mm"),
                "weather_code": day.get("weather_code"),
                "weather_description": day.get("weather_description"),
                "sunrise": day.get("sunrise"),
                "sunset": day.get("sunset"),
            }
        )

    return output.getvalue().encode("utf-8")


def export_xml(payload: dict[str, Any]) -> bytes:
    """Serialize the payload as indented XML.

    Args:
        payload: Canonical export payload.

    Returns:
        UTF-8 encoded XML content with a declaration.
    """
    record = payload["record"]
    current = record["current"]
    air = record["air_quality"]

    root = ET.Element("weatherExport")
    metadata = ET.SubElement(root, "metadata")
    _add_text(metadata, "generatedAt", payload["generated_at"])
    _add_text(metadata, "application", payload["application"])
    _add_text(metadata, "owner", payload["owner"])

    record_element = ET.SubElement(root, "record", {"id": str(record["id"])})
    location = ET.SubElement(record_element, "location")
    for key in (
        "location_query",
        "resolved_name",
        "country",
        "admin1",
        "latitude",
        "longitude",
        "elevation",
        "timezone",
    ):
        _add_text(location, key, record[key])

    _add_text(record_element, "startDate", record["start_date"])
    _add_text(record_element, "endDate", record["end_date"])
    _add_text(record_element, "notes", record["notes"])
    _add_text(record_element, "createdAt", record["created_at"])
    _add_text(record_element, "updatedAt", record["updated_at"])
    _add_text(record_element, "refreshedAt", record["refreshed_at"])

    current_element = ET.SubElement(record_element, "current")
    for key, value in current.items():
        _add_text(current_element, key, value)

    air_element = ET.SubElement(record_element, "airQuality")
    for key, value in air.items():
        _add_text(air_element, key, value)

    daily_element = ET.SubElement(record_element, "daily")
    for day in record["daily"]:
        day_element = ET.SubElement(daily_element, "day", {"date": str(day.get("date", ""))})
        for key, value in day.items():
            if key == "date":
                continue
            _add_text(day_element, key, value)

    ET.indent(root, space="  ")
    return ET.tostring(root, encoding="utf-8", xml_declaration=True)


def export_markdown(payload: dict[str, Any]) -> bytes:
    """Serialize the payload as a Markdown report.

    Args:
        payload: Canonical export payload.

    Returns:
        UTF-8 encoded Markdown content.
    """
    record = payload["record"]
    current = record["current"]
    air = record["air_quality"]

    title = _md(record["resolved_name"])
    if record.get("country"):
        title = f"{title}, {_md(record['country'])}"

    lines = [
        f"# SkyRecord Weather - {title}",
        "",
        f"- **Owner:** {_md(payload['owner'])}",
        f"- **Generated:** {_md(payload['generated_at'])}",
        f"- **Record ID:** {record['id']}",
        f"- **Searched as:** {_md(record['location_query'])}",
        f"- **Coordinates:** {record['latitude']:.5f}, {record['longitude']:.5f}",
        f"- **Timezone:** {_md(record['timezone'])}",
        f"- **Date range:** {record['start_date']} to {record['end_date']}",
        f"- **Notes:** {_md(record['notes']) if record.get('notes') else 'No notes'}",
        "",
        "## Current conditions",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Observed at | {_md(current['observed_at'])} |",
        f"| Temperature | {_md(current['temperature_c'])} deg C |",
        f"| Feels like | {_md(current['apparent_c'])} deg C |",
        f"| Conditions | {_md(current['weather_description'])} |",
        f"| Humidity | {_md(current['humidity'])}% |",
        f"| Precipitation | {_md(current['precipitation_mm'])} mm |",
        f"| Wind | {_md(current['wind_speed_kmh'])} km/h at {_md(current['wind_direction'])} deg |",
        "",
        "## Air quality",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| US AQI | {_md(air['us_aqi'])} |",
        f"| European AQI | {_md(air['european_aqi'])} |",
        f"| PM2.5 | {_md(air['pm2_5'])} ug/m3 |",
        f"| PM10 | {_md(air['pm10'])} ug/m3 |",
        "",
        "## Daily weather",
        "",
        "| Date | Max | Min | Mean | Precipitation | Conditions | Sunrise | Sunset |",
        "| --- | --- | --- | --- | --- | --- | --- | --- |",
    ]

    for day in record["daily"]:
        lines.append(
            "| {date} | {max_temp} | {min_temp} | {mean_temp} | {precip} | {conditions} | {sunrise} | {sunset} |".format(
                date=escape_markdown_cell(day.get("date")),
                max_temp=_temp(day.get("temp_max_c")),
                min_temp=_temp(day.get("temp_min_c")),
                mean_temp=_temp(day.get("temp_mean_c")),
                precip=_md(day.get("precipitation_mm")),
                conditions=escape_markdown_cell(day.get("weather_description")),
                sunrise=escape_markdown_cell(day.get("sunrise")),
                sunset=escape_markdown_cell(day.get("sunset")),
            )
        )

    lines.append("")
    lines.append(
        "_Exported from SkyRecord Weather. Weather data by Open-Meteo; geocoding by Open-Meteo, OpenStreetMap and Nominatim._"
    )
    lines.append("")
    return "\n".join(lines).encode("utf-8")


def export_pdf(payload: dict[str, Any]) -> bytes:
    """Render the payload as a landscape PDF report.

    Args:
        payload: Canonical export payload.

    Returns:
        PDF document bytes.
    """
    record = payload["record"]
    current = record["current"]
    air = record["air_quality"]

    buffer = io.BytesIO()
    document = SimpleDocTemplate(
        buffer,
        pagesize=landscape(A4),
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=12 * mm,
        bottomMargin=14 * mm,
        title=f"SkyRecord Weather - {_pdf_text(record['resolved_name'])}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "SkyRecordTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=4,
    )
    subtitle_style = ParagraphStyle(
        "SkyRecordSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        leading=13,
        textColor=colors.HexColor("#475569"),
        spaceAfter=8,
    )
    section_style = ParagraphStyle(
        "SkyRecordSection",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#1d4ed8"),
        spaceBefore=10,
        spaceAfter=5,
    )
    body_style = ParagraphStyle(
        "SkyRecordBody",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8,
        leading=10,
    )
    cell_style = ParagraphStyle(
        "SkyRecordCell",
        parent=body_style,
        fontSize=6.8,
        leading=8.2,
    )

    story: list[Any] = []
    label = _pdf_text(record["resolved_name"])
    if record.get("country"):
        label = f"{label}, {_pdf_text(record['country'])}"
    story.append(Paragraph(f"SkyRecord Weather - {label}", title_style))
    story.append(
        Paragraph(
            _pdf_text(
                f"Generated {payload['generated_at']} for {payload['owner']} | "
                f"{record['start_date']} to {record['end_date']} | Record #{record['id']}"
            ),
            subtitle_style,
        )
    )

    meta_rows = [
        [
            "Searched as",
            _pdf_text(record["location_query"]),
            "Coordinates",
            f"{record['latitude']:.5f}, {record['longitude']:.5f}",
        ],
        ["Admin area", _pdf_text(record["admin1"]), "Country", _pdf_text(record["country"])],
        ["Timezone", _pdf_text(record["timezone"]), "Elevation", _pdf_text(record["elevation"])],
        ["Notes", _pdf_text(record["notes"]), "Refreshed", _pdf_text(record["refreshed_at"])],
    ]
    meta_table = Table(meta_rows, colWidths=[28 * mm, 95 * mm, 26 * mm, 118 * mm])
    meta_table.setStyle(_table_style(header=False, font_size=7))
    story.append(meta_table)

    story.append(Paragraph("Current conditions", section_style))
    current_rows = [
        ["Metric", "Value", "Metric", "Value"],
        [
            "Observed",
            _pdf_text(current["observed_at"]),
            "Temperature",
            f"{_pdf_text(current['temperature_c'])} deg C",
        ],
        [
            "Feels like",
            f"{_pdf_text(current['apparent_c'])} deg C",
            "Conditions",
            _pdf_text(current["weather_description"]),
        ],
        [
            "Humidity",
            f"{_pdf_text(current['humidity'])}%",
            "Precipitation",
            f"{_pdf_text(current['precipitation_mm'])} mm",
        ],
        [
            "Wind",
            f"{_pdf_text(current['wind_speed_kmh'])} km/h",
            "Wind direction",
            f"{_pdf_text(current['wind_direction'])} deg",
        ],
    ]
    current_table = Table(current_rows, colWidths=[28 * mm, 104 * mm, 28 * mm, 107 * mm])
    current_table.setStyle(_table_style(header=True))
    story.append(current_table)

    story.append(Paragraph("Air quality", section_style))
    air_rows = [
        ["US AQI", "European AQI", "PM2.5 (ug/m3)", "PM10 (ug/m3)"],
        [
            _pdf_text(air["us_aqi"]),
            _pdf_text(air["european_aqi"]),
            _pdf_text(air["pm2_5"]),
            _pdf_text(air["pm10"]),
        ],
    ]
    air_table = Table(air_rows, colWidths=[45 * mm, 45 * mm, 45 * mm, 45 * mm])
    air_table.setStyle(_table_style(header=True))
    story.append(air_table)

    story.append(Paragraph("Daily weather", section_style))
    daily_rows = [
        ["Date", "Max", "Min", "Mean", "Precip.", "Conditions", "Sunrise", "Sunset"],
    ]
    for day in record["daily"]:
        daily_rows.append(
            [
                _pdf_text(day.get("date")),
                _pdf_text(day.get("temp_max_c")),
                _pdf_text(day.get("temp_min_c")),
                _pdf_text(day.get("temp_mean_c")),
                _pdf_text(day.get("precipitation_mm")),
                Paragraph(_pdf_text(day.get("weather_description")), cell_style),
                _pdf_text(day.get("sunrise")),
                _pdf_text(day.get("sunset")),
            ]
        )

    daily_table = Table(
        daily_rows,
        colWidths=[24 * mm, 17 * mm, 17 * mm, 17 * mm, 20 * mm, 82 * mm, 20 * mm, 20 * mm],
        repeatRows=1,
    )
    daily_table.setStyle(_table_style(header=True))
    story.append(daily_table)
    story.append(Spacer(1, 4 * mm))
    story.append(
        Paragraph(
            _pdf_text(
                "Data sources: Open-Meteo (forecast, archive, air quality), OpenStreetMap / Nominatim (geocoding). "
                "Built for the Product Manager Accelerator technical assessment."
            ),
            subtitle_style,
        )
    )

    document.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()


def _table_style(header: bool, font_size: float = 7.0) -> TableStyle:
    """Return the shared ReportLab table style.

    Args:
        header: Whether the first row is a table header.
        font_size: Base font size for the table.

    Returns:
        A configured ReportLab table style.
    """
    commands: list[tuple[Any, ...]] = [
        ("FONTNAME", (0, 0), (-1, -1), "Helvetica"),
        ("FONTSIZE", (0, 0), (-1, -1), font_size),
        ("LEADING", (0, 0), (-1, -1), font_size + 1.6),
        ("TEXTCOLOR", (0, 0), (-1, -1), colors.HexColor("#0f172a")),
        ("GRID", (0, 0), (-1, -1), 0.35, colors.HexColor("#cbd5e1")),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("ROWBACKGROUNDS", (0, 0 if not header else 1), (-1, -1), [colors.white, colors.HexColor("#f1f5f9")]),
        ("LEFTPADDING", (0, 0), (-1, -1), 3),
        ("RIGHTPADDING", (0, 0), (-1, -1), 3),
        ("TOPPADDING", (0, 0), (-1, -1), 2.5),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 2.5),
    ]
    if header:
        commands.extend(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1d4ed8")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ]
        )
    return TableStyle(commands)


def _footer(canvas: Any, document: Any) -> None:
    """Draw the PDF footer on each page.

    Args:
        canvas: ReportLab canvas.
        document: ReportLab document being rendered.
    """
    canvas.saveState()
    canvas.setFont("Helvetica", 7)
    canvas.setFillColor(colors.HexColor("#64748b"))
    canvas.drawString(12 * mm, 7 * mm, "SkyRecord Weather | Product Manager Accelerator assessment")
    canvas.drawRightString(landscape(A4)[0] - 12 * mm, 7 * mm, f"Page {document.page}")
    canvas.restoreState()


def _add_text(parent: ET.Element, key: str, value: Any) -> None:
    """Append a text element to an XML parent.

    Args:
        parent: XML element that receives the new child.
        key: Child element name.
        value: Value to serialize.
    """
    element = ET.SubElement(parent, key)
    if value is None:
        element.text = ""
    elif isinstance(value, bool):
        element.text = "true" if value else "false"
    else:
        element.text = str(value)


def _temp(value: Any) -> str:
    """Format a temperature value for Markdown."""
    if value is None:
        return "No data"
    return f"{value} deg C"


def _md(value: Any) -> str:
    """Format a Markdown cell with a fallback for empty values."""
    if value is None or value == "":
        return "No data"
    return escape_markdown_cell(value)


def _pdf_text(value: Any) -> str:
    """Escape text for ReportLab's XML-like paragraph parser."""
    if value is None or value == "":
        return "-"
    text = xml_escape(str(value))
    return text.encode("latin-1", "replace").decode("latin-1")
