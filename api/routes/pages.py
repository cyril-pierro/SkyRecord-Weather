"""Server-rendered single-page weather UI."""

from __future__ import annotations

import html
import json
from datetime import timedelta

from fastapi import APIRouter, Request
from fastapi.responses import HTMLResponse, RedirectResponse

from config.settings import settings
from constant.app import DATA_SOURCES, LOCATION_EXAMPLES, PM_ACCELERATOR_DESCRIPTION
from util.dates import today_utc

router = APIRouter(tags=["pages"], include_in_schema=False)


@router.get("/", response_class=HTMLResponse)
def home(request: Request) -> HTMLResponse:
    """Render the single-page UI with defaults and application metadata."""
    today = today_utc()
    default_start = (today - timedelta(days=6)).isoformat()
    default_end = (today + timedelta(days=6)).isoformat()
    examples = json.dumps(LOCATION_EXAMPLES, ensure_ascii=False).replace("</", "<\\/")
    sources = "".join(
        f'<li><a href="{html.escape(item["url"])}" target="_blank" rel="noreferrer">'
        f"{html.escape(item['name'])}</a><span>{html.escape(item['purpose'])}</span></li>"
        for item in DATA_SOURCES
    )

    page = (
        _PAGE.replace("__APP_NAME__", html.escape(settings.app_name))
        .replace("__APP_VERSION__", html.escape(settings.app_version))
        .replace("__OWNER_NAME__", html.escape(settings.owner_name))
        .replace("__OWNER_LINKEDIN__", html.escape(settings.owner_linkedin))
        .replace("__PM_DESCRIPTION__", html.escape(PM_ACCELERATOR_DESCRIPTION))
        .replace("__PM_URL__", html.escape(settings.pm_accelerator_url))
        .replace("__DEFAULT_START__", default_start)
        .replace("__DEFAULT_END__", default_end)
        .replace("__MAX_FORECAST__", str(settings.max_forecast_days))
        .replace("__EXAMPLES__", examples)
        .replace("__DATA_SOURCES__", sources)
    )
    return HTMLResponse(page)


@router.get("/records/{record_id}")
def legacy_record_link(record_id: int) -> RedirectResponse:
    """Redirect legacy record links to the single-page UI."""
    return RedirectResponse(url=f"/?record={record_id}#record", status_code=307)


