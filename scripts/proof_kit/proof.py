import asyncio
import json
import os
import signal
import sys
import time
import traceback
from collections.abc import Awaitable, Callable
from pathlib import Path
from typing import Any, NoReturn

import httpx
from fastmcp import Client
from fastmcp.exceptions import MCPError, ToolError
from mcp.types import TextResourceContents

from app.contracts.listeners import INITIAL_LIBRARY
from proof_kit.anti_leak import configured_keys, exposed_keys_in
from proof_kit.output import EVIDENCE_DIR, Output, as_json, markdown_table, use_utf8_console
from proof_kit.report import Report
from proof_kit.snapshot import Row, Table, changed_rows, snapshot_query
from proof_kit.stack import INTERRUPTIONS, Service, Stack, StackError

# El Oyente de todas las pruebas.
LISTENER = "ariel"

# Una vuelta corta sola a los 60 s (TURN_TIMEOUT_SECONDS).
REQUEST_TIMEOUT_SECONDS = 90

RESET = """
DELETE FROM personal_library WHERE listener_id = :'listener';
DELETE FROM proposals WHERE listener_id = :'listener';
INSERT INTO personal_library (listener_id, album_id)
SELECT :'listener', jsonb_array_elements_text(:'initial_library'::jsonb);
"""

LIBRARY_ROWS = """
SELECT album_id, proposal_id, added_at
FROM personal_library
WHERE listener_id = :'listener'
ORDER BY album_id
"""

PROPOSAL_ROWS = """
SELECT id, operation_type, status, proposed_payload, created_at, resolved_at, reviewed_by
FROM proposals
WHERE listener_id = :'listener'
ORDER BY created_at
"""

AUDIT_ROWS = """
SELECT ts, stage, listener_id, skill, mcp_tool, proposal_id, reviewed_by, detail
FROM audit_log
WHERE trace_id = :'trace_id'
ORDER BY id
"""

SECONDS_SINCE_LAST_LLM_ANSWER = """
SELECT extract(epoch FROM clock_timestamp() - max(ts))::float AS seconds
FROM audit_log
WHERE stage = 'LLM_ANSWERED'
"""


class CheckFailed(Exception):
    """Una verificación no se cumplió. Ya quedó en el reporte: solo falta restaurar y terminar."""


