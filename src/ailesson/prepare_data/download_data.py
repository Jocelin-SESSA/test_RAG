import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import json
import re
import unicodedata
from ..utils.types import Speciality, Source
from ..utils.paths import GET_LIST_DATA_PATH, GET_PDFS_DATA_PATH

SOURCE_URL = "https://mft.ffessm.fr/pages/documents"
BASE_URL = "https://mft.ffessm.fr"
API_MANUELS = "https://api.ffessm.fr/V1/Commissions/ManuelFormationList"


def slugify(text: str):
    return re.sub(
        r"[-\s]+",
        "-",
        re.sub(
            r"[^\w\s-]",
            "",
            unicodedata.normalize("NFKD", text)
            .encode("ascii", "ignore")
            .decode("ascii")
            .lower(),
        ),
    ).strip("-")


def get_list():
#    if GET_LIST_DATA_PATH.exists():
 #       with GET_LIST_DATA_PATH.open("r", encoding="utf-8") as file:
   #          print("Loading speciality list from cache...")
    #        data: list[Speciality] = json.load(file)
     #       return data

    # First, try rendering the JS page with Playwright to extract links (preferred)
    specialities: list[Speciality] = []
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(SOURCE_URL, wait_until="networkidle", timeout=30000)
            content = page.content()
            try:
                with open("data.html", "w", encoding="utf-8") as f:
                    f.write(content)
            except Exception:
                pass

            soup = BeautifulSoup(content, "html.parser")
            # collect all anchors to pdf
            pdf_anchors = [a for a in soup.find_all("a", href=True) if ".pdf" in str(a.get("href")).lower()]
            if pdf_anchors:
                groups: dict[str, list[dict]] = {}
                for a in pdf_anchors:
                    href = a.get("href")
                    name = a.get_text(strip=True) or str(href).split("/")[-1]
                    # find nearest previous heading
                    prev_h = a.find_previous(["h1", "h2", "h3"])
                    domaine = prev_h.get_text(strip=True) if prev_h else "Documents"
                    groups.setdefault(domaine, []).append({"name": name, "href": href})

                for domaine, entries in groups.items():
                    domaine_slug = slugify(domaine)
                    sources: list[Source] = []
                    for e in entries:
                        pdf_url = urljoin(BASE_URL, e["href"])
                        source_slug = slugify(e["name"])
                        slug = f"{domaine_slug}_{source_slug}"
                        sources.append({"name": e["name"], "pdf_url": pdf_url, "slug": slug})
                    if sources:
                        specialities.append({"name": domaine, "sources": sources})

                try:
                    GET_LIST_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
                except Exception:
                    pass
                with open(GET_LIST_DATA_PATH, "w", encoding="utf-8") as file:
                    json.dump(specialities, file, ensure_ascii=False, indent=2)
                browser.close()
                return specialities
            browser.close()
    except Exception:
        # Playwright not available or failed — continue to API fallback
        pass

    # Next try the official API which provides metadata for manuals
    try:
        resp = requests.get(API_MANUELS, timeout=15)
        if resp.status_code == 200:
            items = resp.json()
            # group by Domaine
            groups: dict[str, list[dict]] = {}
            for it in items:
                domaine = (it.get("Domaine") or "Autres").strip()
                nom = (it.get("Nom") or "").strip()
                idv = it.get("Id") or ""
                groups.setdefault(domaine, []).append({"nom": nom, "id": idv})

            for domaine, entries in groups.items():
                sources: list[Source] = []
                domaine_slug = slugify(domaine)
                for e in entries:
                    name = e["nom"]
                    idv = e.get("id") or ""
                    # Construct the public download URL exposed by the site API
                    pdf_url = f"{API_MANUELS}/Download/{idv}" if idv else ""
                    source_slug = slugify(name + ("_" + idv[:8] if idv else ""))
                    slug = f"{domaine_slug}_{source_slug}"
                    sources.append({"name": name, "pdf_url": pdf_url, "slug": slug})

                if sources:
                    specialities.append({"name": domaine, "sources": sources})
            # write the raw HTML/text for debugging convenience
            try:
                with open("data.html", "w", encoding="utf-8") as f:
                    f.write(resp.text)
            except Exception:
                pass
            print(f"Loaded {sum(len(s['sources']) for s in specialities)} items from API")
            # persist result
            try:
                GET_LIST_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
            except Exception:
                pass
            with open(GET_LIST_DATA_PATH, "w", encoding="utf-8") as file:
                json.dump(specialities, file, ensure_ascii=False, indent=2)
            return specialities
    except Exception:
        # Fall back to scraping the page when API fails
        pass

    # Try rendering the JS page with Playwright to extract links if available
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto(SOURCE_URL, wait_until="networkidle", timeout=30000)
            content = page.content()
            try:
                with open("data.html", "w", encoding="utf-8") as f:
                    f.write(content)
            except Exception:
                pass

            soup = BeautifulSoup(content, "html.parser")
            # collect all anchors to pdf
            pdf_anchors = [a for a in soup.find_all("a", href=True) if ".pdf" in str(a.get("href")).lower()]
            if pdf_anchors:
                groups: dict[str, list[dict]] = {}
                for a in pdf_anchors:
                    href = a.get("href")
                    name = a.get_text(strip=True) or str(href).split("/")[-1]
                    # find nearest previous heading
                    prev_h = a.find_previous(["h1", "h2", "h3"])
                    domaine = prev_h.get_text(strip=True) if prev_h else "Documents"
                    groups.setdefault(domaine, []).append({"name": name, "href": href})

                for domaine, entries in groups.items():
                    domaine_slug = slugify(domaine)
                    sources: list[Source] = []
                    for e in entries:
                        pdf_url = urljoin(BASE_URL, e["href"])
                        source_slug = slugify(e["name"])
                        slug = f"{domaine_slug}_{source_slug}"
                        sources.append({"name": e["name"], "pdf_url": pdf_url, "slug": slug})
                    if sources:
                        specialities.append({"name": domaine, "sources": sources})

                try:
                    GET_LIST_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
                except Exception:
                    pass
                with open(GET_LIST_DATA_PATH, "w", encoding="utf-8") as file:
                    json.dump(specialities, file, ensure_ascii=False, indent=2)
                browser.close()
                return specialities
            browser.close()
    except Exception:
        # Playwright not available or failed — continue to static fallback
        pass

    # Fallback: fetch the static page and try to parse links (previous logic)
    html = requests.get(SOURCE_URL).text
    with open("data.html", "w", encoding="utf-8") as f:
        f.write(html)
    
    print("Saved HTML to data.html")
    soup = BeautifulSoup(html, "html.parser")

    # Strategy: find headings (h1/h2/h3) and collect all PDF links until the next heading.
    headings = soup.find_all(["h1", "h2", "h3"])
    for heading in headings:
        speciality_name = heading.get_text(strip=True)
        speciality_slug = slugify(speciality_name)

        sources: list[Source] = []

        # iterate siblings until the next heading
        node = heading.find_next_sibling()
        while node and node.name not in ("h1", "h2", "h3"):
            # find all anchors that link to a PDF
            for a in node.find_all("a", href=True):
                href = a.get("href")
                if not href:
                    continue

                # consider links ending with .pdf or containing .pdf in path
                if ".pdf" not in str(href).lower():
                    continue

                name = a.get_text(strip=True) or str(href).split("/")[-1]
                pdf_url = urljoin(BASE_URL, href)
                source_slug = slugify(name)
                slug = f"{speciality_slug}_{source_slug}"

                sources.append({"name": name, "pdf_url": pdf_url, "slug": slug})

            node = node.find_next_sibling()

        if sources:
            specialities.append({"name": speciality_name, "sources": sources})

    # Ensure parent directory exists before writing the list file
    try:
        GET_LIST_DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    except Exception:
        pass

    with open(GET_LIST_DATA_PATH, "w", encoding="utf-8") as file:
        json.dump(specialities, file, ensure_ascii=False, indent=2)

    return specialities


