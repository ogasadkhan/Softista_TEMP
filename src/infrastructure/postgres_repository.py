# PostgreSQL Repository Adapter - Implements RepositoryPort

import psycopg2
from psycopg2.extras import execute_batch
from typing import List
from datetime import datetime
from src.domain.models import Repository, RepositoryStar
from src.domain.repository_port import RepositoryPort


class PostgreSQLRepository(RepositoryPort):
    """
    PostgreSQL implementation of RepositoryPort.
    Handles efficient batch inserts and updates.
    """

    def __init__(self, connection_params: dict):
        """
        Initialize PostgreSQL connection.
        
        Args:
            connection_params: Dictionary with host, port, database, user, password
        """
        self.connection = psycopg2.connect(**connection_params)
        self.connection.autocommit = False

    def save_repositories(self, repositories: List[Repository]) -> None:
        """
        Save or update repositories using efficient UPSERT operation.
        Uses ON CONFLICT to update existing records, minimizing rows affected.
        """
        if not repositories:
            return

        cursor = self.connection.cursor()
        
        try:
            # Use UPSERT (INSERT ... ON CONFLICT DO UPDATE) for efficiency
            query = """
                INSERT INTO repositories (
                    id, name_with_owner, name, owner_login,
                    created_at, updated_at, pushed_at,
                    is_archived, is_fork, is_private, last_crawled_at
                ) VALUES (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
                ON CONFLICT (id) DO UPDATE SET
                    name_with_owner = EXCLUDED.name_with_owner,
                    name = EXCLUDED.name,
                    owner_login = EXCLUDED.owner_login,
                    updated_at = EXCLUDED.updated_at,
                    pushed_at = EXCLUDED.pushed_at,
                    is_archived = EXCLUDED.is_archived,
                    is_fork = EXCLUDED.is_fork,
                    is_private = EXCLUDED.is_private,
                    last_crawled_at = EXCLUDED.last_crawled_at
                WHERE repositories.updated_at IS DISTINCT FROM EXCLUDED.updated_at;
            """
            
            # Prepare data tuples
            data = [
                (
                    repo.id,
                    repo.name_with_owner,
                    repo.name,
                    repo.owner_login,
                    repo.created_at,
                    repo.updated_at,
                    repo.pushed_at,
                    repo.is_archived,
                    repo.is_fork,
                    repo.is_private,
                    datetime.now()
                )
                for repo in repositories
            ]
            
            # Execute batch insert
            execute_batch(cursor, query, data, page_size=1000)
            self.connection.commit()
            
            print(f"Successfully saved {len(repositories)} repositories")
            
        except Exception as e:
            self.connection.rollback()
            print(f"Error saving repositories: {e}")
            raise
        finally:
            cursor.close()

    def save_star_counts(self, star_records: List[RepositoryStar]) -> None:
        """
        Save star count records efficiently.
        Uses batch insert with ON CONFLICT to avoid duplicates.
        """
        if not star_records:
            return

        cursor = self.connection.cursor()
        
        try:
            query = """
                INSERT INTO repository_stars (
                    repository_id, star_count, recorded_at
                ) VALUES (%s, %s, %s)
                ON CONFLICT (repository_id, recorded_at) DO UPDATE SET
                    star_count = EXCLUDED.star_count;
            """
            
            data = [
                (record.repository_id, record.star_count, record.recorded_at)
                for record in star_records
            ]
            
            execute_batch(cursor, query, data, page_size=1000)
            self.connection.commit()
            
            print(f"Successfully saved {len(star_records)} star count records")
            
        except Exception as e:
            self.connection.rollback()
            print(f"Error saving star counts: {e}")
            raise
        finally:
            cursor.close()

    def get_repository_by_id(self, repo_id: int) -> Repository:
        """Retrieve a repository by its ID."""
        cursor = self.connection.cursor()
        
        try:
            query = """
                SELECT id, name_with_owner, name, owner_login,
                       created_at, updated_at, pushed_at,
                       is_archived, is_fork, is_private
                FROM repositories
                WHERE id = %s;
            """
            
            cursor.execute(query, (repo_id,))
            row = cursor.fetchone()
            
            if not row:
                raise ValueError(f"Repository with id {repo_id} not found")
            
            return Repository(
                id=row[0],
                name_with_owner=row[1],
                name=row[2],
                owner_login=row[3],
                star_count=0,  # Not fetched here
                created_at=row[4],
                updated_at=row[5],
                pushed_at=row[6],
                is_archived=row[7],
                is_fork=row[8],
                is_private=row[9]
            )
            
        finally:
            cursor.close()

    def close(self) -> None:
        """Close the database connection."""
        if self.connection:
            self.connection.close()