class Proof:
    """Una prueba en curso. Todo lo que hace queda en el reporte.

    La primera verificación que falla corta la prueba: lo que sigue dependería de un estado que no es el esperado.
    """

    def __init__(self, report: Report, output: Output, stack: Stack, evidence: Path) -> None:
        self.report = report
        self.evidence = evidence
        self.stack = stack
        self.output = output
        # Las claves configuradas, y dónde apareció alguna en lo que contestaron los servicios.
        self.secrets: list[str] = []
        self.exposed: list[str] = []

    # ---------- Reporte y verificaciones ----------

    def section(self, title: str) -> None:
        self.output.say(f"\n{title}")
        self.report.add_section(title)

    def note(self, markdown: str) -> None:
        self.report.add(markdown)

    def check(self, description: str, passed: bool, detail: str = "") -> None:
        """`detail` dice qué se obtuvo; solo se muestra si no se cumple."""
        detail = "" if passed else detail
        self.output.say(f"  {'OK   ' if passed else 'FALLA'} {description}{f'. {detail}' if detail else ''}")
        self.report.add_check(description, passed, detail)
        if not passed:
            raise CheckFailed(description)

    def check_equal(self, description: str, actual: Any, expected: Any) -> None:
        self.check(description, actual == expected, f"Se esperaba `{expected}` y se obtuvo `{actual}`.")

    def check_error(self, description: str, response: httpx.Response, status: int, reason: str) -> None:
        """Un error propio de la API: el código HTTP y su `detail.reason` (docs/contratos/errores-y-auditoria.md §9)."""
        try:
            actual = f"{response.status_code} {response.json()['detail']['reason']}"
        except (ValueError, KeyError, TypeError):
            actual = str(response.status_code)
        self.check_equal(description, actual, f"{status} {reason}")

    def save_report(self) -> None:
        """Escribe el reporte tal como está. `run_proof` lo llama siempre al final, ya con el veredicto."""
        self.output.save(self.evidence, self.report.render())

    # ---------- Claves expuestas ----------

    def look_for_keys(self, source: str, text: str) -> None:
        """Busca en lo que contestó un servicio, tal como llegó: en el archivo ya sale oculto, y no se vería."""
        self.exposed += exposed_keys_in(text, source=source, secrets=self.secrets)

    def check_no_exposed_answers(self) -> None:
        """`run_proof` lo llama siempre al final. Lo que muestra el reporte se busca en él, también sin ocultar."""
        self.section("Claves en lo que contestaron los servicios")
        self.look_for_keys(self.evidence.name, self.report.render())
        self.check(
            "Ninguna respuesta ni fila de la base traía una clave. Se busca antes de ocultarlas",
            not self.exposed,
            f"Revisá: {', '.join(self.exposed)}.",
        )

    # ---------- API y servidor MCP ----------

    def request(
        self, method: str, path: str, body: Any = None, *, listener: str | None = LISTENER, max_lines: int = 80
    ) -> httpx.Response:
        """Un pedido a la API, como los que hace la webapp. `max_lines` recorta la respuesta solo en el reporte."""
        headers = {"X-Listener-Id": listener} if listener else {}
        response = httpx.request(
            method,
            f"{self.stack.url('api')}{path}",
            headers=headers,
            json=body,
            timeout=REQUEST_TIMEOUT_SECONDS,
            trust_env=False,
        )
        sent = [f"{method} {path}", *(f"{name}: {value}" for name, value in headers.items())]
        if body is not None:
            sent += ["", as_json(body)]
        self.report.add(f"```http\n{'\n'.join(sent)}\n```")
        language, text = readable_body(response)
        # Entera, aunque el reporte la recorte.
        self.look_for_keys(f"respuesta de `{method} {path}`", text)
        block = f"```{language}\n{first_lines(text, max_lines)}\n```"
        self.report.add(f"Respuesta: `HTTP {response.status_code}`\n\n{block}")
        return response

    def read_resource(self, uri: str, *, max_lines: int = 80) -> Any:
        """Lee un MCP Resource directo del servidor, igual que el agente."""
        [content] = self._ask_mcp(lambda client: client.read_resource(uri))
        if not isinstance(content, TextResourceContents):
            raise TypeError(f"El MCP Resource {uri} no devolvió texto")
        value = json.loads(content.text)
        self.look_for_keys(f"MCP Resource `{uri}`", as_json(value))
        self.report.add(f"**MCP Resource `{uri}`**\n\n```json\n{first_lines(as_json(value), max_lines)}\n```")
        return value

    def call_tool(self, name: str, arguments: dict[str, Any]) -> str | None:
        """Llama a una MCP Tool sin pasar por la API. Devuelve el mensaje de error, o `None` si la Tool aceptó."""
        try:
            self._ask_mcp(lambda client: client.call_tool(name, arguments))
            error = None
        except (ToolError, MCPError) as rejection:
            error = str(rejection)
        answer = "aceptada" if error is None else f"rechazada con «{error}»"
        self.report.add(f"**MCP Tool `{name}`**, llamada directo al servidor MCP: {answer}")
        self.report.add(f"```json\n{as_json(arguments)}\n```")
        return error

    def _ask_mcp[Answer](self, ask: Callable[[Client], Awaitable[Answer]]) -> Answer:
        async def connect_and_ask() -> Answer:
            async with asyncio.timeout(10), Client(f"{self.stack.url('mcp')}/mcp") as client:
                return await ask(client)

        return asyncio.run(connect_and_ask())

    def wait_for_llm_quota(self) -> None:
        """Se llama antes de cada vuelta que usa el modelo de verdad.

        La cuota gratuita de Groq alcanza para una vuelta por minuto. La última vuelta sale de la auditoría, así que
        también cuentan las de otra prueba o las de la webapp.
        """
        pause = float(os.environ.get("PROOF_LLM_PAUSE_SECONDS") or 60)
        [last] = self.stack.query(SECONDS_SINCE_LAST_LLM_ANSWER)
        remaining = 0 if last["seconds"] is None else pause - last["seconds"]
        if remaining > 0:
            self.output.say(f"  … espero {remaining:.0f} s por la cuota gratuita del proveedor LLM")
            time.sleep(remaining)

    # ---------- PostgreSQL ----------

    def query(self, sql: str, **parameters: str) -> list[Row]:
        """Un `SELECT` con `psql`. La consulta y sus filas quedan en el reporte."""
        sql = sql.strip()
        rows = self.stack.query(sql, **parameters)
        for name, value in parameters.items():
            sql = sql.replace(f":'{name}'", f"'{value}'")
        self.report.add(f"```sql\n{sql};\n```")
        self.report.add(markdown_table(rows))
        return rows

    def show_listener_state(self) -> None:
        """La Biblioteca personal y las Propuestas de `ariel`, tal como están en la base."""
        self.report.add(f"`psql`: Biblioteca personal y Propuestas de `{LISTENER}`")
        self.query(LIBRARY_ROWS, listener=LISTENER)
        self.query(PROPOSAL_ROWS, listener=LISTENER)

    def snapshot(self, *tables: Table) -> dict[Table, list[Row]]:
        """Las tablas enteras, de todos los Oyentes, para comparar después con `check_untouched`."""
        return {table: self.stack.query(snapshot_query(table)) for table in tables}

    def check_untouched(self, before: dict[Table, list[Row]]) -> None:
        """Ninguna fila cambió desde `before`, ni siquiera reescrita con los mismos valores."""
        after = self.snapshot(*before)
        changes = {table: changed_rows(table, before[table], after[table]) for table in before}
        queries = "\n".join(f"{snapshot_query(table)};" for table in before)
        self.report.add(f"`psql`: todas las filas, de todos los Oyentes, antes y después\n\n```sql\n{queries}\n```")
        self.report.add(
            markdown_table(
                [
                    {
                        "tabla": f"`{table}`",
                        "filas antes": len(before[table]),
                        "filas después": len(after[table]),
                        "filas modificadas": changed,
                    }
                    for table, changed in changes.items()
                ]
            )
        )
        for table, changed in changes.items():
            self.check_equal(f"0 filas modificadas en `{table}`", changed, 0)

    def audit_trail(self, trace_id: str) -> list[Row]:
        """Las etapas de una vuelta, en orden."""
        return self.query(AUDIT_ROWS, trace_id=trace_id)

    # ---------- Servicios ----------

    def stop(self, service: Service) -> None:
        self._run_command(f"docker compose stop {service}")
        self.stack.stop(service)

    def recreate(self, service: Service, *, health_status: int = 200, **overrides: str) -> None:
        """Recrea un servicio con variables temporales y espera su `/health`."""
        variables = "".join(f"{name}={value} " for name, value in overrides.items())
        self._run_command(f"{variables}docker compose up -d --force-recreate --no-deps {service}")
        self.stack.recreate(service, health_status=health_status, **overrides)
        self.note(f"`/health` de `{service}` responde `{health_status}`.")

    def restore(self) -> None:
        """Devuelve los servicios a la configuración del usuario. `run_proof` lo llama siempre al final."""
        if not self.stack.altered:
            return
        self.section("Restauración de los servicios")
        for service in self.stack.altered:
            self._run_command(f"docker compose up -d --force-recreate --no-deps {service}")
        self.stack.restore()
        status = self.request("GET", "/api/agent-status", listener=None)
        self.check_equal("El agente quedó encendido", status.json(), {"mcp_enabled": True})

    def _run_command(self, command: str) -> None:
        self.output.say(f"  $ {command}")
        self.note(f"```bash\n{command}\n```")

    def _prepare(self) -> None:
        self.section("Preparación")
        self.stack.start()
        if not self.stack.query("SELECT id FROM listeners WHERE id = :'listener'", listener=LISTENER):
            raise StackError("Falta el seed. Corré `docker compose exec api uv run python -m app.seed`.")
        self.stack.execute(RESET, listener=LISTENER, initial_library=json.dumps(INITIAL_LIBRARY))
        self.note(
            f"Se reiniciaron la Biblioteca personal y las Propuestas de `{LISTENER}`. "
            "No se tocó a otros Oyentes ni se borró `audit_log`."
        )


