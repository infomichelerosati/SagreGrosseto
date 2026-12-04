# -*- coding: utf-8 -*-
import csv
import glob
import html as html_lib
import json
import os
import re
from datetime import datetime
from urllib.parse import quote_plus


def slugify(text):
    text = text.lower()
    # Normalize accents
    text = re.sub(r'[àáâãäå]', 'a', text)
    text = re.sub(r'[èéêë]', 'e', text)
    text = re.sub(r'[ìíîï]', 'i', text)
    text = re.sub(r'[òóôõö]', 'o', text)
    text = re.sub(r'[ùúûü]', 'u', text)
    text = re.sub(r'[^a-z0-9\s-]', '', text)
    text = re.sub(r'[\s-]+', '-', text)
    return text.strip('-')


def get_maremma_area(comune_text):
    c_low = (comune_text or "").lower()
    if any(k in c_low for k in ["orbetello", "argentario", "capalbio", "castiglione della pescaia", "follonica", "scarlino", "magliano", "giglio"]):
        return "Costa d'Argento & Litorale Maremmano"
    if any(k in c_low for k in ["arcidosso", "castel del piano", "santa fiora", "seggiano", "castell'azzara", "cinigiano", "roccalbegna", "semproniano"]):
        return "Monte Amiata"
    if any(k in c_low for k in ["pitigliano", "sorano", "manciano"]):
        return "Area del Tufo & Colline dell'Albegna"
    if any(k in c_low for k in ["massa marittima", "gavorrano", "monterotondo", "montieri", "roccastrada", "civitella"]):
        return "Colline Metallifere & Alta Maremma"
    if "suvereto" in c_low:
        return "Val di Cornia (Confine Alta Maremma)"
    return "Maremma Grossetana"


file_path = 'sagre.csv'
out_dir = 'eventi'
site_url = 'https://sagre.spiritoindomito.it'

if not os.path.exists(out_dir):
    os.makedirs(out_dir)
else:
    # Pulisce i vecchi file html per gestire le eliminazioni dal CSV
    for f in glob.glob(os.path.join(out_dir, "*.html")):
        os.remove(f)

# Leggi CSV
with open(file_path, 'r', encoding='utf-8') as f:
    reader = csv.DictReader(f)
    events = list(reader)

today_dt = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
today_iso = today_dt.strftime("%Y-%m-%d")
today_compact = today_dt.strftime("%Y%m%d")

upcoming_for_ssr = []
active_now_count = 0
top_rating_val = -1.0
top_rating_name = "-"
comuni_counts = {}

# Pre-compute slugs, parsed dates, status and aggregate stats
for ev in events:
    name = ev.get("Nome Evento", "")
    comune = ev.get("Comune / Frazione", "")
    ev['slug'] = slugify(f"{name} {comune}")

    start_str = ev.get("Data Inizio", "").strip()
    end_str = ev.get("Data Fine", "").strip()
    start_dt = None
    end_dt = None
    try:
        if start_str:
            start_dt = datetime.strptime(start_str, "%d/%m/%Y")
        if end_str:
            end_dt = datetime.strptime(end_str, "%d/%m/%Y")
    except ValueError:
        start_dt = None
        end_dt = None

    ev['_start_dt'] = start_dt
    ev['_end_dt'] = end_dt

    if start_dt and end_dt:
        if start_dt <= today_dt <= end_dt:
            ev['_status'] = 'active'
            active_now_count += 1
            upcoming_for_ssr.append(ev)
        elif end_dt >= today_dt:
            ev['_status'] = 'upcoming'
            upcoming_for_ssr.append(ev)
        else:
            ev['_status'] = 'past'
    else:
        ev['_status'] = 'upcoming'
        upcoming_for_ssr.append(ev)

    # Top Rating calculation
    r_str = ev.get("Valutazione", "")
    r_match = re.search(r'\((\d+(?:\.\d+)?)\)', r_str) or re.search(r'(\d+(?:\.\d+)?)', r_str)
    if r_match:
        r_val = float(r_match.group(1))
        if r_val > top_rating_val:
            top_rating_val = r_val
            top_rating_name = name or "-"

    # Top Comune calculation
    c_pure = comune.split('(')[0].strip()
    if c_pure:
        comuni_counts[c_pure] = comuni_counts.get(c_pure, 0) + 1

