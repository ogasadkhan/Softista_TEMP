# Domain Models - Core business entities (immutable where possible)

from dataclasses import dataclass
from datetime import datetime
from typing import Optional


@dataclass(frozen=True)
class Repository:
    """Immutable domain model for a GitHub repository."""
    id: int
    name_with_owner: str
    name: str
    owner_login: str
    star_count: int
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None
    pushed_at: Optional[datetime] = None
    is_archived: bool = False
    is_fork: bool = False
    is_private: bool = False

    @staticmethod
    def from_graphql_response(node: dict) -> 'Repository':
        """Factory method to create Repository from GraphQL response."""
        return Repository(
            id=int(node['databaseId']),
            name_with_owner=node['nameWithOwner'],
            name=node['name'],
            owner_login=node['owner']['login'],
            star_count=node['stargazerCount'],
            created_at=_parse_datetime(node.get('createdAt')),
            updated_at=_parse_datetime(node.get('updatedAt')),
            pushed_at=_parse_datetime(node.get('pushedAt')),
            is_archived=node.get('isArchived', False),
            is_fork=node.get('isFork', False),
            is_private=node.get('isPrivate', False)
        )


@dataclass(frozen=True)
class RepositoryStar:
    """Immutable domain model for repository star count at a point in time."""
    repository_id: int
    star_count: int
    recorded_at: datetime


def _parse_datetime(dt_str: Optional[str]) -> Optional[datetime]:
    """Parse ISO 8601 datetime string."""
    if not dt_str:
        return None
    try:
        return datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
    except (ValueError, AttributeError):
        return None
