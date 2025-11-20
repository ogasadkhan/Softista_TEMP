# GitHub API Client - Anti-Corruption Layer with rate limiting and retries

import os
import time
import requests
from typing import List, Dict, Any, Optional
from tenacity import retry, stop_after_attempt, wait_exponential, retry_if_exception_type
from src.domain.models import Repository


class GitHubAPIException(Exception):
    """Custom exception for GitHub API errors."""
    pass


class RateLimitException(GitHubAPIException):
    """Exception raised when rate limit is exceeded."""
    pass


class GitHubGraphQLClient:
    """
    Anti-corruption layer for GitHub GraphQL API.
    Handles rate limiting, retries, and data transformation.
    """

    GRAPHQL_ENDPOINT = "https://api.github.com/graphql"
    
    # GraphQL query to fetch repositories with star counts
    REPO_QUERY = """
    query($cursor: String) {
      search(query: "stars:>1", type: REPOSITORY, first: 100, after: $cursor) {
        pageInfo {
          hasNextPage
          endCursor
        }
        nodes {
          ... on Repository {
            databaseId
            nameWithOwner
            name
            owner {
              login
            }
            stargazerCount
            createdAt
            updatedAt
            pushedAt
            isArchived
            isFork
            isPrivate
          }
        }
      }
      rateLimit {
        remaining
        resetAt
        cost
      }
    }
    """

    def __init__(self, token: Optional[str] = None):
        """Initialize the GitHub API client with authentication token."""
        self.token = token or os.getenv('GITHUB_TOKEN')
        if not self.token:
            raise ValueError("GitHub token is required. Set GITHUB_TOKEN environment variable.")
        
        self.headers = {
            "Authorization": f"Bearer {self.token}",
            "Content-Type": "application/json"
        }
        self.rate_limit_remaining = 5000
        self.rate_limit_reset_at = None

    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=4, max=10),
        retry=retry_if_exception_type((requests.exceptions.RequestException, RateLimitException))
    )
    def _execute_query(self, query: str, variables: Dict[str, Any]) -> Dict[str, Any]:
        """
        Execute a GraphQL query with retry mechanism.
        
        Args:
            query: GraphQL query string
            variables: Query variables
            
        Returns:
            Response data
            
        Raises:
            RateLimitException: When rate limit is exceeded
            GitHubAPIException: For other API errors
        """
        # Check rate limit before making request
        if self.rate_limit_remaining < 10:
            self._handle_rate_limit()

        payload = {
            "query": query,
            "variables": variables
        }

        try:
            response = requests.post(
                self.GRAPHQL_ENDPOINT,
                json=payload,
                headers=self.headers,
                timeout=30
            )
            response.raise_for_status()
            
            data = response.json()
            
            # Check for GraphQL errors
            if 'errors' in data:
                error_msg = data['errors'][0].get('message', 'Unknown error')
                if 'rate limit' in error_msg.lower():
                    raise RateLimitException(error_msg)
                raise GitHubAPIException(f"GraphQL error: {error_msg}")
            
            # Update rate limit info
            if 'data' in data and 'rateLimit' in data['data']:
                rate_limit = data['data']['rateLimit']
                self.rate_limit_remaining = rate_limit['remaining']
                self.rate_limit_reset_at = rate_limit['resetAt']
                print(f"Rate limit remaining: {self.rate_limit_remaining}")
            
            return data['data']
            
        except requests.exceptions.HTTPError as e:
            if e.response.status_code == 403:
                raise RateLimitException("Rate limit exceeded")
            raise GitHubAPIException(f"HTTP error: {e}")
        except requests.exceptions.RequestException as e:
            raise GitHubAPIException(f"Request error: {e}")

    def _handle_rate_limit(self) -> None:
        """Handle rate limit by waiting until reset time."""
        if self.rate_limit_reset_at:
            from datetime import datetime
            reset_time = datetime.fromisoformat(self.rate_limit_reset_at.replace('Z', '+00:00'))
            now = datetime.now(reset_time.tzinfo)
            wait_seconds = (reset_time - now).total_seconds()
            
            if wait_seconds > 0:
                print(f"Rate limit exceeded. Waiting {wait_seconds:.0f} seconds until reset...")
                time.sleep(wait_seconds + 5)  # Add 5 second buffer
                self.rate_limit_remaining = 5000

    def fetch_repositories(self, max_repos: int = 100000) -> List[Repository]:
        """
        Fetch repositories from GitHub with pagination.
        
        Args:
            max_repos: Maximum number of repositories to fetch
            
        Returns:
            List of Repository domain models
        """
        repositories = []
        cursor = None
        fetched_count = 0

        print(f"Starting to fetch up to {max_repos} repositories...")

        while fetched_count < max_repos:
            variables = {"cursor": cursor}
            
            try:
                data = self._execute_query(self.REPO_QUERY, variables)
                search_results = data['search']
                
                # Transform GraphQL response to domain models
                for node in search_results['nodes']:
                    if node and 'databaseId' in node:
                        try:
                            repo = Repository.from_graphql_response(node)
                            repositories.append(repo)
                            fetched_count += 1
                            
                            if fetched_count >= max_repos:
                                break
                        except (KeyError, ValueError) as e:
                            print(f"Error parsing repository: {e}")
                            continue
                
                print(f"Fetched {fetched_count} repositories so far...")
                
                # Check if there are more pages
                page_info = search_results['pageInfo']
                if not page_info['hasNextPage'] or fetched_count >= max_repos:
                    break
                
                cursor = page_info['endCursor']
                
                # Small delay between requests to be nice to the API
                time.sleep(0.5)
                
            except GitHubAPIException as e:
                print(f"Error fetching repositories: {e}")
                break

        print(f"Completed fetching {len(repositories)} repositories")
        return repositories
