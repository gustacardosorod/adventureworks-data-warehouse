import os
from dotenv import load_dotenv

load_dotenv()

# Configurações SQL Server
SQL_SERVER_CONFIG = {
    'server': os.getenv('SQL_SERVER', 'localhost'),
    'database': os.getenv('SQL_DATABASE', 'AdventureWorks'),
    'username': os.getenv('SQL_USERNAME', 'sa'),
    'password': os.getenv('SQL_PASSWORD', 'YourStrong!Passw0rd'),
    'driver': os.getenv('SQL_DRIVER', 'ODBC Driver 17 for SQL Server')
}

# Configurações PostgreSQL
POSTGRES_CONFIG = {
    'host': os.getenv('POSTGRES_HOST', 'localhost'),
    'database': os.getenv('POSTGRES_DB', 'adventureworks_dw'),
    'user': os.getenv('POSTGRES_USER', 'admin'),
    'password': os.getenv('POSTGRES_PASSWORD', 'admin123'),
    'port': os.getenv('POSTGRES_PORT', '5432')
}