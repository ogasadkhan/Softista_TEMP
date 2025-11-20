#!/usr/bin/env python3
"""
Database setup script - Creates tables and schema in PostgreSQL.
"""

import os
import sys
import psycopg2
from dotenv import load_dotenv

# Load environment variables
load_dotenv()


def get_db_connection_params():
    """Get database connection parameters from environment variables."""
    return {
        'host': os.getenv('DATABASE_HOST', 'localhost'),
        'port': int(os.getenv('DATABASE_PORT', 5432)),
        'database': os.getenv('DATABASE_NAME', 'github_crawler'),
        'user': os.getenv('DATABASE_USER', 'postgres'),
        'password': os.getenv('DATABASE_PASSWORD', 'postgres')
    }


def setup_database():
    """Create database schema and tables."""
    connection_params = get_db_connection_params()
    
    print(f"Connecting to PostgreSQL at {connection_params['host']}:{connection_params['port']}...")
    
    try:
        # Connect to PostgreSQL
        connection = psycopg2.connect(**connection_params)
        connection.autocommit = True
        cursor = connection.cursor()
        
        print("Connected successfully!")
        
        # Read and execute schema.sql
        schema_path = os.path.join(os.path.dirname(__file__), 'schema.sql')
        
        if not os.path.exists(schema_path):
            print(f"Error: schema.sql not found at {schema_path}")
            sys.exit(1)
        
        with open(schema_path, 'r') as f:
            schema_sql = f.read()
        
        print("Executing schema.sql...")
        cursor.execute(schema_sql)
        
        print("Database schema created successfully!")
        
        # Verify tables were created
        cursor.execute("""
            SELECT table_name 
            FROM information_schema.tables 
            WHERE table_schema = 'public'
            ORDER BY table_name;
        """)
        
        tables = cursor.fetchall()
        print(f"\nCreated {len(tables)} tables:")
        for table in tables:
            print(f"  - {table[0]}")
        
        cursor.close()
        connection.close()
        
        print("\nDatabase setup completed successfully!")
        return True
        
    except psycopg2.Error as e:
        print(f"Database error: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    setup_database()