top_comune_name = max(comuni_counts, key=comuni_counts.get) if comuni_counts else "-"

if not upcoming_for_ssr:
    upcoming_for_ssr = list(events)

sitemap_urls = [f"""  <url>
    <loc>{site_url}/</loc>
    <lastmod>{today_iso}</lastmod>
    <changefreq>daily</changefreq>
    <priority>1.0</priority>
  </url>"""]

html_template = """<!DOCTYPE html>
<html lang="it">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{title}</title>
    <meta name="description" content="{description}">
    <meta name="robots" content="{robots_meta}">
    <link rel="canonical" href="{url}">
    <link rel="icon" href="/favicon.ico" sizes="48x48">
    <link rel="icon" href="/icons/favicon-48x48.png" type="image/png" sizes="48x48">
    <link rel="icon" href="/icons/icon-192x192.png" type="image/png" sizes="192x192">
    <link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
    <meta property="og:site_name" content="Sagre Grosseto e Maremma">
    <meta property="og:title" content="{title}">
    <meta property="og:description" content="{description}">
    <meta property="og:url" content="{url}">
    <meta property="og:type" content="article">
    <meta property="og:image" content="https://sagre.spiritoindomito.it/icons/icon-512x512.png">
    <meta name="twitter:card" content="summary_large_image">
    <meta name="twitter:title" content="{title}">
    <meta name="twitter:description" content="{description}">
    <meta name="twitter:image" content="https://sagre.spiritoindomito.it/icons/icon-512x512.png">
    <link rel="preconnect" href="https://fonts.googleapis.com">
    <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
    <link href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700&family=Playfair+Display:ital,wght@0,600;0,700;1,400&display=swap" rel="stylesheet">
    <link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.5.2/css/all.min.css">
    <link rel="stylesheet" href="/eventi-style.css">
    <script type="application/ld+json">
{json_ld}
    </script>
</head>
<body>
    <header class="site-header">
        <div class="header-inner">
            <nav class="breadcrumb" aria-label="Breadcrumb">
                <a href="https://sagre.spiritoindomito.it/">Home</a>
                <span>&gt;</span>
                <a href="https://sagre.spiritoindomito.it/">Sagre Grosseto</a>
                <span>&gt;</span>
                <span class="breadcrumb-current">{name_esc}</span>
            </nav>
            <div class="header-badges">
                {status_badge_html}
                {new_badge_header}
            </div>
            <h1>{name_esc}</h1>
            <p class="header-subtitle">{location_esc} • {area_esc}</p>
        </div>
    </header>
    <main class="page-main">
        <article class="event-card">
            <div class="info-grid">
                <div class="info-box">
                    <p class="info-label">Date dell'evento</p>
                    <p class="info-value">{date_range_esc}</p>
                    <p class="info-sub">Giorni effettivi: {giorni_esc}</p>
                </div>
                <div class="info-box">
                    <p class="info-label">Luogo Esatto</p>
                    <p class="info-value">{exact_location_esc}</p>
                    <p class="info-sub">Valutazione: {rating_esc}</p>
                </div>
            </div>

            {lead_section_html}

            {program_section_html}

            <section class="extra-section" aria-labelledby="map-heading">
                <h2 id="map-heading" class="section-heading">
                    <i class="fa-solid fa-location-dot"></i>
                    <span>Come Arrivare e Mappa</span>
                </h2>
                <div class="map-box">
                    <div>
                        <p class="map-box-address">{exact_location_esc}</p>
                        <p class="map-box-meta">{location_esc} — {area_esc}, Provincia di Grosseto (Toscana)</p>
                    </div>
                    <a href="https://www.google.com/maps/search/?api=1&query={maps_query}" target="_blank" rel="noopener" class="map-btn">
                        <i class="fa-solid fa-diamond-turn-right"></i>
                        <span>Apri su Google Maps</span>
                    </a>
                </div>
            </section>

            <section class="extra-section" aria-labelledby="practical-heading">
                <h2 id="practical-heading" class="section-heading">
                    <i class="fa-solid fa-circle-info"></i>
                    <span>Informazioni Pratiche</span>
                </h2>
                <div class="practical-grid">
                    <div class="practical-item">
                        <strong>Accesso e Biglietti</strong>
                        Ingresso libero e gratuito per il pubblico nell'area della manifestazione.
                    </div>
                    <div class="practical-item">
                        <strong>Periodo e Orari</strong>
                        {date_range_esc} — {giorni_esc}.
                    </div>
                    <div class="practical-item">
                        <strong>Gradimento</strong>
                        {rating_esc} • Zona: {area_esc}.
                    </div>
                    <div class="practical-item">
                        <strong>Avviso ai Visitatori</strong>
                        In caso di maltempo o variazioni logistiche, verifica sempre gli aggiornamenti della Pro Loco di {main_comune_esc}.
                    </div>
                </div>
            </section>

            <!-- Box Altre Sagre Correlate (Mesh Linking SEO) -->
            {related_section}

            <div class="back-btn-wrap">
                <a href="https://sagre.spiritoindomito.it/" class="back-btn">
                    ← Torna al calendario completo di tutte le sagre
                </a>
            </div>
        </article>
    </main>
    <footer class="site-footer">
        <p>&copy; 2026 Sagre Grosseto e Maremma. Portale gratuito per la valorizzazione del territorio e delle sagre maremmane.</p>
        <p class="footer-privacy">🔒 Privacy 100%: Nessun tracciamento, nessun dato personale raccolto, nessun cookie di profilazione.</p>
        <p class="footer-links">
            <a href="https://sagre.spiritoindomito.it/">Calendario Completo</a> •
            <a href="https://spiritoindomito.it/" rel="noopener">Spirito Indomito</a>
        </p>
    </footer>
</body>
</html>
"""

