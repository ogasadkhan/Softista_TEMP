# Repository Interface - Port for database operations (Hexagonal Architecture)

from abc import ABC, abstractmethod
from typing import List
from src.domain.models import Repository, RepositoryStar


class RepositoryPort(ABC):
    """Abstract interface for repository data access."""

    @abstractmethod
    def save_repositories(self, repositories: List[Repository]) -> None:
        """Save or update repositories in the database."""
        pass

    @abstractmethod
    def save_star_counts(self, star_records: List[RepositoryStar]) -> None:
        """Save star count records for repositories."""
        pass

    @abstractmethod
    def get_repository_by_id(self, repo_id: int) -> Repository:
        """Retrieve a repository by its ID."""
        pass

    @abstractmethod
    def close(self) -> None:
        """Close database connection."""
        pass
