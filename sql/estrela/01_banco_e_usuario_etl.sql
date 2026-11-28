-- Executar conectado ao RDS com o usuário administrador (banco postgres):
--   psql "host=<endpoint> dbname=postgres user=postgres sslmode=require" \
--        -v senha_etl='<senha do etl>' -f sql/estrela/01_banco_e_usuario_etl.sql

CREATE DATABASE dw_universidade;

CREATE ROLE etl_hop LOGIN PASSWORD :'senha_etl';
