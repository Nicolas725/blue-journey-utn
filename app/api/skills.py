"""Las skills de `skills/<name>/SKILL.md` y el router por reglas que elige una (docs/contratos/skills-y-mcp.md §11)."""

import os
import re
import unicodedata
from dataclasses import dataclass
from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict

from app.contracts.cowork import View

DEFAULT_SKILLS_DIR = Path(__file__).parents[2] / "skills"


class Triggers(BaseModel):
    model_config = ConfigDict(extra="forbid")

    views: list[View]
    keywords: list[str]


class Skill(BaseModel):
    """El frontmatter de una `SKILL.md`."""

    model_config = ConfigDict(extra="forbid")

    name: str
    version: str
    enabled: bool
    description: str
    triggers: Triggers
    allowed_mcp_resources: list[str]
    allowed_mcp_tools: list[str]
    requires_hitl: bool
    temperature: float
    output_model: str


@dataclass(frozen=True)
class LoadedSkill:
    """La skill de la vuelta, ya con el cuerpo de su `SKILL.md`: el prompt de sistema."""

    skill: Skill
    prompt: str


class SkillRouter:
    """Conoce los frontmatters de las skills, leídos al arrancar. El cuerpo se lee recién en `load`."""

    def __init__(self, directory: Path) -> None:
        skills = [(path, read_frontmatter(path)) for path in sorted(directory.glob("*/SKILL.md"))]
        self._paths = {skill.name: path for path, skill in skills}
        self._by_name = {skill.name: skill for _, skill in skills}
        self._skills = [skill for _, skill in skills if skill.enabled]

    def matches(self, view: View, human_intent: str) -> list[Skill]:
        """Las skills habilitadas de esa vista con alguna palabra clave al comienzo de una palabra del texto."""
        text = normalize(human_intent)
        return [
            skill
            for skill in self._skills
            if view in skill.triggers.views and any(normalize(keyword) in text for keyword in skill.triggers.keywords)
        ]

    def find(self, name: str) -> Skill:
        """Una skill por su nombre, aunque ya no esté habilitada: puede haber dejado Propuestas pendientes."""
        return self._by_name[name]

    def load(self, skill: Skill) -> LoadedSkill:
        _, _, body = self._paths[skill.name].read_text(encoding="utf-8").split("---\n", 2)
        return LoadedSkill(skill, body.strip())


def create_skill_router() -> SkillRouter:
    return SkillRouter(Path(os.environ.get("SKILLS_DIR", DEFAULT_SKILLS_DIR)))


def read_frontmatter(path: Path) -> Skill:
    """Lee solo hasta el `---` que cierra el frontmatter."""
    lines: list[str] = []
    with path.open(encoding="utf-8") as file:
        if file.readline() == "---\n":
            for line in file:
                if line == "---\n":
                    return Skill.model_validate(yaml.safe_load("".join(lines)))
                lines.append(line)
    raise ValueError(f"{path} no tiene un frontmatter entre dos líneas `---`")


def normalize(text: str) -> str:
    """Minúsculas, sin tildes ni signos (`ñ` → `n`), con un espacio delante de cada palabra."""
    decomposed = unicodedata.normalize("NFD", text.lower())
    without_accents = "".join(character for character in decomposed if not unicodedata.combining(character))
    return "".join(f" {word}" for word in re.findall(r"[^\W_]+", without_accents))
