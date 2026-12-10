# Backend en Python (FastAPI + FastMCP + Pydantic) en lugar de NestJS

El equipo trabaja más cómodo con Node.js/NestJS + TypeScript. Aun así, el backend de la Entrega 2 se hace en **Python con FastAPI, FastMCP y Pydantic**, porque la consigna oficial nombra textualmente `FastMCP`, las "MCP Tools tipadas (Pydantic)" e `interrupt()`. Coincidir con esos nombres le ahorra al evaluador traducir y nos ahorra discutir equivalencias en las pruebas eliminatorias (1 y 3). El frontend sí queda en **React + TypeScript**, porque la consigna no lo restringe.

## Considered Options

- **NestJS + TypeScript con FastMCP de TypeScript (`fastmcp` en npm, punkpeye) y Zod:** es técnicamente viable y es el stack que el equipo maneja mejor. Lo descartamos por el riesgo de que el evaluador lea Zod y una pausa propia como desvíos de lo que pide la consigna, a 10 días de la entrega.
