# etl_adventureworks.py
import pyodbc
import psycopg2
import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime, timedelta
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

class AdventureWorksETL:
    def __init__(self, sql_server_conn_str, postgres_conn_str):
        self.sql_server_conn_str = sql_server_conn_str
        self.postgres_conn_str = postgres_conn_str
        self.postgres_engine = create_engine(postgres_conn_str)
        
    def connect_sql_server(self):
        """Conecta ao SQL Server"""
        return pyodbc.connect(self.sql_server_conn_str)
    
    def extract_customers(self):
        """Extrai dados de clientes"""
        query = """
        SELECT 
            c.CustomerID,
            p.FirstName + ' ' + p.LastName as CustomerName,
            p.PersonType,
            s.Name as StoreName,
            e.EmailAddress,
            pp.PhoneNumber,
            a.AddressLine1,
            a.City,
            sp.Name as StateProvince,
            cr.Name as CountryRegion,
            a.PostalCode
        FROM Sales.Customer c
        LEFT JOIN Person.Person p ON c.PersonID = p.BusinessEntityID
        LEFT JOIN Sales.Store s ON c.StoreID = s.BusinessEntityID
        LEFT JOIN Person.EmailAddress e ON p.BusinessEntityID = e.BusinessEntityID
        LEFT JOIN Person.PersonPhone pp ON p.BusinessEntityID = pp.BusinessEntityID
        LEFT JOIN Person.BusinessEntityAddress bea ON p.BusinessEntityID = bea.BusinessEntityID
        LEFT JOIN Person.Address a ON bea.AddressID = a.AddressID
        LEFT JOIN Person.StateProvince sp ON a.StateProvinceID = sp.StateProvinceID
        LEFT JOIN Person.CountryRegion cr ON sp.CountryRegionCode = cr.CountryRegionCode
        """
        
        with self.connect_sql_server() as conn:
            df_customers = pd.read_sql(query, conn)
        
        # Transformações
        df_customers['CustomerName'] = df_customers['CustomerName'].fillna(df_customers['StoreName'])
        df_customers['CustomerType'] = df_customers['PersonType'].apply(
            lambda x: 'Individual' if x == 'IN' else 'Store'
        )
        
        return df_customers
    
    def extract_products(self):
        """Extrai dados de produtos"""
        query = """
        SELECT 
            p.ProductID,
            p.Name as ProductName,
            p.ProductNumber,
            pc.Name as ProductCategory,
            psc.Name as ProductSubcategory,
            p.Color,
            p.Size,
            p.Weight,
            p.ListPrice,
            p.StandardCost,
            p.ProductLine,
            p.Class,
            p.Style
        FROM Production.Product p
        LEFT JOIN Production.ProductSubcategory psc ON p.ProductSubcategoryID = psc.ProductSubcategoryID
        LEFT JOIN Production.ProductCategory pc ON psc.ProductCategoryID = pc.ProductCategoryID
        """
        
        with self.connect_sql_server() as conn:
            df_products = pd.read_sql(query, conn)
        
        return df_products
    
    def extract_territories(self):
        """Extrai dados de territórios"""
        query = """
        SELECT 
            TerritoryID,
            Name as TerritoryName,
            CountryRegionCode,
            [Group] as RegionGroup,
            SalesYTD,
            SalesLastYear,
            CostYTD,
            CostLastYear
        FROM Sales.SalesTerritory
        """
        
        with self.connect_sql_server() as conn:
            df_territories = pd.read_sql(query, conn)
        
        return df_territories
    
    def generate_date_dimension(self, start_date='2011-01-01', end_date='2014-12-31'):
        """Gera dimensão de data"""
        dates = pd.date_range(start=start_date, end=end_date, freq='D')
        
        df_date = pd.DataFrame({
            'date_key': dates.strftime('%Y%m%d').astype(int),
            'full_date': dates,
            'day_number': dates.day,
            'day_name': dates.day_name(),
            'month_number': dates.month,
            'month_name': dates.month_name(),
            'quarter': dates.quarter,
            'year': dates.year,
            'is_weekend': dates.dayofweek.isin([5, 6]),
            'fiscal_quarter': (dates.month - 1) // 3 + 1,
            'fiscal_year': dates.year
        })
        
        # Ajuste para ano fiscal (exemplo: começando em Julho)
        df_date.loc[df_date['month_number'] >= 7, 'fiscal_year'] = df_date['year'] + 1
        
        return df_date
    
    def extract_sales(self):
        """Extrai dados de vendas"""
        query = """
        SELECT 
            soh.SalesOrderID,
            soh.OrderDate,
            soh.DueDate,
            soh.ShipDate,
            soh.Status,
            soh.CustomerID,
            soh.SalesPersonID,
            soh.TerritoryID,
            soh.TotalDue,
            soh.TaxAmt,
            soh.Freight,
            sod.SalesOrderDetailID,
            sod.ProductID,
            sod.OrderQty,
            sod.UnitPrice,
            sod.UnitPriceDiscount,
            sod.LineTotal
        FROM Sales.SalesOrderHeader soh
        INNER JOIN Sales.SalesOrderDetail sod ON soh.SalesOrderID = sod.SalesOrderID
        """
        
        with self.connect_sql_server() as conn:
            df_sales = pd.read_sql(query, conn)
        
        # Transformações
        df_sales['order_date_key'] = pd.to_datetime(df_sales['OrderDate']).dt.strftime('%Y%m%d').astype(int)
        df_sales['due_date_key'] = pd.to_datetime(df_sales['DueDate']).dt.strftime('%Y%m%d').astype(int)
        df_sales['ship_date_key'] = pd.to_datetime(df_sales['ShipDate']).dt.strftime('%Y%m%d').astype(int)
        
        return df_sales
    
    def create_dw_schema(self):
        """Cria schema do Data Warehouse"""
        commands = [
            """
            CREATE TABLE IF NOT EXISTS dim_date (
                date_key INTEGER PRIMARY KEY,
                full_date DATE NOT NULL,
                day_number INTEGER NOT NULL,
                day_name VARCHAR(10) NOT NULL,
                month_number INTEGER NOT NULL,
                month_name VARCHAR(10) NOT NULL,
                quarter INTEGER NOT NULL,
                year INTEGER NOT NULL,
                is_weekend BOOLEAN NOT NULL,
                fiscal_quarter INTEGER NOT NULL,
                fiscal_year INTEGER NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS dim_customer (
                customer_key SERIAL PRIMARY KEY,
                customer_id INTEGER NOT NULL,
                customer_name VARCHAR(100),
                customer_type VARCHAR(20),
                company_name VARCHAR(100),
                email_address VARCHAR(100),
                phone_number VARCHAR(25),
                address_line VARCHAR(100),
                city VARCHAR(50),
                state_province VARCHAR(50),
                country_region VARCHAR(50),
                postal_code VARCHAR(15)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS dim_product (
                product_key SERIAL PRIMARY KEY,
                product_id INTEGER NOT NULL,
                product_name VARCHAR(100) NOT NULL,
                product_number VARCHAR(25) NOT NULL,
                product_category VARCHAR(50),
                product_subcategory VARCHAR(50),
                color VARCHAR(15),
                size VARCHAR(5),
                weight NUMERIC(8,2),
                list_price NUMERIC(10,2),
                standard_cost NUMERIC(10,2),
                product_line VARCHAR(10),
                class VARCHAR(10),
                style VARCHAR(10)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS dim_territory (
                territory_key SERIAL PRIMARY KEY,
                territory_id INTEGER NOT NULL,
                territory_name VARCHAR(100) NOT NULL,
                country_region VARCHAR(10) NOT NULL,
                region_group VARCHAR(50) NOT NULL,
                sales_ytd NUMERIC(10,2),
                sales_last_year NUMERIC(10,2),
                cost_ytd NUMERIC(10,2),
                cost_last_year NUMERIC(10,2)
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS fact_sales (
                sales_key SERIAL PRIMARY KEY,
                order_date_key INTEGER REFERENCES dim_date(date_key),
                customer_key INTEGER REFERENCES dim_customer(customer_key),
                product_key INTEGER REFERENCES dim_product(product_key),
                territory_key INTEGER REFERENCES dim_territory(territory_key),
                sales_order_number VARCHAR(25) NOT NULL,
                order_quantity INTEGER NOT NULL,
                unit_price NUMERIC(10,2) NOT NULL,
                unit_price_discount NUMERIC(10,2) NOT NULL,
                line_total NUMERIC(10,2) NOT NULL,
                tax_amt NUMERIC(10,2) NOT NULL,
                freight NUMERIC(10,2) NOT NULL,
                total_due NUMERIC(10,2) NOT NULL,
                order_status INTEGER NOT NULL,
                ship_date DATE,
                due_date DATE
            )
            """
        ]
        
        with self.postgres_engine.connect() as conn:
            for command in commands:
                conn.execute(command)
    
    def run_etl(self):
        """Executa o processo ETL completo"""
        logging.info("Iniciando processo ETL...")
        
        # Criar schema
        self.create_dw_schema()
        
        # Extrair e carregar dimensões
        logging.info("Extraindo dimensões...")
        df_date = self.generate_date_dimension()
        df_customers = self.extract_customers()
        df_products = self.extract_products()
        df_territories = self.extract_territories()
        
        # Carregar dimensões
        logging.info("Carregando dimensões...")
        df_date.to_sql('dim_date', self.postgres_engine, if_exists='replace', index=False)
        df_customers.to_sql('dim_customer', self.postgres_engine, if_exists='replace', index=False)
        df_products.to_sql('dim_product', self.postgres_engine, if_exists='replace', index=False)
        df_territories.to_sql('dim_territory', self.postgres_engine, if_exists='replace', index=False)
        
        # Extrair e carregar fatos
        logging.info("Extraindo fatos...")
        df_sales = self.extract_sales()
        
        # Carregar fatos
        logging.info("Carregando fatos...")
        fact_columns = [
            'order_date_key', 'customer_key', 'product_key', 'territory_key',
            'sales_order_number', 'order_quantity', 'unit_price', 
            'unit_price_discount', 'line_total', 'tax_amt', 'freight', 
            'total_due', 'order_status', 'ship_date', 'due_date'
        ]
        
        # Nota: Em produção, seria necessário mapear as chaves estrangeiras
        df_sales[fact_columns].to_sql('fact_sales', self.postgres_engine, if_exists='replace', index=False)
        
        logging.info("Processo ETL concluído com sucesso!")

# Configuração e execução
if __name__ == "__main__":
    # String de conexão SQL Server
    sql_server_conn = "DRIVER={ODBC Driver 17 for SQL Server};SERVER=localhost;DATABASE=AdventureWorks;UID=sa;PWD=YourStrong!Passw0rd"
    
    # String de conexão PostgreSQL
    postgres_conn = "postgresql://username:password@localhost:5432/adventureworks_dw"
    
    # Executar ETL
    etl = AdventureWorksETL(sql_server_conn, postgres_conn)
    etl.run_etl()