for idx, ev in enumerate(events):
    name = ev.get("Nome Evento", "").strip()
    comune = ev.get("Comune / Frazione", "").strip()
    start_date = ev.get("Data Inizio", "").strip()
    end_date = ev.get("Data Fine", "").strip()
    desc = ev.get("Descrizione dell'Evento", "").strip()
    exact_loc = ev.get("Luogo Esatto", "").strip()
    giorni = ev.get("Giorni Effettivi", "").strip()
    rating = ev.get("Valutazione", "").strip()
    prog = ev.get("Programma Dettagliato", "").strip()
    slug = ev.get("slug", "")
    status = ev.get("_status", "upcoming")

    if not slug:
        continue

    iso_start = ""
    iso_end = ""
    try:
        if start_date:
            iso_start = "-".join(start_date.split("/")[::-1])
        if end_date:
            iso_end = "-".join(end_date.split("/")[::-1])
    except Exception:
        pass

    file_name = f"{slug}.html"
    page_url = f"{site_url}/eventi/{file_name}"
    main_comune = comune.split('(')[0].strip() or "Grosseto"
    area_label = get_maremma_area(comune)
    year_str = start_date.split('/')[-1] if start_date else '2026'
    date_range = start_date if start_date == end_date else f"{start_date} - {end_date}"

    page_title = html_lib.escape(f"{name} a {comune} {year_str} | Date, Programma e Info - Sagre Grosseto")
    clean_desc = html_lib.escape(
        f"Tutte le informazioni su {name} a {comune} ({date_range}): date, orari, programma, stand gastronomici tipici e indicazioni stradali in provincia di Grosseto.",
        quote=True
    )

    if status == 'active':
        status_badge_html = '<span class="status-badge status-active"><i class="fa-solid fa-circle-dot"></i> In corso ora</span>'
    elif status == 'upcoming':
        status_badge_html = '<span class="status-badge status-upcoming"><i class="fa-regular fa-calendar-check"></i> In programma</span>'
    else:
        status_badge_html = f'<span class="status-badge status-past"><i class="fa-solid fa-clock-rotate-left"></i> Edizione {html_lib.escape(year_str)} conclusa</span>'

    lead_section_html = f"""<div class="event-lead"><p>{html_lib.escape(desc)}</p></div>""" if desc else ""

    if prog and prog != desc:
        program_section_html = f"""
            <h2 class="section-heading">
                <i class="fa-solid fa-utensils"></i>
                <span>Dettagli dell'Evento e Programma</span>
            </h2>
            <div class="prose">
                {prog}
            </div>"""
    elif not desc:
        program_section_html = f"""
            <h2 class="section-heading">
                <i class="fa-solid fa-utensils"></i>
                <span>Dettagli dell'Evento</span>
            </h2>
            <div class="prose">
                <p>Appuntamento tradizionale a {html_lib.escape(comune)} ({html_lib.escape(date_range)}).</p>
            </div>"""
    else:
        program_section_html = ""

    # Find up to 4 related events prioritizing active/upcoming events first
    related = []
    seen_slugs = {slug}

    # 1. Same municipality AND active/upcoming
    for other in events:
        o_slug = other['slug']
        if o_slug not in seen_slugs and other.get('_status') in ('active', 'upcoming'):
            if other.get("Comune / Frazione", "").startswith(main_comune):
                related.append(other)
                seen_slugs.add(o_slug)
                if len(related) >= 4:
                    break

    # 2. Other active/upcoming events around index
    if len(related) < 4:
        total_n = len(events)
        for step in range(1, total_n):
            for sign in (1, -1):
                other = events[(idx + sign * step) % total_n]
                o_slug = other['slug']
                if o_slug not in seen_slugs and other.get('_status') in ('active', 'upcoming'):
                    related.append(other)
                    seen_slugs.add(o_slug)
                    if len(related) >= 4:
                        break
            if len(related) >= 4:
                break

    # 3. Fallback: same municipality (past)
    if len(related) < 4:
        for other in events:
            o_slug = other['slug']
            if o_slug not in seen_slugs and other.get("Comune / Frazione", "").startswith(main_comune):
                related.append(other)
                seen_slugs.add(o_slug)
                if len(related) >= 4:
                    break

    # 4. Fallback: any other event
    if len(related) < 4:
        for step in range(1, len(events)):
            other = events[(idx + step) % len(events)]
            o_slug = other['slug']
            if o_slug not in seen_slugs:
                related.append(other)
                seen_slugs.add(o_slug)
                if len(related) >= 4:
                    break

    related_cards_html = ""
    for r in related[:4]:
        r_name = html_lib.escape(r.get("Nome Evento", ""))
        r_comune = html_lib.escape(r.get("Comune / Frazione", ""))
        r_dates = html_lib.escape(f"{r.get('Data Inizio', '')} - {r.get('Data Fine', '')}")
        r_slug = r.get("slug", "")
        related_cards_html += f"""
                <a href="{r_slug}.html" class="related-card">
                    <div>
                        <h3 class="related-title">{r_name}</h3>
                        <p class="related-loc"><i class="fa-solid fa-location-dot"></i> {r_comune}</p>
                    </div>
                    <p class="related-meta">
                        <span><i class="fa-regular fa-calendar"></i> {r_dates}</span>
                        <span class="related-cta">Dettagli →</span>
                    </p>
                </a>"""

    related_section_html = f"""
            <section class="extra-section" aria-labelledby="related-heading">
                <h2 id="related-heading" class="section-heading">
                    <i class="fa-solid fa-compass"></i>
                    <span>Altre Sagre ed Eventi Consigliati in Maremma</span>
                </h2>
                <div class="related-grid">
                    {related_cards_html}
                </div>
            </section>"""

    offer_obj = {
        "@type": "Offer",
        "price": "0",
        "priceCurrency": "EUR",
        "url": page_url
    }
    if status in ('active', 'upcoming'):
        offer_obj["availability"] = "https://schema.org/InStock"
        if iso_start:
            offer_obj["validFrom"] = iso_start

    json_ld_obj = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {
                        "@type": "ListItem",
                        "position": 1,
                        "name": "Sagre Grosseto",
                        "item": f"{site_url}/"
                    },
                    {
                        "@type": "ListItem",
                        "position": 2,
                        "name": name,
                        "item": page_url
                    }
                ]
            },
            {
                "@type": "Event",
                "name": name,
                "description": desc or f"{name} a {comune}",
                "url": page_url,
                "isAccessibleForFree": True,
                "startDate": iso_start,
                "endDate": iso_end,
                "eventAttendanceMode": "https://schema.org/OfflineEventAttendanceMode",
                "eventStatus": "https://schema.org/EventScheduled",
                "location": {
                    "@type": "Place",
                    "name": exact_loc if exact_loc else comune,
                    "address": {
                        "@type": "PostalAddress",
                        "addressLocality": comune,
                        "addressRegion": "Toscana",
                        "addressCountry": "IT"
                    }
                },
                "image": [
                    f"{site_url}/Logo.png"
                ],
                "organizer": {
                    "@type": "Organization",
                    "name": f"Comitato Festeggiamenti {comune}",
                    "url": f"{site_url}/"
                },
                "offers": offer_obj,
                "performer": {
                    "@type": "PerformingGroup",
                    "name": f"Comitato e Artisti Locali {comune}"
                }
            }
        ]
    }
    json_ld = json.dumps(json_ld_obj, ensure_ascii=False, indent=2).replace('</', '<\\/')

    is_new = ev.get("Novità", "").strip().upper() in ["NEW", "SI", "SÌ"]
    new_badge_header = (
        '<span class="new-comic-badge"><i class="fa-solid fa-bolt"></i>'
        '<span>NOVITÀ / NEW • Ultima sagra inserita</span></span>'
        if is_new else ""
    )

    maps_query_str = f"{exact_loc}, {comune}, Provincia di Grosseto, Toscana" if exact_loc else f"{comune}, Provincia di Grosseto, Toscana"

    robots_meta = "index, follow" if status in ('active', 'upcoming') else "noindex, follow"

    full_html = html_template.format(
        title=page_title,
        description=clean_desc,
        robots_meta=robots_meta,
        url=page_url,
        name_esc=html_lib.escape(name),
        location_esc=html_lib.escape(comune),
        area_esc=html_lib.escape(area_label),
        main_comune_esc=html_lib.escape(main_comune),
        date_range_esc=html_lib.escape(date_range),
        giorni_esc=html_lib.escape(giorni if giorni else "Tutti i giorni dell'evento"),
        exact_location_esc=html_lib.escape(exact_loc if exact_loc else comune),
        rating_esc=html_lib.escape(rating if rating else "Non disponibile"),
        status_badge_html=status_badge_html,
        new_badge_header=new_badge_header,
        lead_section_html=lead_section_html,
        program_section_html=program_section_html,
        maps_query=quote_plus(maps_query_str),
        related_section=related_section_html,
        json_ld=json_ld
    )

    with open(os.path.join(out_dir, file_name), 'w', encoding='utf-8') as f_out:
        f_out.write(full_html)

    if status in ('active', 'upcoming'):
        sitemap_urls.append(f"""  <url>
    <loc>{page_url}</loc>
    <lastmod>{today_iso}</lastmod>
    <changefreq>weekly</changefreq>
    <priority>0.8</priority>
  </url>""")

