#!/usr/bin/env python3
"""
Export database contents to CSV for verification and artifact generation.
"""

import os
import sys
import csv
import psycopg2
from datetime import datetime
from dotenv import load_dotenv


def get_db_connection_params():
    """Get database connection parameters from environment variables."""
    return {
        'host': os.getenv('DATABASE_HOST', 'localhost'),
        'port': int(os.getenv('DATABASE_PORT', 5432)),
        'database': os.getenv('DATABASE_NAME', 'github_crawler'),
        'user': os.getenv('DATABASE_USER', 'postgres'),
        'password': os.getenv('DATABASE_PASSWORD', 'postgres')
    }


def export_to_csv(output_dir='output'):
    """Export database contents to CSV files."""
    load_dotenv()
    
    # Create output directory
    os.makedirs(output_dir, exist_ok=True)
    
    connection_params = get_db_connection_params()
    
    print(f"Connecting to database...")
    
    try:
        connection = psycopg2.connect(**connection_params)
        cursor = connection.cursor()
        
        # Export repositories
        print("Exporting repositories...")
        cursor.execute("""
            SELECT 
                id, name_with_owner, name, owner_login,
                created_at, updated_at, pushed_at,
                is_archived, is_fork, is_private, last_crawled_at
            FROM repositories
            ORDER BY id;
        """)
        
        repos_file = os.path.join(output_dir, 'repositories.csv')
        with open(repos_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'id', 'name_with_owner', 'name', 'owner_login',
                'created_at', 'updated_at', 'pushed_at',
                'is_archived', 'is_fork', 'is_private', 'last_crawled_at'
            ])
            
            count = 0
            for row in cursor:
                writer.writerow(row)
                count += 1
        
        print(f"Exported {count} repositories to {repos_file}")
        
        # Export star counts
        print("Exporting star counts...")
        cursor.execute("""
            SELECT 
                rs.id, rs.repository_id, r.name_with_owner,
                rs.star_count, rs.recorded_at
            FROM repository_stars rs
            JOIN repositories r ON rs.repository_id = r.id
            ORDER BY rs.recorded_at DESC, rs.star_count DESC;
        """)
        
        stars_file = os.path.join(output_dir, 'star_counts.csv')
        with open(stars_file, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow([
                'id', 'repository_id', 'repository_name',
                'star_count', 'recorded_at'
            ])
            
            count = 0
            for row in cursor:
                writer.writerow(row)
                count += 1
        
        print(f"Exported {count} star count records to {stars_file}")
        
        # Export summary statistics
        cursor.execute("""
            SELECT 
                COUNT(*) as total_repos,
                SUM(CASE WHEN is_fork THEN 1 ELSE 0 END) as fork_count,
                SUM(CASE WHEN is_archived THEN 1 ELSE 0 END) as archived_count
            FROM repositories;
        """)
        
        stats = cursor.fetchone()
        
        cursor.execute("""
            SELECT 
                r.name_with_owner,
                rs.star_count
            FROM repository_stars rs
            JOIN repositories r ON rs.repository_id = r.id
            ORDER BY rs.star_count DESC
            LIMIT 10;
        """)
        
        top_repos = cursor.fetchall()
        
        summary_file = os.path.join(output_dir, 'summary.txt')
        with open(summary_file, 'w') as f:
            f.write("GitHub Crawler Summary\n")
            f.write("=" * 70 + "\n\n")
            f.write(f"Total Repositories: {stats[0]}\n")
            f.write(f"Fork Repositories: {stats[1]}\n")
            f.write(f"Archived Repositories: {stats[2]}\n")
            f.write(f"Export Date: {datetime.now().isoformat()}\n\n")
            f.write("Top 10 Repositories by Stars:\n")
            f.write("-" * 70 + "\n")
            for i, (name, stars) in enumerate(top_repos, 1):
                f.write(f"{i:2d}. {name:50s} - {stars:,} stars\n")
        
        print(f"Created summary file: {summary_file}")
        
        cursor.close()
        connection.close()
        
        print("\nExport completed successfully!")
        print(f"Output files saved to: {output_dir}/")
        
    except Exception as e:
        print(f"Error during export: {e}")
        sys.exit(1)


if __name__ == "__main__":
    export_to_csv()
