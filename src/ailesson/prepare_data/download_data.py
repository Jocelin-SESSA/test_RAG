import requests
from bs4 import BeautifulSoup
from urllib.parse import urljoin
import json
from typing import List, TypedDict
from pathlib import Path
import re
import unicodedata

SOURCE_URL = "https://www.hug.ch/medecine-premier-recours/strategies-par-systemes"
BASE_URL = "https://www.hug.ch"


class Source(TypedDict):
    name: str
    pdf_url: str
    slug: str


class Speciality(TypedDict):
    name: str
    sources: List[Source]


GET_LIST_DATA_PATH = Path("data/list.json")


def slugify(text: str) -> str:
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
    file_path = Path(GET_LIST_DATA_PATH)
    if file_path.exists():
        with file_path.open("r", encoding="utf-8") as file:
            print("Loading speciality list from cache...")
            data: List[Speciality] = json.load(file)
            return data

    html = requests.get(SOURCE_URL).text
    soup = BeautifulSoup(html, "html.parser")
    specialities: List[Speciality] = []

    for title_block in soup.find_all(class_="paragraph--type--hug-paragraphs-title"):
        title_element = title_block.find("h2")
        if not title_element:
            continue

        speciality_name = title_element.get_text(strip=True)
        speciality_slug = slugify(speciality_name)

        parent = title_block.parent
        if not parent:
            continue

        next_block = parent.find_next_sibling()
        sources: List[Source] = []

        while next_block and not next_block.select_one(
            ".paragraph--type--hug-paragraphs-title"
        ):
            if "hug-paragraphs-button" in (next_block.get("class") or []):
                next_block = next_block.find_next_sibling()
                continue

            for attachement in next_block.select(".attachment-block"):
                if attachement.find_parent(class_="hug-paragraphs-button"):
                    continue

                name_el = attachement.select_one(".attachment-title")
                name = name_el.get_text(strip=True) if name_el else ""
                if not name:
                    continue

                link_el = attachement.select_one("a.attachment-link")
                link = link_el.get("href") if link_el else ""
                if not isinstance(link, str):
                    continue

                pdf_url = urljoin(BASE_URL, link) if link else ""

                if not pdf_url:
                    continue

                source_slug = slugify(name)
                slug = f"{speciality_slug}_{source_slug}"

                sources.append({"name": name, "pdf_url": pdf_url, "slug": slug})

            next_block = next_block.find_next_sibling()

        specialities.append({"name": speciality_name, "sources": sources})

    with open(GET_LIST_DATA_PATH, "w", encoding="utf-8") as file:
        json.dump(specialities, file, ensure_ascii=False, indent=2)

    return specialities


GET_PDFS_DATA_PATH = Path("data/pdfs")


def get_pdfs(specialities: List[Speciality]):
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

            print(f"  ⬇️  Downloading {slug}...")
            response = requests.get(source["pdf_url"], timeout=30)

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