# --- GENERAZIONE REDIRECT STORICI PER VECCHI SLUG INDICIZZATI DA GOOGLE ---
HISTORICAL_REDIRECTS = {
    'sapori-dautunno-massa-marittima-fraz-tatti': 'sapori-dautunno-29-edizione-massa-marittima-fraz-tatti',
    'gustatus-orbetello': 'gustatus-21-edizione-orbetello',
    'festa-del-buco-unto-civitella-paganico-fraz-civitella-marittima': 'festa-del-buco-unto-19-edizione-civitella-paganico-fraz-civitella-marittima',
    'festa-delle-streghe-manciano-fraz-montemerano': 'festa-delle-streghe-15-edizione-manciano-fraz-montemerano',
    'festa-delle-cantine-sorano': 'festa-delle-cantine-di-sorano-sorano',
    'festa-dellolio-novo-manciano-fraz-marsiliana': 'festa-dellolio-novo-di-marsiliana-manciano-fraz-marsiliana',
    'santi-vinai-pitigliano': 'santi-vinai-festa-del-vino-novello-e-dellolio-nuovo-pitigliano',
    'festa-delle-cantine-santi-vinai-pitigliano': 'santi-vinai-festa-del-vino-novello-e-dellolio-nuovo-pitigliano',
    'cantine-aperte-a-san-martino-varie-localit-provincia-di-grosseto': 'cantine-aperte-a-san-martino-varie-localita-provincia-di-grosseto',
    'sagra-del-baccal-magliano-in-toscana-fraz-santandrea': 'sagra-del-baccala-magliano-in-toscana-fraz-santandrea'
}