_PAGE = r"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>__APP_NAME__</title>
  <meta name="description" content="Search any location, fetch its weather, persist it, update it and export it in five formats.">
  <style>
    :root {
      --ink: #0f172a;
      --muted: #64748b;
      --line: #dbe4f0;
      --card: rgba(255, 255, 255, 0.92);
      --brand: #1d4ed8;
      --brand-dark: #1e3a8a;
      --accent: #0ea5e9;
      --soft: #eef4ff;
      --ok: #15803d;
      --warn: #b45309;
      --bad: #b91c1c;
      --shadow: 0 18px 50px rgba(15, 23, 42, 0.10);
      --radius: 20px;
    }
    * { box-sizing: border-box; }
    html { scroll-behavior: smooth; }
    body {
      margin: 0;
      font-family: "Inter", "Segoe UI", -apple-system, BlinkMacSystemFont, sans-serif;
      color: var(--ink);
      background:
        radial-gradient(900px 500px at 8% -10%, #c7ddff 0%, transparent 60%),
        radial-gradient(700px 500px at 100% 0%, #d8f7ff 0%, transparent 55%),
        linear-gradient(180deg, #f6f9ff 0%, #eef3fb 55%, #f8fafc 100%);
      min-height: 100vh;
    }
    a { color: var(--brand); text-decoration: none; }
    a:hover { text-decoration: underline; }
    .shell { width: min(1180px, calc(100% - 32px)); margin: 0 auto; }
    header.topbar {
      position: sticky; top: 0; z-index: 20;
      backdrop-filter: blur(16px);
      background: rgba(246, 249, 255, 0.78);
      border-bottom: 1px solid rgba(219, 228, 240, 0.9);
    }
    .topbar-inner { display: flex; align-items: center; justify-content: space-between; gap: 16px; padding: 14px 0; }
    .brand { display: flex; align-items: center; gap: 12px; }
    .brand-mark {
      width: 40px; height: 40px; border-radius: 14px; display: grid; place-items: center;
      background: linear-gradient(140deg, var(--brand), var(--accent));
      color: white; font-weight: 800; font-size: 18px; letter-spacing: -0.04em;
      box-shadow: 0 10px 24px rgba(29, 78, 216, 0.28);
    }
    .brand strong { display: block; font-size: 15px; letter-spacing: -0.01em; }
    .brand span { display: block; color: var(--muted); font-size: 12px; }
    nav.links { display: flex; align-items: center; gap: 18px; font-size: 13px; }
    nav.links a { color: #334155; font-weight: 600; }
    nav.links a:hover { color: var(--brand); text-decoration: none; }
    main { padding: 36px 0 64px; }
    .hero { display: grid; grid-template-columns: minmax(0, 1.35fr) minmax(280px, 0.65fr); gap: 24px; align-items: end; margin-bottom: 26px; }
    .eyebrow { display: inline-flex; align-items: center; gap: 8px; color: var(--brand-dark); background: rgba(29, 78, 216, 0.08); border: 1px solid rgba(29, 78, 216, 0.14); padding: 7px 11px; border-radius: 999px; font-size: 11px; font-weight: 800; letter-spacing: 0.08em; text-transform: uppercase; }
    h1 { font-size: clamp(34px, 5vw, 58px); line-height: 1.02; letter-spacing: -0.04em; margin: 14px 0 12px; }
    .hero p { margin: 0; color: #475569; font-size: 16px; line-height: 1.65; max-width: 62ch; }
    .hero-side { display: grid; gap: 10px; }
    .hero-stat { background: var(--card); border: 1px solid var(--line); border-radius: 16px; padding: 14px 16px; box-shadow: 0 8px 20px rgba(15, 23, 42, 0.04); }
    .hero-stat strong { display: block; font-size: 20px; letter-spacing: -0.02em; }
    .hero-stat span { color: var(--muted); font-size: 12px; }
    .layout { display: grid; grid-template-columns: minmax(300px, 0.78fr) minmax(0, 1.22fr); gap: 22px; align-items: start; }
    .stack { display: grid; gap: 22px; }
    .card { background: var(--card); border: 1px solid rgba(219, 228, 240, 0.95); border-radius: var(--radius); box-shadow: var(--shadow); overflow: hidden; }
    .card-head { padding: 20px 22px 0; }
    .card-head.row { display: flex; align-items: flex-start; justify-content: space-between; gap: 14px; }
    .card-body { padding: 18px 22px 22px; }
    .card h2 { margin: 0; font-size: 18px; letter-spacing: -0.02em; }
    .card h3 { margin: 0; font-size: 14px; letter-spacing: -0.01em; }
    .sub { color: var(--muted); font-size: 12px; line-height: 1.5; margin: 6px 0 0; }
    .field { display: grid; gap: 7px; margin-bottom: 14px; }
    .field-row { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
    label { font-size: 12px; font-weight: 700; color: #334155; }
    input, textarea, select {
      width: 100%; font: inherit; color: var(--ink); background: #fff;
      border: 1px solid #cfd9e8; border-radius: 12px; padding: 11px 12px; outline: none;
      transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }
    input:focus, textarea:focus, select:focus { border-color: var(--brand); box-shadow: 0 0 0 4px rgba(29, 78, 216, 0.12); }
    textarea { resize: vertical; min-height: 76px; }
    .hint { color: var(--muted); font-size: 11px; line-height: 1.5; }
    .btn {
      display: inline-flex; align-items: center; justify-content: center; gap: 8px;
      border: 1px solid transparent; border-radius: 12px; padding: 11px 16px;
      font: inherit; font-size: 13px; font-weight: 750; cursor: pointer; text-decoration: none;
      transition: transform 0.12s ease, box-shadow 0.12s ease, background 0.12s ease;
      white-space: nowrap;
    }
    .btn:hover { transform: translateY(-1px); text-decoration: none; }
    .btn:disabled { opacity: 0.6; cursor: not-allowed; transform: none; }
    .btn.primary { background: linear-gradient(135deg, var(--brand), #2563eb); color: #fff; box-shadow: 0 10px 22px rgba(29, 78, 216, 0.24); }
    .btn.dark { background: #0f172a; color: #fff; }
    .btn.ghost { background: #fff; color: #334155; border-color: #cfd9e8; }
    .btn.soft { background: var(--soft); color: var(--brand-dark); border-color: #d5e3ff; }
    .btn.danger { background: #fff1f2; color: var(--bad); border-color: #fecdd3; }
    .btn.small { padding: 8px 11px; font-size: 12px; border-radius: 10px; }
    .btn-row { display: flex; flex-wrap: wrap; gap: 8px; }
    .examples { display: flex; flex-wrap: wrap; gap: 7px; }
    .chip { border: 1px solid #d5e3ff; background: #f5f9ff; color: #1e40af; border-radius: 999px; padding: 6px 10px; font: inherit; font-size: 11px; font-weight: 700; cursor: pointer; }
    .chip:hover { background: #e8f1ff; }
    .recent-tools { display: flex; gap: 8px; }
    .recent-tools input { padding: 9px 11px; font-size: 12px; }
    .recent-list { display: grid; gap: 8px; max-height: 430px; overflow: auto; padding-right: 2px; }
    .recent-item { display: grid; grid-template-columns: minmax(0, 1fr) auto auto; align-items: center; gap: 10px; border: 1px solid #e1e8f3; background: #fff; border-radius: 14px; padding: 10px 10px 10px 12px; }
    .recent-item.active { border-color: #93b4ff; background: #f5f9ff; }
    .recent-open { border: 0; background: none; padding: 0; text-align: left; cursor: pointer; min-width: 0; }
    .recent-open strong { display: block; font-size: 13px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .recent-open small { display: block; color: var(--muted); font-size: 11px; margin-top: 2px; }
    .recent-temp { font-size: 12px; font-weight: 800; color: #1e40af; background: #eef4ff; border-radius: 8px; padding: 5px 7px; }
    .icon-btn { border: 1px solid #fecdd3; background: #fff7f7; color: var(--bad); border-radius: 9px; padding: 6px 8px; font: inherit; font-size: 11px; font-weight: 700; cursor: pointer; }
    .empty { color: var(--muted); font-size: 12px; padding: 18px 0; text-align: center; }
    .result[hidden] { display: none; }
    .location-title { font-size: 26px; letter-spacing: -0.03em; margin: 0; }
    .meta { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 10px; }
    .pill { display: inline-flex; align-items: center; gap: 5px; border-radius: 999px; padding: 5px 9px; font-size: 11px; font-weight: 700; background: #eef4ff; color: #1e40af; border: 1px solid #d6e4ff; }
    .pill.gray { background: #f1f5f9; color: #475569; border-color: #e2e8f0; }
    .current-grid { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; }
    .metric { background: linear-gradient(180deg, #fff, #f8fbff); border: 1px solid #e1e8f3; border-radius: 14px; padding: 12px; }
    .metric span { display: block; color: var(--muted); font-size: 10px; font-weight: 700; letter-spacing: 0.06em; text-transform: uppercase; }
    .metric strong { display: block; margin-top: 5px; font-size: 17px; letter-spacing: -0.02em; }
    .metric small { color: var(--muted); font-size: 10px; }
    .section-title { display: flex; align-items: baseline; justify-content: space-between; gap: 12px; margin: 24px 0 10px; }
    .section-title h3 { font-size: 13px; text-transform: uppercase; letter-spacing: 0.08em; color: #475569; }
    .section-title span { color: var(--muted); font-size: 11px; }
    .table-wrap { overflow: auto; border: 1px solid #e1e8f3; border-radius: 14px; }
    table { width: 100%; border-collapse: collapse; font-size: 12px; min-width: 680px; }
    th, td { padding: 9px 10px; text-align: left; border-bottom: 1px solid #edf2f8; white-space: nowrap; }
    th { background: #f7faff; color: #475569; font-size: 10px; text-transform: uppercase; letter-spacing: 0.06em; position: sticky; top: 0; }
    tbody tr:hover { background: #f8fbff; }
    tbody tr:last-child td { border-bottom: 0; }
    .temp-strong { font-weight: 800; }
    .cond { display: inline-flex; align-items: center; gap: 6px; }
    .dot { width: 8px; height: 8px; border-radius: 999px; background: #94a3b8; display: inline-block; }
    .cat-clear .dot, .dot.cat-clear { background: #f59e0b; }
    .cat-cloudy .dot, .dot.cat-cloudy { background: #94a3b8; }
    .cat-rain .dot, .dot.cat-rain { background: #2563eb; }
    .cat-drizzle .dot, .dot.cat-drizzle { background: #0ea5e9; }
    .cat-snow .dot, .dot.cat-snow { background: #38bdf8; }
    .cat-storm .dot, .dot.cat-storm { background: #7c3aed; }
    .cat-fog .dot, .dot.cat-fog { background: #64748b; }
    .stat-strip { display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px; margin: 12px 0 4px; }
    .stat { background: #f8fbff; border: 1px solid #e1e8f3; border-radius: 12px; padding: 10px 12px; }
    .stat span { display: block; color: var(--muted); font-size: 10px; font-weight: 700; text-transform: uppercase; letter-spacing: 0.05em; }
    .stat strong { display: block; margin-top: 4px; font-size: 15px; }
    .split { display: grid; grid-template-columns: minmax(0, 1.1fr) minmax(260px, 0.9fr); gap: 14px; }
    .map-frame { border: 1px solid #e1e8f3; border-radius: 14px; overflow: hidden; background: #eef4ff; min-height: 250px; }
    .map-frame iframe { width: 100%; height: 280px; border: 0; display: block; }
    .video-list { display: grid; gap: 8px; }
    .video { display: grid; grid-template-columns: 74px minmax(0, 1fr); gap: 10px; align-items: center; border: 1px solid #e1e8f3; border-radius: 12px; padding: 7px; background: #fff; }
    .video img { width: 74px; height: 44px; object-fit: cover; border-radius: 8px; background: #e2e8f0; }
    .video strong { display: block; font-size: 11px; line-height: 1.35; }
    .video small { display: block; color: var(--muted); font-size: 10px; margin-top: 2px; }
    .notes { background: #fffbeb; border: 1px solid #fde68a; border-radius: 12px; padding: 11px 13px; color: #78350f; font-size: 12px; line-height: 1.55; margin-top: 14px; }
    .aqi-good { color: var(--ok); }
    .aqi-moderate { color: var(--warn); }
    .aqi-bad { color: var(--bad); }
    .footer { border-top: 1px solid #dbe4f0; background: rgba(255, 255, 255, 0.66); padding: 34px 0; color: #475569; }
    .footer-grid { display: grid; grid-template-columns: 1.2fr 0.8fr 0.8fr; gap: 28px; }
    .footer h4 { margin: 0 0 8px; font-size: 12px; text-transform: uppercase; letter-spacing: 0.08em; color: #334155; }
    .footer p { margin: 0 0 8px; font-size: 12px; line-height: 1.6; }
    .footer ul { list-style: none; padding: 0; margin: 0; display: grid; gap: 7px; font-size: 12px; }
    .footer li span { display: block; color: var(--muted); font-size: 11px; }
    .footer-bottom { display: flex; justify-content: space-between; gap: 16px; margin-top: 26px; padding-top: 16px; border-top: 1px solid #e2e8f0; font-size: 11px; color: var(--muted); }
    dialog { width: min(560px, calc(100% - 24px)); border: 0; border-radius: 20px; padding: 0; box-shadow: 0 30px 80px rgba(15, 23, 42, 0.35); }
    dialog::backdrop { background: rgba(15, 23, 42, 0.48); backdrop-filter: blur(3px); }
    .dialog-head { padding: 20px 22px 0; }
    .dialog-body { padding: 16px 22px 10px; }
    .dialog-foot { padding: 8px 22px 22px; display: flex; justify-content: flex-end; gap: 8px; }
    #toasts { position: fixed; right: 18px; bottom: 18px; z-index: 60; display: grid; gap: 8px; width: min(380px, calc(100% - 36px)); }
    .toast { background: #0f172a; color: #fff; border-radius: 12px; padding: 11px 13px; font-size: 12px; line-height: 1.45; box-shadow: 0 16px 40px rgba(15, 23, 42, 0.28); animation: rise 0.18s ease-out; }
    .toast.error { background: #991b1b; }
    .toast.success { background: #166534; }
    @keyframes rise { from { transform: translateY(8px); opacity: 0; } to { transform: translateY(0); opacity: 1; } }
    .loading { display: inline-block; width: 10px; height: 10px; border-radius: 999px; border: 2px solid rgba(255,255,255,0.5); border-top-color: #fff; animation: spin 0.7s linear infinite; }
    @keyframes spin { to { transform: rotate(360deg); } }
    @media (max-width: 980px) {
      .hero { grid-template-columns: 1fr; }
      .layout { grid-template-columns: 1fr; }
      .footer-grid { grid-template-columns: 1fr; }
      .hero-side { grid-template-columns: repeat(3, 1fr); }
    }
    @media (max-width: 640px) {
      .shell { width: min(100% - 22px, 1180px); }
      nav.links { gap: 10px; }
      nav.links a.hide-sm { display: none; }
      .current-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .stat-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
      .split { grid-template-columns: 1fr; }
      .hero-side { grid-template-columns: 1fr; }
      .field-row { grid-template-columns: 1fr; }
      .footer-bottom { flex-direction: column; }
    }
  </style>
</head>
<body>
  <header class="topbar">
    <div class="shell topbar-inner">
      <div class="brand">
        <div class="brand-mark">S</div>
        <div><strong>__APP_NAME__</strong><span>Weather, remembered.</span></div>
      </div>
      <nav class="links">
        <a href="#search">Search</a>
        <a href="#recent" class="hide-sm">Recent</a>
        <a href="/docs" target="_blank" rel="noreferrer">API docs</a>
        <a href="#about" class="hide-sm">About</a>
      </nav>
    </div>
  </header>

  <main class="shell">
    <section class="hero">
      <div>
        <span class="eyebrow">Persistence + external APIs + exports</span>
        <h1>Any place. Any date range. One clean weather record.</h1>
        <p>Resolve a city, postcode, landmark or GPS coordinate, pull its daily temperatures and current conditions, save it to the database, then edit, refresh, delete or export it as JSON, CSV, XML, Markdown or PDF.</p>
      </div>
      <div class="hero-side">
        <div class="hero-stat"><strong>5</strong><span>export formats</span></div>
        <div class="hero-stat"><strong>4</strong><span>external data sources</span></div>
        <div class="hero-stat"><strong>100%</strong><span>CRUD coverage</span></div>
      </div>
    </section>

    <div class="layout">
      <div class="stack">
        <section class="card" id="search">
          <div class="card-head">
            <h2>Create a weather record</h2>
            <p class="sub">Location can be a town, city, postcode, landmark name, or a <code>lat,lon</code> pair. Fuzzy matches are resolved through Open-Meteo and OpenStreetMap.</p>
          </div>
          <div class="card-body">
            <form id="create-form" autocomplete="off">
              <div class="field">
                <label for="location">Location</label>
                <input id="location" name="location" list="location-suggestions" placeholder="Try New York, 10001, Eiffel Tower or 40.7128,-74.0060" required minlength="2" maxlength="255">
                <datalist id="location-suggestions"></datalist>
                <span class="hint">Suggestions appear after two characters. You can ignore them and submit free text.</span>
              </div>
              <div class="field-row">
                <div class="field">
                  <label for="start-date">Start date</label>
                  <input id="start-date" name="start_date" type="date" required>
                </div>
                <div class="field">
                  <label for="end-date">End date</label>
                  <input id="end-date" name="end_date" type="date" required>
                </div>
              </div>
              <div class="field">
                <label for="notes">Notes <span class="hint">(optional)</span></label>
                <textarea id="notes" name="notes" maxlength="1000" placeholder="Why are you keeping this record?"></textarea>
              </div>
              <div class="btn-row">
                <button class="btn primary" id="create-btn" type="submit">Fetch and save weather</button>
                <button class="btn ghost" id="reset-btn" type="reset">Reset</button>
              </div>
              <p class="hint" style="margin:12px 0 0">Past data comes from the Open-Meteo archive. Recent and future dates use the forecast API. Forecasts extend up to __MAX_FORECAST__ days ahead.</p>
            </form>
            <div class="section-title"><h3>Quick examples</h3><span>Click to fill the location</span></div>
            <div class="examples" id="examples"></div>
          </div>
        </section>

        <section class="card" id="recent">
          <div class="card-head row">
            <div>
              <h2>Stored records</h2>
              <p class="sub">Everyone can read, update and delete these records. Row-level security is intentionally off.</p>
            </div>
            <span class="pill gray" id="recent-count">0 records</span>
          </div>
          <div class="card-body">
            <div class="recent-tools">
              <input id="recent-search" type="search" placeholder="Filter by location, country or admin area">
            </div>
            <div class="recent-list" id="recent-list" style="margin-top:12px"></div>
            <div class="btn-row" style="margin-top:12px">
              <button class="btn ghost small" id="load-more" type="button" hidden>Load more</button>
            </div>
          </div>
        </section>
      </div>

      <div class="stack">
        <section class="card result" id="record" hidden>
          <div class="card-head row">
            <div style="min-width:0">
              <h2 class="location-title" id="record-location">Location</h2>
              <div class="meta" id="record-meta"></div>
            </div>
            <div class="btn-row">
              <button class="btn soft small" id="refresh-btn" type="button">Refresh now</button>
              <button class="btn ghost small" id="edit-btn" type="button">Edit</button>
              <button class="btn danger small" id="delete-btn" type="button">Delete</button>
            </div>
          </div>
          <div class="card-body">
            <div class="section-title" style="margin-top:0"><h3>Current conditions</h3><span id="observed-at"></span></div>
            <div class="current-grid" id="current-grid"></div>
            <div class="notes" id="record-notes" hidden></div>

            <div class="stat-strip" id="range-stats"></div>

            <div class="split" style="margin-top:18px">
              <div>
                <div class="section-title"><h3>Location media</h3><span>OpenStreetMap + YouTube</span></div>
                <div class="map-frame" id="map-frame"><div class="empty">Loading map...</div></div>
                <div class="btn-row" style="margin-top:8px" id="media-links"></div>
                <div class="video-list" id="video-list" style="margin-top:10px"></div>
              </div>
              <div>
                <div class="section-title"><h3>Export</h3><span>Database snapshot</span></div>
                <div class="btn-row" id="export-links"></div>
                <p class="hint" style="margin-top:10px">Exports include the record metadata, current snapshot, air quality and every stored daily row. PDF is generated server-side with ReportLab.</p>
                <div class="section-title"><h3>Daily weather</h3><span id="daily-count"></span></div>
                <div class="table-wrap">
                  <table>
                    <thead>
                      <tr><th>Date</th><th>Max</th><th>Min</th><th>Mean</th><th>Precip.</th><th>Conditions</th><th>Sunrise</th><th>Sunset</th></tr>
                    </thead>
                    <tbody id="daily-body"></tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>
        </section>

        <section class="card" id="about">
          <div class="card-head">
            <h2>About this project</h2>
            <p class="sub">Built by __OWNER_NAME__ for the Product Manager Accelerator backend engineering assessment.</p>
          </div>
          <div class="card-body">
            <p class="sub" style="font-size:13px; line-height:1.65">__PM_DESCRIPTION__</p>
            <div class="btn-row" style="margin-top:12px">
              <a class="btn soft small" href="__PM_URL__" target="_blank" rel="noreferrer">Product Manager Accelerator on LinkedIn</a>
              <a class="btn ghost small" href="/docs" target="_blank" rel="noreferrer">OpenAPI docs</a>
            </div>
            <div class="section-title"><h3>What is included</h3><span>Assessment checklist</span></div>
            <div class="recent-list" style="max-height:none; gap:6px">
              <div class="recent-item" style="grid-template-columns:1fr"><div class="recent-open"><strong>CREATE + validation</strong><small>Location resolution, zip/postcode/landmark/coordinate support, date range validation, daily temperature persistence.</small></div></div>
              <div class="recent-item" style="grid-template-columns:1fr"><div class="recent-open"><strong>READ / UPDATE / DELETE</strong><small>List and filter every record, read a full record, edit location/dates/notes (which refetches weather), delete with cascade.</small></div></div>
              <div class="recent-item" style="grid-template-columns:1fr"><div class="recent-open"><strong>External APIs</strong><small>Open-Meteo forecast, archive geocoding and air quality, Nominatim landmarks/reverse geocoding, OpenStreetMap maps, YouTube discovery.</small></div></div>
              <div class="recent-item" style="grid-template-columns:1fr"><div class="recent-open"><strong>Exports</strong><small>JSON, CSV, XML, Markdown and PDF generated from the database, not from a live API call.</small></div></div>
            </div>
            <div class="section-title"><h3>Data sources</h3><span>All free / no-key-first</span></div>
            <ul class="footer" style="border:0; background:transparent; padding:0; margin:0">__DATA_SOURCES__</ul>
          </div>
        </section>
      </div>
    </div>
  </main>

  <footer class="footer">
    <div class="shell footer-grid">
      <div>
        <h4>__APP_NAME__</h4>
        <p>Persistence-first weather search with CRUD, fuzzy location resolution, map and video enrichment, and five export formats.</p>
        <p>Owner: <strong>__OWNER_NAME__</strong></p>
      </div>
      <div>
        <h4>Stack</h4>
        <ul>
          <li>FastAPI + Pydantic</li>
          <li>SQLAlchemy + Alembic</li>
          <li>SQLite locally, PostgreSQL in Docker</li>
          <li>Open-Meteo, Nominatim, OpenStreetMap</li>
        </ul>
      </div>
      <div>
        <h4>Links</h4>
        <ul>
          <li><a href="/docs" target="_blank" rel="noreferrer">Swagger UI</a></li>
          <li><a href="/redoc" target="_blank" rel="noreferrer">ReDoc</a></li>
          <li><a href="__PM_URL__" target="_blank" rel="noreferrer">PM Accelerator</a></li>
          <li><a href="https://open-meteo.com/" target="_blank" rel="noreferrer">Open-Meteo</a></li>
        </ul>
      </div>
    </div>
    <div class="shell footer-bottom">
      <span>Version __APP_VERSION__ | __APP_NAME__</span>
      <span>Product Manager Accelerator technical assessment</span>
    </div>
  </footer>

  <dialog id="edit-dialog">
    <form id="edit-form">
      <div class="dialog-head">
        <h2>Edit record</h2>
        <p class="sub">Changing the location or dates re-resolves the place and re-fetches daily weather. Notes-only edits do not call external APIs.</p>
      </div>
      <div class="dialog-body">
        <div class="field">
          <label for="edit-location">Location</label>
          <input id="edit-location" required minlength="2" maxlength="255">
        </div>
        <div class="field-row">
          <div class="field"><label for="edit-start">Start date</label><input id="edit-start" type="date" required></div>
          <div class="field"><label for="edit-end">End date</label><input id="edit-end" type="date" required></div>
        </div>
        <div class="field">
          <label for="edit-notes">Notes</label>
          <textarea id="edit-notes" maxlength="1000"></textarea>
        </div>
      </div>
      <div class="dialog-foot">
        <button class="btn ghost" type="button" id="edit-cancel">Cancel</button>
        <button class="btn primary" type="submit" id="edit-save">Save changes</button>
      </div>
    </form>
  </dialog>

  <div id="toasts"></div>

  <script>
    const API = "/api";
    const EXAMPLES = __EXAMPLES__;
    const state = { record: null, offset: 0, limit: 12, total: 0, search: "", loading: false };

    const $ = (selector, root = document) => root.querySelector(selector);
    const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));

    const els = {
      form: $("#create-form"),
      location: $("#location"),
      start: $("#start-date"),
      end: $("#end-date"),
      notes: $("#notes"),
      suggestions: $("#location-suggestions"),
      examples: $("#examples"),
      createBtn: $("#create-btn"),
      resetBtn: $("#reset-btn"),
      recentList: $("#recent-list"),
      recentCount: $("#recent-count"),
      recentSearch: $("#recent-search"),
      loadMore: $("#load-more"),
      result: $("#record"),
      recordLocation: $("#record-location"),
      recordMeta: $("#record-meta"),
      observedAt: $("#observed-at"),
      currentGrid: $("#current-grid"),
      recordNotes: $("#record-notes"),
      rangeStats: $("#range-stats"),
      dailyBody: $("#daily-body"),
      dailyCount: $("#daily-count"),
      mapFrame: $("#map-frame"),
      mediaLinks: $("#media-links"),
      videoList: $("#video-list"),
      exportLinks: $("#export-links"),
      refreshBtn: $("#refresh-btn"),
      editBtn: $("#edit-btn"),
      deleteBtn: $("#delete-btn"),
      editDialog: $("#edit-dialog"),
      editForm: $("#edit-form"),
      editLocation: $("#edit-location"),
      editStart: $("#edit-start"),
      editEnd: $("#edit-end"),
      editNotes: $("#edit-notes"),
      editCancel: $("#edit-cancel"),
      editSave: $("#edit-save"),
      toasts: $("#toasts")
    };

    function esc(value) {
      if (value === null || value === undefined) return "";
      return String(value).replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
    }

    function num(value, digits = 1, suffix = "") {
      if (value === null || value === undefined || value === "") return "No data";
      const number = Number(value);
      if (Number.isNaN(number)) return "No data";
      return `${Number.isInteger(number) ? number : number.toFixed(digits)}${suffix}`;
    }

    function temp(value) {
      if (value === null || value === undefined || value === "") return "No data";
      return `${Number(value).toFixed(1)} °C`;
    }

    function localTime(value) {
      if (!value) return "No data";
      let text = String(value);
      if (!text.endsWith("Z") && !text.includes("+")) text += "Z";
      const date = new Date(text);
      if (Number.isNaN(date.getTime())) return value;
      return date.toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
    }

    function shortTime(value) {
      if (!value) return "No data";
      const text = String(value);
      const part = text.includes("T") ? text.split("T")[1] : text;
      return part.slice(0, 5);
    }

    function weatherClass(category) {
      return `cat-${["clear","cloudy","rain","drizzle","snow","storm","fog"].includes(category) ? category : "unknown"}`;
    }

    function aqiClass(value) {
      if (value === null || value === undefined) return "";
      if (value <= 50) return "aqi-good";
      if (value <= 100) return "aqi-moderate";
      return "aqi-bad";
    }

    function toast(message, type = "info") {
      const node = document.createElement("div");
      node.className = `toast ${type}`;
      node.textContent = message;
      els.toasts.appendChild(node);
      setTimeout(() => node.remove(), 4500);
    }

    async function api(path, options = {}) {
      const response = await fetch(`${API}${path}`, {
        headers: { "Content-Type": "application/json", ...(options.headers || {}) },
        ...options
      });
      if (response.status === 204) return null;
      let body = null;
      try { body = await response.json(); } catch (error) { body = null; }
      if (!response.ok) {
        const error = body && body.error ? body.error : { message: `Request failed with HTTP ${response.status}` };
        let detail = "";
        if (Array.isArray(error.details)) {
          detail = error.details.map(item => `${item.field || "input"}: ${item.message}`).join("; ");
        } else if (error.details && typeof error.details === "object") {
          detail = Object.entries(error.details).map(([key, value]) => `${key}: ${value}`).join("; ");
        }
        throw new Error(detail ? `${error.message} (${detail})` : error.message);
      }
      return body;
    }

    function setBusy(button, busy) {
      if (!button) return;
      button.disabled = busy;
      if (busy) {
        button.dataset.label = button.textContent;
        button.innerHTML = '<span class="loading"></span>' + esc(button.dataset.label);
      } else if (button.dataset.label) {
        button.textContent = button.dataset.label;
      }
    }

    function renderExamples() {
      els.examples.innerHTML = EXAMPLES.map(item => `<button type="button" class="chip" data-value="${esc(item.value)}">${esc(item.label)}</button>`).join("");
    }

    function renderRecent(items) {
      if (!items.length) {
        els.recentList.innerHTML = '<div class="empty">No records yet. Create the first one above.</div>';
        return;
      }
      els.recentList.innerHTML = items.map(record => `
        <div class="recent-item ${state.record && state.record.id === record.id ? "active" : ""}" data-id="${record.id}">
          <button type="button" class="recent-open" data-open="${record.id}">
            <strong>${esc(record.location_label)}</strong>
            <small>${esc(record.start_date)} to ${esc(record.end_date)} · ${esc(record.current_weather_description)}</small>
          </button>
          <span class="recent-temp">${temp(record.current_temperature_c)}</span>
          <button type="button" class="icon-btn" data-delete="${record.id}">Delete</button>
        </div>
      `).join("");
    }

    async function loadRecent(reset = false) {
      if (state.loading) return;
      if (reset) { state.offset = 0; state.total = 0; }
      state.loading = true;
      try {
        const params = new URLSearchParams({ limit: state.limit, offset: state.offset });
        if (state.search) params.set("search", state.search);
        const data = await api(`/weather?${params.toString()}`);
        state.total = data.total;
        const records = data.items || [];
        if (reset) {
          renderRecent(records);
        } else {
          const existing = els.recentList.innerHTML.includes("No records yet") ? "" : els.recentList.innerHTML;
          renderRecent(records);
          els.recentList.insertAdjacentHTML("afterbegin", existing);
        }
        state.offset += records.length;
        els.recentCount.textContent = `${state.total} record${state.total === 1 ? "" : "s"}`;
        els.loadMore.hidden = state.offset >= state.total;
      } catch (error) {
        toast(error.message, "error");
      } finally {
        state.loading = false;
      }
    }

    async function openRecord(id) {
      try {
        const record = await api(`/weather/${id}`);
        renderRecord(record);
        history.replaceState(null, "", `/?record=${id}#record`);
        renderRecentRefreshHighlight();
      } catch (error) {
        toast(error.message, "error");
      }
    }

    function renderRecentRefreshHighlight() {
      $$(".recent-item", els.recentList).forEach(item => {
        item.classList.toggle("active", state.record && Number(item.dataset.id) === state.record.id);
      });
    }

    function statCard(label, value) {
      return `<div class="stat"><span>${esc(label)}</span><strong>${value}</strong></div>`;
    }

    function currentMetric(label, value, note = "") {
      return `<div class="metric"><span>${esc(label)}</span><strong>${value}</strong>${note ? `<small>${esc(note)}</small>` : ""}</div>`;
    }

    function renderRecord(record) {
      state.record = record;
      els.result.hidden = false;

      els.recordLocation.textContent = record.location_label;
      const meta = [
        `<span class="pill">${esc(record.start_date)} to ${esc(record.end_date)}</span>`,
        `<span class="pill gray">${record.range_days} days</span>`,
        `<span class="pill gray">${esc(Number(record.latitude).toFixed(4))}, ${esc(Number(record.longitude).toFixed(4))}</span>`,
        record.timezone ? `<span class="pill gray">${esc(record.timezone)}</span>` : ""
      ].filter(Boolean);
      if (record.notes) meta.push('<span class="pill gray">Has notes</span>');
      els.recordMeta.innerHTML = meta.join("");

      els.observedAt.textContent = record.current_observed_at ? `Observed ${localTime(record.current_observed_at)}` : "No current snapshot";

      els.currentGrid.innerHTML = [
        currentMetric("Temperature", temp(record.current_temperature_c), record.current_weather_description),
        currentMetric("Feels like", temp(record.current_apparent_c), "Apparent temperature"),
        currentMetric("Humidity", num(record.current_humidity, 0, "%"), "Relative humidity"),
        currentMetric("Wind", `${num(record.current_wind_speed_kmh, 1, " km/h")}`, `${num(record.current_wind_direction, 0, "°")} direction`),
        currentMetric("Precipitation", `${num(record.current_precipitation_mm, 1, " mm")}`, "Current hour"),
        currentMetric("US AQI", num(record.air_quality_us_aqi, 0), `European AQI ${num(record.air_quality_european_aqi, 0)}`),
        currentMetric("PM2.5", num(record.air_quality_pm2_5, 1, " µg/m³"), "Fine particles"),
        currentMetric("PM10", num(record.air_quality_pm10, 1, " µg/m³"), "Coarse particles")
      ].join("");
      const aqiElement = els.currentGrid.querySelectorAll(".metric strong")[5];
      if (aqiElement) {
        const aqiColor = aqiClass(record.air_quality_us_aqi);
        if (aqiColor) aqiElement.classList.add(aqiColor);
      }

      if (record.notes) {
        els.recordNotes.hidden = false;
        els.recordNotes.textContent = record.notes;
      } else {
        els.recordNotes.hidden = true;
        els.recordNotes.textContent = "";
      }

      const daily = record.daily || [];
      const maxes = daily.map(day => day.temp_max_c).filter(value => value !== null && value !== undefined);
      const mins = daily.map(day => day.temp_min_c).filter(value => value !== null && value !== undefined);
      const means = daily.map(day => day.temp_mean_c).filter(value => value !== null && value !== undefined);
      const rain = daily.map(day => day.precipitation_mm).filter(value => value !== null && value !== undefined);
      const average = means.length ? means.reduce((a, b) => a + Number(b), 0) / means.length : null;
      const totalRain = rain.length ? rain.reduce((a, b) => a + Number(b), 0) : null;

      els.rangeStats.innerHTML = [
        statCard("Warmest day", maxes.length ? temp(Math.max(...maxes)) : "No data"),
        statCard("Coldest day", mins.length ? temp(Math.min(...mins)) : "No data"),
        statCard("Average mean", temp(average)),
        statCard("Total precipitation", `${num(totalRain, 1, " mm")}`)
      ].join("");

      els.dailyCount.textContent = `${daily.length} day${daily.length === 1 ? "" : "s"} stored`;
      els.dailyBody.innerHTML = daily.length ? daily.map(day => `
        <tr>
          <td>${esc(day.date)}</td>
          <td class="temp-strong">${temp(day.temp_max_c)}</td>
          <td>${temp(day.temp_min_c)}</td>
          <td>${temp(day.temp_mean_c)}</td>
          <td>${num(day.precipitation_mm, 1, " mm")}</td>
          <td><span class="cond ${esc(weatherClass(day.weather_category))}"><span class="dot ${esc(weatherClass(day.weather_category))}"></span>${esc(day.weather_description)}</span></td>
          <td>${esc(shortTime(day.sunrise))}</td>
          <td>${esc(shortTime(day.sunset))}</td>
        </tr>
      `).join("") : '<tr><td colspan="8" class="empty">No daily rows stored.</td></tr>';

      els.exportLinks.innerHTML = ["json", "csv", "xml", "markdown", "pdf"].map(format => {
        const label = format === "markdown" ? "MD" : format.toUpperCase();
        return `<a class="btn ghost small" href="/api/weather/${record.id}/export?format=${format}" download>${label}</a>`;
      }).join("");

      renderMedia(record);
      renderRecentRefreshHighlight();
      els.result.scrollIntoView({ behavior: "smooth", block: "start" });
    }

    async function renderMedia(record) {
      els.mapFrame.innerHTML = '<div class="empty">Loading map...</div>';
      els.mediaLinks.innerHTML = "";
      els.videoList.innerHTML = "";
      try {
        const media = await api(`/weather/${record.id}/media`);
        els.mapFrame.innerHTML = `<iframe title="Map of ${esc(record.location_label)}" loading="lazy" src="${esc(media.map_embed_url)}"></iframe>`;
        els.mediaLinks.innerHTML = [
          `<a class="btn soft small" href="${esc(media.osm_url)}" target="_blank" rel="noreferrer">OpenStreetMap</a>`,
          `<a class="btn ghost small" href="${esc(media.google_maps_url)}" target="_blank" rel="noreferrer">Google Maps</a>`,
          `<a class="btn ghost small" href="${esc(media.youtube_search_url)}" target="_blank" rel="noreferrer">YouTube search</a>`
        ].join("");
        const videos = media.youtube_videos || [];
        els.videoList.innerHTML = videos.map(video => `
          <a class="video" href="${esc(video.url)}" target="_blank" rel="noreferrer">
            ${video.thumbnail ? `<img src="${esc(video.thumbnail)}" alt="" loading="lazy">` : '<div></div>'}
            <span><strong>${esc(video.title)}</strong><small>Open on YouTube</small></span>
          </a>
        `).join("");
      } catch (error) {
        els.mapFrame.innerHTML = '<div class="empty">Map unavailable right now.</div>';
      }
    }

    async function deleteRecord(id) {
      if (!window.confirm("Delete this weather record permanently?")) return;
      try {
        await api(`/weather/${id}`, { method: "DELETE" });
        if (state.record && state.record.id === id) {
          state.record = null;
          els.result.hidden = true;
          history.replaceState(null, "", "/");
        }
        toast("Record deleted.", "success");
        await loadRecent(true);
      } catch (error) {
        toast(error.message, "error");
      }
    }

    els.form.addEventListener("submit", async event => {
      event.preventDefault();
      const payload = {
        location: els.location.value.trim(),
        start_date: els.start.value,
        end_date: els.end.value,
        notes: els.notes.value.trim() || null
      };
      if (!payload.location) return toast("Enter a location first.", "error");
      if (!payload.start_date || !payload.end_date) return toast("Choose both dates.", "error");
      setBusy(els.createBtn, true);
      try {
        const record = await api("/weather", { method: "POST", body: JSON.stringify(payload) });
        renderRecord(record);
        await loadRecent(true);
        toast("Weather record created.", "success");
      } catch (error) {
        toast(error.message, "error");
      } finally {
        setBusy(els.createBtn, false);
      }
    });

    els.resetBtn.addEventListener("click", () => {
      setTimeout(() => {
        els.start.value = "__DEFAULT_START__";
        els.end.value = "__DEFAULT_END__";
      }, 0);
    });

    els.examples.addEventListener("click", event => {
      const chip = event.target.closest(".chip");
      if (!chip) return;
      els.location.value = chip.dataset.value;
      els.location.focus();
    });

    let suggestionTimer = null;
    els.location.addEventListener("input", () => {
      clearTimeout(suggestionTimer);
      const query = els.location.value.trim();
      if (query.length < 2) { els.suggestions.innerHTML = ""; return; }
      suggestionTimer = setTimeout(async () => {
        try {
          const data = await api(`/locations/search?q=${encodeURIComponent(query)}&limit=6`);
          els.suggestions.innerHTML = (data.results || []).map(item => `<option value="${esc(item.display_name)}"></option>`).join("");
        } catch (error) {
          els.suggestions.innerHTML = "";
        }
      }, 350);
    });

    els.recentList.addEventListener("click", event => {
      const open = event.target.closest("[data-open]");
      if (open) return openRecord(Number(open.dataset.open));
      const remove = event.target.closest("[data-delete]");
      if (remove) return deleteRecord(Number(remove.dataset.delete));
    });

    let recentTimer = null;
    els.recentSearch.addEventListener("input", () => {
      clearTimeout(recentTimer);
      recentTimer = setTimeout(() => {
        state.search = els.recentSearch.value.trim();
        loadRecent(true);
      }, 300);
    });

    els.loadMore.addEventListener("click", () => loadRecent(false));

    els.refreshBtn.addEventListener("click", async () => {
      if (!state.record) return;
      setBusy(els.refreshBtn, true);
      try {
        await api(`/weather/${state.record.id}/refresh`, { method: "POST" });
        const record = await api(`/weather/${state.record.id}`);
        renderRecord(record);
        await loadRecent(true);
        toast("Current snapshot refreshed.", "success");
      } catch (error) {
        toast(error.message, "error");
      } finally {
        setBusy(els.refreshBtn, false);
      }
    });

    els.editBtn.addEventListener("click", () => {
      if (!state.record) return;
      els.editLocation.value = state.record.location_query;
      els.editStart.value = state.record.start_date;
      els.editEnd.value = state.record.end_date;
      els.editNotes.value = state.record.notes || "";
      els.editDialog.showModal();
    });

    els.editCancel.addEventListener("click", () => els.editDialog.close());
    els.editDialog.addEventListener("click", event => {
      if (event.target === els.editDialog) els.editDialog.close();
    });

    els.editForm.addEventListener("submit", async event => {
      event.preventDefault();
      if (!state.record) return;
      const payload = {
        location: els.editLocation.value.trim(),
        start_date: els.editStart.value,
        end_date: els.editEnd.value,
        notes: els.editNotes.value.trim() || null
      };
      setBusy(els.editSave, true);
      try {
        const record = await api(`/weather/${state.record.id}`, { method: "PUT", body: JSON.stringify(payload) });
        renderRecord(record);
        els.editDialog.close();
        await loadRecent(true);
        toast("Record updated.", "success");
      } catch (error) {
        toast(error.message, "error");
      } finally {
        setBusy(els.editSave, false);
      }
    });

    els.deleteBtn.addEventListener("click", () => {
      if (state.record) deleteRecord(state.record.id);
    });

    function boot() {
      els.start.value = "__DEFAULT_START__";
      els.end.value = "__DEFAULT_END__";
      renderExamples();
      loadRecent(true);
      const params = new URLSearchParams(window.location.search);
      const recordId = params.get("record");
      if (recordId) openRecord(Number(recordId));
    }

    boot();
  </script>
</body>
</html>
"""
