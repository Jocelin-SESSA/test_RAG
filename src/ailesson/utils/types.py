from typing import TypedDict


class Source(TypedDict):
    name: str
    pdf_url: str
    slug: str


class Speciality(TypedDict):
    name: str
    sources: list[Source]