for old_slug, target_slug in HISTORICAL_REDIRECTS.items():
    redir_html = f"""<!DOCTYPE html>
<html lang="it">
<head>
    <meta charset="UTF-8">
    <meta name="robots" content="noindex, follow">
    <meta http-equiv="refresh" content="0; url={site_url}/eventi/{target_slug}.html">
    <link rel="canonical" href="{site_url}/eventi/{target_slug}.html">
    <title>Reindirizzamento in corso...</title>
    <script>window.location.replace("{site_url}/eventi/{target_slug}.html");</script>
</head>
<body style="font-family:'Plus Jakarta Sans',sans-serif; text-align:center; padding:60px 20px; color:#475569; background-color:#fdf8f5;">
    <p style="font-size:18px; font-weight:bold; margin-bottom:12px;">Reindirizzamento alla scheda evento aggiornata...</p>
    <p><a href="{site_url}/eventi/{target_slug}.html" style="color:#c35b23; font-weight:bold; text-decoration:underline;">Clicca qui se non vieni reindirizzato automaticamente</a></p>
</body>
</html>"""
    with open(os.path.join(out_dir, f"{old_slug}.html"), 'w', encoding='utf-8') as f_redir:
        f_redir.write(redir_html)

print(f"Generated {len(HISTORICAL_REDIRECTS)} historical redirect files with noindex, follow.")

