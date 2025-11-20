#!/usr/bin/env python3
"""
Main crawler script - Entry point for the GitHub crawler application.
"""

import os
import sys
from dotenv import load_dotenv

# Add src to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.infrastructure.github_client import GitHubGraphQLClient
from src.infrastructure.postgres_repository import PostgreSQLRepository
from src.application.crawler_service import CrawlerService


def get_db_connection_params():
    """Get database connection parameters from environment variables."""
    return {
        'host': os.getenv('DATABASE_HOST', 'localhost'),
        'port': int(os.getenv('DATABASE_PORT', 5432)),
        'database': os.getenv('DATABASE_NAME', 'github_crawler'),
        'user': os.getenv('DATABASE_USER', 'postgres'),
        'password': os.getenv('DATABASE_PASSWORD', 'postgres')
    }


def main():
    """Main crawler execution."""
    # Load environment variables
    load_dotenv()
    
    # Get target repository count from environment or use default
    max_repos = int(os.getenv('MAX_REPOS', 100000))
    
    print("="*70)
    print("GitHub Repository Crawler")
    print("="*70)
    print(f"Target: {max_repos} repositories")
    print("="*70)
    
    try:
        # Initialize GitHub client (anti-corruption layer)
        github_token = os.getenv('GITHUB_TOKEN')
        if not github_token:
            print("Error: GITHUB_TOKEN environment variable not set")
            print("Please set your GitHub token in .env file or environment")
            sys.exit(1)
        
        github_client = GitHubGraphQLClient(github_token)
        
        # Initialize PostgreSQL repository
        db_params = get_db_connection_params()
        postgres_repo = PostgreSQLRepository(db_params)
        
        # Initialize crawler service
        crawler_service = CrawlerService(github_client, postgres_repo)
        
        # Execute crawl
        count = crawler_service.crawl_and_store(max_repos)
        
        # Cleanup
        postgres_repo.close()
        
        print("="*70)
        print(f"Crawl completed successfully!")
        print(f"Total repositories processed: {count}")
        print("="*70)
        
        return 0
        
    except KeyboardInterrupt:
        print("\nCrawl interrupted by user")
        return 1
    except Exception as e:
        print(f"\nError during crawl: {e}")
        import traceback
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
