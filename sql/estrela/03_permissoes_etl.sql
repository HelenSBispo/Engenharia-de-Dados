-- Executar com psql e o usuário administrador. O script troca de banco com \connect.
-- O usuário etl_hop só lê o banco relacional e só manipula dados no dw_universidade.

\connect dw_universidade

REVOKE ALL ON DATABASE dw_universidade FROM PUBLIC;
GRANT CONNECT ON DATABASE dw_universidade TO etl_hop;
GRANT USAGE ON SCHEMA stage, dw TO etl_hop;
GRANT SELECT, INSERT, UPDATE, DELETE, TRUNCATE ON ALL TABLES IN SCHEMA stage, dw TO etl_hop;
GRANT USAGE, SELECT ON ALL SEQUENCES IN SCHEMA stage, dw TO etl_hop;

\connect universidade

GRANT CONNECT ON DATABASE universidade TO etl_hop;
GRANT USAGE ON SCHEMA universidade TO etl_hop;
GRANT SELECT ON ALL TABLES IN SCHEMA universidade TO etl_hop;