# Scrive sitemap.xml (solo Homepage + eventi attivi/prossimi)
sitemap_content = """<?xml version="1.0" encoding="UTF-8"?>
<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
""" + "\n".join(sitemap_urls) + "\n</urlset>"

with open('sitemap.xml', 'w', encoding='utf-8') as f_sitemap:
    f_sitemap.write(sitemap_content)

print(f"Generated {len(events)} SEO static pages and updated sitemap.xml with {len(sitemap_urls)} active/upcoming URLs.")

# --- INJECT STATIC PRE-RENDERED CARDS & INTERNAL DIRECTORY INTO index.html ---
ssr_cards = []
for ev in upcoming_for_ssr:
    n = html_lib.escape(ev.get("Nome Evento", ""))
    c = html_lib.escape(ev.get("Comune / Frazione", ""))
    d_start = ev.get("Data Inizio", "")
    d_end = ev.get("Data Fine", "")
    desc_text = html_lib.escape(ev.get("Descrizione dell'Evento", ""))
    luogo = html_lib.escape(ev.get("Luogo Esatto", "") or ev.get("Comune / Frazione", ""))
    s = ev.get("slug", "")
    is_new = ev.get("Novità", "").strip().upper() in ["NEW", "SI", "SÌ"]
    top_banner_ssr = '<div class="h-3.5 bg-gradient-to-r from-red-600 via-orange-500 to-amber-500 relative"></div>' if is_new else '<div class="h-3 relative bg-gradient-to-r from-maremma-600 to-olive-600"></div>'
    new_badge_ssr = """        <div class="absolute top-1.5 left-4 z-20 pointer-events-none">
            <span class="relative inline-flex items-center gap-1 px-3 py-0.5 rounded-full bg-gradient-to-r from-red-600 via-orange-500 to-amber-400 text-white font-black text-[11px] tracking-wider uppercase shadow-md border-2 border-white select-none animate-comic-bubble">
                <i class="fa-solid fa-bolt text-yellow-200 text-[10px] animate-comic-sparkle"></i>
                <span>NEW!</span>
                <span class="absolute -bottom-1 left-3 w-1.5 h-1.5 bg-orange-600 rotate-45 transform pointer-events-none"></span>
            </span>
        </div>""" if is_new else ""
    date_label = html_lib.escape(d_start if d_start == d_end else f"{d_start} - {d_end}")
    border_class = "border-orange-300 ring-2 ring-orange-400/20 shadow-orange-500/10" if is_new else "border-slate-100"
    ssr_cards.append(f"""            <article class="bg-white rounded-2xl border {border_class} shadow-sm relative flex flex-col justify-between overflow-hidden">
                {top_banner_ssr}
                {new_badge_ssr}
                <div class="p-5 flex-1 flex flex-col justify-between">
                    <div>
                        <div class="flex items-center justify-between text-xs text-maremma-700 font-semibold mb-2 pt-1">
                            <span><i class="fa-regular fa-calendar mr-1"></i>{date_label}</span>
                            <span><i class="fa-solid fa-location-dot text-rose-500 mr-1"></i>{c}</span>
                        </div>
                        <h3 class="text-lg font-bold font-serif text-slate-800 mb-2">
                            <a href="eventi/{s}.html" class="hover:text-maremma-600 transition-colors">{n}</a>
                        </h3>
                        <p class="text-xs text-slate-600 leading-relaxed line-clamp-3 mb-3">{desc_text}</p>
                    </div>
                    <div class="pt-3 border-t border-slate-100 flex items-center justify-between text-xs">
                        <span class="text-slate-400 truncate max-w-[65%]">{luogo}</span>
                        <a href="eventi/{s}.html" class="font-bold text-maremma-600 hover:text-maremma-800">Programma & Menu →</a>
                    </div>
                </div>
            </article>""")

