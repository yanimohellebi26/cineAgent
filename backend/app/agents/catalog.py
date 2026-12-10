"""Static catalogue: the directors and genres the user can pick from."""

from __future__ import annotations

from typing import TypedDict


class Director(TypedDict):
    id: str
    name: str
    style: str


DIRECTORS: dict[str, Director] = {
    d["id"]: d
    for d in (
        Director(
            id="nolan",
            name="Christopher Nolan",
            style="Non-linear time, intercut parallel timelines, practical spectacle, "
            "characters defined by obsession and sacrifice, endings that withhold certainty.",
        ),
        Director(
            id="tarantino",
            name="Quentin Tarantino",
            style="Chaptered structure, long tension-building dialogue about something "
            "trivial, sudden stylised violence, revenge, pop-culture references.",
        ),
        Director(
            id="wes_anderson",
            name="Wes Anderson",
            style="Symmetrical tableaux, deadpan delivery, pastel palettes, melancholy "
            "families, chapter titles, whimsy hiding grief.",
        ),
        Director(
            id="miyazaki",
            name="Hayao Miyazaki",
            style="Quiet moments of wonder, nature with a will of its own, no pure "
            "villains, flight, young protagonists who grow through kindness.",
        ),
        Director(
            id="kubrick",
            name="Stanley Kubrick",
            style="Cold, clinical framing, one-point perspective, dehumanising systems, "
            "irony, ambiguity, music in counterpoint to the image.",
        ),
        Director(
            id="villeneuve",
            name="Denis Villeneuve",
            style="Monumental scale, slow dread, sparse dialogue, heavy sound design, "
            "moral weight, protagonists dwarfed by forces beyond them.",
        ),
        Director(
            id="coppola",
            name="Francis Ford Coppola",
            style="Operatic family tragedy, power that corrupts, ritual set against "
            "violence (baptism montage), chiaroscuro lighting.",
        ),
        Director(
            id="lynch",
            name="David Lynch",
            style="Dream logic, suburban surfaces hiding rot, uncanny humour, doubled "
            "identities, industrial hum, endings that open rather than close.",
        ),
    )
}

GENRES: list[str] = [
    "horror",
    "comedy",
    "romance",
    "science fiction",
    "thriller",
    "musical",
    "western",
    "film noir",
    "fairy tale",
    "documentary",
]
