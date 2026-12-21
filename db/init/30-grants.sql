-- Matriz de permisos (ADR 0002): `bj_mcp` es el único escritor del dominio y `bj_api` solo lee.

GRANT USAGE ON SCHEMA public TO bj_mcp, bj_api;
GRANT SELECT ON ALL TABLES IN SCHEMA public TO bj_mcp, bj_api;

GRANT INSERT, UPDATE ON personal_library, proposals, audit_log TO bj_mcp;
GRANT DELETE ON personal_library TO bj_mcp;
GRANT USAGE ON SEQUENCE audit_log_id_seq TO bj_mcp;

-- bj_api crea y administra sus propias tablas de checkpoints.
GRANT ALL ON SCHEMA langgraph TO bj_api;