ssr_cards_html = "\n".join(ssr_cards)

# 2. Build directory links split into upcoming/active (open) and past 2026 archive (collapsed)
upcoming_sorted = sorted(
    [ev for ev in events if ev.get('_status') in ('active', 'upcoming')],
    key=lambda x: x.get('Nome Evento', '').lower()
)
past_sorted = sorted(
    [ev for ev in events if ev.get('_status') == 'past'],
    key=lambda x: x.get('Nome Evento', '').lower()
)


def build_dir_grid(ev_list):
    links = []
    for ev in ev_list:
        n = html_lib.escape(ev.get('Nome Evento', ''))
        c = html_lib.escape(ev.get('Comune / Frazione', '').split('(')[0].strip())
        s = ev.get('slug', '')
        links.append(
            f'<a href="eventi/{s}.html" class="p-2 rounded-xl bg-white border border-slate-200/70 hover:border-maremma-500 hover:text-maremma-700 transition-colors flex items-center justify-between gap-1 shadow-2xs truncate" title="{n} a {c}">'
            f'<span class="truncate font-medium">{n}</span>'
            f'<span class="text-[10px] text-slate-400 shrink-0 font-normal">{c}</span></a>'
        )
    return "\n".join(links)


upcoming_grid_html = build_dir_grid(upcoming_sorted)
past_grid_html = build_dir_grid(past_sorted)

past_archive_block = ""
if past_sorted:
    past_archive_block = f"""
                <details class="group bg-slate-50/70 p-4 rounded-2xl border border-slate-200/60 cursor-pointer mt-3">
                    <summary class="font-semibold text-slate-700 list-none flex justify-between items-center text-sm">
                        <span class="flex items-center gap-2">
                            <i class="fa-solid fa-clock-rotate-left text-slate-400"></i>
                            <span>Archivio Edizioni 2026 Concluse ({len(past_sorted)})</span>
                        </span>
                        <i class="fa-solid fa-chevron-down text-slate-400 group-open:rotate-180 transition-transform"></i>
                    </summary>
                    <p class="mt-3 text-xs text-slate-500 leading-relaxed">
                        Storico delle sagre e manifestazioni già svolte nel 2026, utile per consultare i programmi e le edizioni tradizionali sul territorio:
                    </p>
                    <div class="mt-4 pt-3 border-t border-slate-200/60 grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-2 text-xs">
{past_grid_html}
                    </div>
                </details>"""

