"""Forma de `db/seed/seed_catalog.json`, el Catálogo semilla curado."""

from typing import Annotated, Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

from app.contracts.albums import Family

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class SeedModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SeedStyle(SeedModel):
    id: Text
    name: Text
    family: Family
    description: Text


class SeedMusician(SeedModel):
    id: Text
    name: Text
    main_instrument: Text | None
    country: Text | None
    mbid: UUID


class SeedCredit(SeedModel):
    musician_id: Text
    role: Literal["leader", "sideman", "producer"]
    instrument: Text
    session_date: Text | None = None


class SeedAlbum(SeedModel):
    id: Text
    title: Text
    year: int
    label: Text
    studio_or_session: Text | None
    documentary_summary: Text
    tracks: Annotated[list[Text], Field(min_length=1)]
    mbid: UUID
    source_url: Text
    # El primero es el principal: de ahí sale la `family` del álbum.
    styles: Annotated[list[Text], Field(min_length=1)]
    musicians: Annotated[list[SeedCredit], Field(min_length=1)]


class SeedRelation(SeedModel):
    source_album_id: Text
    target_album_id: Text
    type: Literal["influence", "stylistic_bridge", "same_scene", "musical_response"]
    documentary_explanation: Text
    source_url: Text


class SeedCatalog(SeedModel):
    styles: list[SeedStyle]
    musicians: list[SeedMusician]
    albums: list[SeedAlbum]
    relations: list[SeedRelation]
