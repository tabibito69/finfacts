"""Declare each callable tool once. Its schema also validates incoming arguments."""

from dataclasses import dataclass
from typing import Callable

from pydantic import BaseModel, ConfigDict, Field, model_validator

from tools.shark_tools import (
    compare_sharks, find_sharks, get_shark_species, search_knowledge, size_in_humans,
)


@dataclass(frozen=True)
class Tool:
    description: str
    inputs: type[BaseModel]
    run: Callable

    def declaration(self, name):
        return {
            "name": name,
            "description": self.description,
            "parameters": self.inputs.model_json_schema(),
        }


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class SearchInput(Strict):
    query: str = Field(min_length=2, max_length=200, description="Short English keywords, e.g. 'shark teeth replace'.")


class SpeciesInput(Strict):
    name: str = Field(min_length=2, max_length=60, description="Shark species name, e.g. 'whale shark' or 'hammerhead'.")


class FindInput(Strict):
    diet_type: str = Field(default="", max_length=20, description="Optional: 'carnivore' or 'filter feeder'.")
    status: str = Field(default="", max_length=30, description="Optional IUCN status: Vulnerable, Endangered, Critically Endangered, Near Threatened.")
    habitat: str = Field(default="", max_length=30, description="Optional habitat keyword, e.g. 'reef', 'river', 'open ocean'.")
    min_length_m: float = Field(default=0.0, ge=0, le=20, description="Optional minimum maximum-length in meters.")
    philippines_only: bool = Field(default=False, description="True to list only species found or reported in the Philippines.")


class CompareInput(Strict):
    shark_a: str = Field(min_length=2, max_length=60, description="First species.")
    shark_b: str = Field(min_length=2, max_length=60, description="Second species.")


class SizeInput(Strict):
    shark: str = Field(min_length=2, max_length=60, description="Species name.")
    human_height_m: float = Field(default=1.7, ge=0.5, le=2.5, description="Person's height in meters; use the user's profile height if known.")


TOOLS: dict[str, Tool] = {
    "search_knowledge": Tool(
        "Search the shark knowledge base (biology, diet and hunting, reproduction, myths and facts, conservation, "
        "sharks in the Philippines, safety in the water). Use for general how and why questions. Returns passages "
        "with sources, or no_match.", SearchInput, search_knowledge),
    "get_shark_species": Tool(
        "Get the profile of one shark species: size, diet, habitat, conservation status, lifespan, fun fact. "
        "Use when the user asks about a specific shark.", SpeciesInput, get_shark_species),
    "find_sharks": Tool(
        "List species that match filters such as diet type, conservation status, habitat, minimum size or "
        "Philippine presence. Use for questions like 'which sharks are endangered' or 'sharks in the Philippines'.",
        FindInput, find_sharks),
    "compare_sharks": Tool(
        "Compare two shark species side by side (size, diet, status, lifespan). Use for 'X vs Y' questions.",
        CompareInput, compare_sharks),
    "size_in_humans": Tool(
        "Convert a shark's maximum length into how many people lying end to end. Use for size questions and "
        "use the user's height from the profile if known.", SizeInput, size_in_humans),
}