directory_block = f"""<!-- SEO_EVENT_DIRECTORY_START -->
            <div class="pt-6 border-t border-slate-100">
                <details open class="group bg-slate-50 p-4 rounded-2xl border border-slate-200/60 cursor-pointer">
                    <summary class="font-semibold text-slate-800 list-none flex justify-between items-center text-sm sm:text-base">
                        <span class="flex items-center gap-2">
                            <i class="fa-solid fa-book-open text-maremma-600"></i>
                            <span>Prossime Sagre ed Eventi in Programma ({len(upcoming_sorted)})</span>
                        </span>
                        <i class="fa-solid fa-chevron-down text-slate-400 group-open:rotate-180 transition-transform"></i>
                    </summary>
                    <p class="mt-3 text-xs text-slate-500 leading-relaxed">
                        Consulta le schede informative ufficiali con date, programma dettagliato, menu gastronomico e indicazioni stradali per i prossimi eventi in Maremma:
                    </p>
                    <div class="mt-4 pt-3 border-t border-slate-200/60 grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-2 text-xs">
{upcoming_grid_html}
                    </div>
                </details>{past_archive_block}
            </div>
            <!-- SEO_EVENT_DIRECTORY_END -->"""

if os.path.exists('index.html'):
    with open('index.html', 'r', encoding='utf-8') as f:
        idx_content = f.read()

    idx_norm = idx_content.replace('\r\n', '\n')

    # Update static counters and badges in index.html for 100% SSR consistency
    idx_norm = re.sub(
        r'(<span id="heroSyncBadge"[^>]*>).*?(</span>)',
        lambda m: f"{m.group(1)}{len(events)} Sagre aggiornate oggi{m.group(2)}",
        idx_norm
    )
    idx_norm = re.sub(
        r'(<h3 id="statTotal"[^>]*>).*?(</h3>)',
        lambda m: f"{m.group(1)}{len(events)}{m.group(2)}",
        idx_norm
    )
    idx_norm = re.sub(
        r'(<h3 id="statActive"[^>]*>).*?(</h3>)',
        lambda m: f"{m.group(1)}{active_now_count}{m.group(2)}",
        idx_norm
    )
    idx_norm = re.sub(
        r'(<h3 id="statTopRating"[^>]*>).*?(</h3>)',
        lambda m: f"{m.group(1)}{html_lib.escape(top_rating_name)}{m.group(2)}",
        idx_norm
    )
    idx_norm = re.sub(
        r'(<h3 id="statTopComune"[^>]*>).*?(</h3>)',
        lambda m: f"{m.group(1)}{html_lib.escape(top_comune_name)}{m.group(2)}",
        idx_norm
    )
    idx_norm = re.sub(
        r'(<span id="eventsCountBadge"[^>]*>).*?(</span>)',
        lambda m: f"{m.group(1)}{len(upcoming_for_ssr)}{m.group(2)}",
        idx_norm
    )

    # Sync CSV cache-busting query string in index.html
    idx_norm = re.sub(
        r'sagre\.csv\?v=\d+',
        f'sagre.csv?v={today_compact}',
        idx_norm
    )

    # Update static pre-rendered cards inside #eventsContainer
    idx_norm = re.sub(
        r'(<div id="eventsContainer"[^>]*>)(.*?)(</div>\s*<!-- Empty State -->)',
        lambda m: f"{m.group(1)}\n{ssr_cards_html}\n        {m.group(3)}",
        idx_norm,
        flags=re.DOTALL
    )

    if '<!-- SEO_EVENT_DIRECTORY_START -->' in idx_norm:
        idx_norm = re.sub(
            r'<!-- SEO_EVENT_DIRECTORY_START -->.*?<!-- SEO_EVENT_DIRECTORY_END -->',
            directory_block,
            idx_norm,
            flags=re.DOTALL
        )
        print("Updated SEO event directory and static SSR cards in index.html")
    else:
        insert_marker = '<hr class="border-slate-100 my-4">'
        if insert_marker in idx_norm:
            idx_norm = idx_norm.replace(insert_marker, directory_block + "\n\n            " + insert_marker, 1)
            print("Inserted SEO event directory into index.html")
        else:
            print("WARNING: insert_marker not found in index.html")

    with open('index.html', 'w', encoding='utf-8') as f:
        f.write(idx_norm)

print("Done complete SEO build and index update.")
