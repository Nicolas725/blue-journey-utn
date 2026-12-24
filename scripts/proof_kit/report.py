from datetime import datetime
from typing import Literal


class Report:
    """El reporte Markdown de una prueba y su veredicto. No escribe nada: de eso se ocupa `Output`."""

    def __init__(self, title: str, script: str, intro: str = "") -> None:
        self.title = title
        self.script = script
        self.intro = intro
        self.started_at = datetime.now().astimezone()
        # Lo marca quien corre la prueba al llegar al final: una corrida cortada nunca queda `APROBADA`.
        self.finished = False
        self._blocks: list[str] = []
        self._checks: list[bool] = []
        self._problems: list[str] = []

    def add_section(self, title: str) -> None:
        self._blocks.append(f"## {title}")

    def add(self, markdown: str) -> None:
        self._blocks.append(markdown)

    def add_check(self, description: str, passed: bool, detail: str = "") -> None:
        line = f"{description}. {detail}" if detail else description
        self._checks.append(passed)
        self._blocks.append(f"- {'✅' if passed else '❌'} {line}")
        if not passed:
            self._problems.append(line)

    def add_error(self, message: str) -> None:
        """Algo que impidió seguir y no es una verificación: un servicio caído, una interrupción."""
        self._blocks.append(f"- ❌ {message}")
        self._problems.append(message)

    @property
    def verdict(self) -> Literal["APROBADA", "FALLIDA"]:
        passed = self.finished and bool(self._checks) and not self._problems
        return "APROBADA" if passed else "FALLIDA"

    def render(self) -> str:
        header = [
            f"# {self.title}",
            f"> Lo generó `scripts/{self.script}` contra los servicios reales. No se edita a mano.",
            f"- **Fecha y hora:** {self.started_at:%d/%m/%Y %H:%M:%S} (UTC{self.started_at:%z})\n"
            f"- **Veredicto:** **{self.verdict}**",
        ]
        if self.intro:
            header.append(self.intro)
        ending = [f"## Veredicto: {self.verdict}", self._reasons()]
        return join_blocks([*header, *self._blocks, *ending])

    def _reasons(self) -> str:
        if self.verdict == "APROBADA":
            return f"Se cumplieron las {len(self._checks)} verificaciones."
        problems = self._problems or ["La prueba no llegó al final."]
        return "\n".join(f"- {problem}" for problem in problems)


def join_blocks(blocks: list[str]) -> str:
    """Una línea en blanco entre bloques, salvo entre dos verificaciones seguidas, que forman una lista."""
    text = blocks[0]
    for previous, block in zip(blocks, blocks[1:], strict=False):
        text += ("\n" if is_check(previous) and is_check(block) else "\n\n") + block
    return f"{text}\n"


def is_check(block: str) -> bool:
    return block.startswith(("- ✅", "- ❌"))
