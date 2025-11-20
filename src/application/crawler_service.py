# Crawler Service - Application layer orchestrating the crawling process

from typing import List
from datetime import datetime
from src.domain.models import Repository, RepositoryStar
from src.domain.repository_port import RepositoryPort
from src.infrastructure.github_client import GitHubGraphQLClient


class CrawlerService:
    """
    Application service that orchestrates the GitHub crawling process.
    Follows clean architecture principles with separation of concerns.
    """

    def __init__(self, github_client: GitHubGraphQLClient, repository: RepositoryPort):
        """
        Initialize the crawler service.
        
        Args:
            github_client: GitHub API client (anti-corruption layer)
            repository: Database repository (port implementation)
        """
        self.github_client = github_client
        self.repository = repository

    def crawl_and_store(self, max_repos: int = 100000) -> int:
        """
        Main crawling workflow: fetch repositories and store them efficiently.
        
        Args:
            max_repos: Maximum number of repositories to crawl
            
        Returns:
            Number of repositories successfully crawled and stored
        """
        print(f"Starting crawl for up to {max_repos} repositories...")
        
        try:
            # Fetch repositories from GitHub API
            repositories = self.github_client.fetch_repositories(max_repos)
            
            if not repositories:
                print("No repositories fetched")
                return 0
            
            # Store repositories in database
            self._store_repositories(repositories)
            
            # Store star counts separately for temporal tracking
            self._store_star_counts(repositories)
            
            print(f"Successfully crawled and stored {len(repositories)} repositories")
            return len(repositories)
            
        except Exception as e:
            print(f"Error during crawl: {e}")
            raise

    def _store_repositories(self, repositories: List[Repository]) -> None:
        """Store repositories in the database using efficient batch operations."""
        print(f"Storing {len(repositories)} repositories...")
        self.repository.save_repositories(repositories)

    def _store_star_counts(self, repositories: List[Repository]) -> None:
        """
        Store star counts as separate records for temporal tracking.
        This allows us to track star count changes over time.
        """
        print(f"Storing star counts for {len(repositories)} repositories...")
        
        recorded_at = datetime.now()
        star_records = [
            RepositoryStar(
                repository_id=repo.id,
                star_count=repo.star_count,
                recorded_at=recorded_at
            )
            for repo in repositories
        ]
        
        self.repository.save_star_counts(star_records)