def run_proof(
    steps: Callable[[Proof], None],
    *,
    title: str,
    evidence: str,
    intro: str = "",
    check_first: Callable[[Proof], None] | None = None,
) -> NoReturn:
    """Corre una prueba entera: prepara, ejecuta `steps`, restaura siempre, escribe el reporte y termina el proceso.

    `check_first` mira lo que la prueba necesita antes de preparar, que puede recrear servicios y reinicia datos.
    Sale con `0` solo si el veredicto es `APROBADA`.
    """
    use_utf8_console()
    stop_like_ctrl_c()
    output, stack = Output(), Stack()
    report = Report(title, script=os.path.basename(sys.argv[0]), intro=intro)
    proof = Proof(report, output, stack, EVIDENCE_DIR / evidence)
    output.say(title)
    try:
        environment = stack.environment()
        output.hide_values_of(environment)
        proof.secrets = configured_keys(environment)
        if check_first:
            check_first(proof)
        proof._prepare()
        steps(proof)
        report.finished = True
    except CheckFailed:
        pass
    except KeyboardInterrupt:
        report.add_error("La corrida se interrumpió antes de terminar.")
    except Exception as error:
        report_error(report, output, error)
    finally:
        # Desde acá, otra interrupción no puede dejar los servicios a medio restaurar.
        for number in INTERRUPTIONS:
            signal.signal(number, signal.SIG_IGN)
        try:
            proof.restore()
        except CheckFailed:
            pass
        except Exception as error:
            report_error(report, output, error)
        if stack.altered:
            services = " ".join(stack.altered)
            output.say(f"\nNo se pudo restaurar. Corré: docker compose up -d --force-recreate --no-deps {services}")
        try:
            proof.check_no_exposed_answers()
        except CheckFailed:
            pass
        proof.save_report()
        output.say(f"\n{report.verdict}: docs/pruebas/{evidence}")
    sys.exit(0 if report.verdict == "APROBADA" else 1)


def report_error(report: Report, output: Output, error: Exception) -> None:
    message = str(error) if isinstance(error, StackError) else f"Error inesperado: {type(error).__name__}: {error}"
    report.add_error(message)
    output.say(message if isinstance(error, StackError) else "".join(traceback.format_exception(error)))


def stop_like_ctrl_c() -> None:
    """Un cierre pedido desde afuera también restaura los servicios."""
    for number in INTERRUPTIONS:
        signal.signal(number, signal.default_int_handler)


def readable_body(response: httpx.Response) -> tuple[str, str]:
    """El cuerpo de una respuesta y el lenguaje de su bloque Markdown."""
    try:
        return "json", as_json(response.json())
    except ValueError:
        return "", response.text


def first_lines(text: str, maximum: int) -> str:
    lines = text.splitlines()
    if len(lines) <= maximum:
        return text
    return "\n".join([*lines[:maximum], f"… (recortado en el reporte: {len(lines) - maximum} líneas más)"])