def get_pdfs(specialities: list[Speciality]):
    GET_PDFS_DATA_PATH.mkdir(parents=True, exist_ok=True)

    total_sources = sum(len(spec["sources"]) for spec in specialities)
    downloaded = 0
    skipped = 0

    print(f"Starting download of {total_sources} PDFs...")

    for speciality in specialities:
        for source in speciality["sources"]:
            slug = source["slug"]
            pdf_path = GET_PDFS_DATA_PATH / f"{slug}.pdf"

            if pdf_path.exists():
                skipped += 1
                print(f"  ⏭️  Skipping {slug} (already exists)")
                continue

            pdf_url = source.get("pdf_url") or ""
            if not isinstance(pdf_url, str) or not pdf_url.strip():
                skipped += 1
                print(f"  ⏭️  Skipping {slug} (no pdf_url)")
                continue

            print(f"  ⬇️  Downloading {slug}...")
            try:
                response = requests.get(pdf_url, timeout=30)
            except Exception as e:
                print(f"  ❌ Failed to download {slug}: {e}")
                continue

            with open(pdf_path, "wb") as file:
                file.write(response.content)

            downloaded += 1
            print(f"  ✅ Downloaded {slug}")

    print("\nDownload complete!")
    print(f"  Downloaded: {downloaded}")
    print(f"  Skipped: {skipped}")

    return {"downloaded": downloaded, "skipped": skipped}


def download_data():
    specialities = get_list()
    speciality_count = len(specialities)
    source_count = sum(len(speciality["sources"]) for speciality in specialities)
    print(
        f"Found {speciality_count} specialities, for a total of {source_count} sources."
    )
    get_pdfs(specialities)
    return specialities
