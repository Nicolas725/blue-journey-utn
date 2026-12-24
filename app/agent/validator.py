"""El validador determinístico: decide si la salida del modelo se puede entregar (docs/contratos/cowork-y-llm.md §5).

Es el mismo para todas las skills. Lo que cambia es el modelo de salida, los ids válidos y cuántos se pueden elegir.
Los errores van en inglés, como las `SKILL.md`: los lee el modelo para corregirse, y quedan en la auditoría.
"""

import json
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Iterator

from pydantic import ValidationError

from app.contracts.agent_output import AgentOutput


class InvalidOutput(Exception):
    """La salida no cumple las reglas. El mensaje junta todo lo que estuvo mal."""


def validate_output[Output: AgentOutput](
    raw_output: str,
    output_model: type[Output],
    *,
    valid_ids: Collection[str],
    max_ids: int,
    check_content: Callable[[Output], Iterable[str]] = lambda output: (),
) -> Output:
    """`check_content` suma los errores que dependen de los datos de la vuelta y no solo de la salida."""
    try:
        output = output_model.model_validate_json(raw_output)
    except ValidationError as error:
        raise InvalidOutput("; ".join(describe_parsing_errors(error))) from None
    if errors := [*find_errors(output, valid_ids, max_ids), *check_content(output)]:
        raise InvalidOutput("; ".join(errors))
    return output


def describe_parsing_errors(error: ValidationError) -> Iterator[str]:
    for detail in error.errors(include_url=False, include_input=False):
        where = ".".join(str(step) for step in detail["loc"])
        yield f"{quoted(where)}: {detail['msg']}" if where else detail["msg"]


def find_errors(output: AgentOutput, valid_ids: Collection[str], max_ids: int) -> Iterator[str]:
    ids = output.chosen_ids()
    if (output.abstention is None) == (not ids):
        yield "fill exactly one of the abstention or the chosen albums"
    if output.abstention:
        if not output.abstention.reason.strip():
            yield "abstention.reason is empty"
        return

    if len(ids) > max_ids:
        yield f"choose at most {max_ids} albums, not {len(ids)}"
    for album_id, times in Counter(ids).items():
        if album_id not in valid_ids:
            yield f"album_id {quoted(album_id)} is not one of the albums you can choose"
        if times > 1:
            yield f"album_id {quoted(album_id)} is repeated"
    if ids:
        yield from output.text_errors()


def quoted(text: str) -> str:
    """Entre comillas y con los caracteres de control escapados: PostgreSQL no guarda un `\\0` en `audit_log`."""
    return json.dumps(text, ensure_ascii=False)
