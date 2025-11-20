# GitHub Crawler - Star Count Tracker

A production-grade GitHub repository crawler that collects star counts for 100,000+ repositories using GitHub's GraphQL API. Built with clean architecture principles, featuring efficient database operations, comprehensive rate limiting, and automated CI/CD pipeline.

## 🌟 Features

- **Clean Architecture**: Hexagonal architecture with clear separation of concerns
- **Anti-Corruption Layer**: GitHub API client with comprehensive error handling
- **Efficient Database Operations**: Batch upserts minimize database operations
- **Rate Limiting & Retries**: Automatic handling of GitHub API rate limits with exponential backoff
- **Temporal Star Tracking**: Track star count changes over time
- **Extensible Schema**: Designed to easily add issues, PRs, comments, reviews, and CI checks
- **CI/CD Pipeline**: Fully automated GitHub Actions workflow with PostgreSQL service container
- **Immutable Domain Models**: Frozen dataclasses for thread safety

## 📁 Project Structure

```
Softista/
├── .github/
│   └── workflows/
│       └── crawler.yml          # GitHub Actions pipeline
├── src/
│   ├── domain/                  # Core business logic
│   │   ├── models.py            # Immutable domain models
│   │   └── repository_port.py  # Repository interface (port)
│   ├── infrastructure/          # External integrations
│   │   ├── github_client.py    # Anti-corruption layer for GitHub API
│   │   └── postgres_repository.py  # PostgreSQL adapter
│   └── application/
│       └── crawler_service.py  # Application orchestration
├── schema.sql                   # Database schema with future extensions
├── setup_postgres.py            # Database initialization script
├── crawl_stars.py               # Main crawler entry point
├── export_data.py               # Data export utility
├── requirements.txt             # Python dependencies
├── .env.example                 # Environment template
└── README.md
```

## 🏗️ Architecture

### Clean Architecture Principles

1. **Domain Layer**: Pure business logic with immutable models
2. **Application Layer**: Orchestrates use cases and workflows
3. **Infrastructure Layer**: External integrations (GitHub API, PostgreSQL)
4. **Ports & Adapters**: Interface-based design for easy testing and swapping

### Key Design Patterns

- **Repository Pattern**: Abstract data access behind interfaces
- **Anti-Corruption Layer**: Protects domain from external API changes
- **Immutability**: Frozen dataclasses prevent unintended mutations
- **Dependency Injection**: Components receive dependencies via constructors

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 15+
- GitHub Personal Access Token

### Local Setup

1. **Clone the repository**
   ```bash
   git clone <your-repo-url>
   cd Softista
   ```

2. **Create and activate virtual environment**
   ```bash
   python -m venv venv
   
   # Windows
   .\venv\Scripts\activate
   
   # Linux/Mac
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure environment**
   ```bash
   # Copy the example environment file
   copy .env.example .env  # Windows
   # OR
   cp .env.example .env    # Linux/Mac
   
   # Edit .env and add your GitHub token
   # You can create a token at: https://github.com/settings/tokens
   # Required scope: public_repo (or full repo for private repos)
   ```

5. **Setup PostgreSQL database**
   
   First, create the database:
   ```bash
   # Using psql
   psql -U postgres
   CREATE DATABASE github_crawler;
   \q
   ```
   
   Then run the setup script:
   ```bash
   python setup_postgres.py
   ```

6. **Run the crawler**
   ```bash
   python crawl_stars.py
   ```

7. **Export results**
   ```bash
   python export_data.py
   ```

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_HOST` | PostgreSQL host | `localhost` |
| `DATABASE_PORT` | PostgreSQL port | `5432` |
| `DATABASE_NAME` | Database name | `github_crawler` |
| `DATABASE_USER` | Database user | `postgres` |
| `DATABASE_PASSWORD` | Database password | `postgres` |
| `GITHUB_TOKEN` | GitHub API token | **Required** |
| `MAX_REPOS` | Max repos to crawl | `100000` |

## 📊 Database Schema

### Core Tables

- **repositories**: Stores repository metadata
- **repository_stars**: Temporal star count tracking
- **repository_metadata**: Flexible JSONB for additional metadata

### Future Extension Tables

- **issues**: Issue tracking with comment counts
- **pull_requests**: PR tracking with reviews and commits
- **comments**: Comments on issues and PRs
- **pull_request_reviews**: PR review records
- **commits**: Commit history in PRs
- **ci_checks**: CI/CD check results

### Efficient Update Strategy

The schema uses several optimization techniques:

1. **UPSERT Operations**: `ON CONFLICT DO UPDATE` minimizes affected rows
2. **Partial Updates**: Only updates changed fields using `WHERE ... IS DISTINCT FROM`
3. **Indexed Lookups**: Strategic indexes on foreign keys and timestamps
4. **Batch Operations**: `execute_batch` for efficient bulk inserts
5. **Temporal Tracking**: Separate star count records enable trend analysis

## 🎯 GitHub Actions Pipeline

The CI/CD pipeline automatically:

1. Sets up PostgreSQL service container
2. Installs Python dependencies
3. Creates database schema
4. Crawls 100,000 repositories
5. Exports data as CSV artifacts
6. Uploads results for download

### Running the Pipeline

The pipeline runs automatically:
- On push to main/master
- On pull requests
- Daily at midnight UTC (for fresh data)
- Manually via workflow dispatch

### Viewing Results

1. Go to your repository on GitHub
2. Click "Actions" tab
3. Select a workflow run
4. Download the artifacts under "Artifacts" section

## 📈 Performance Characteristics

### Current Implementation (100k repos)

- **API Calls**: ~1,000 GraphQL queries (100 repos per query)
- **Rate Limit**: 5,000 points/hour (default GitHub token)
- **Estimated Duration**: 15-20 minutes (with rate limit handling)
- **Database Operations**: Batch upserts (1,000 rows per batch)
- **Memory Usage**: ~50MB (streaming design)

### Optimization Techniques

1. **Pagination**: Cursor-based pagination for memory efficiency
2. **Batch Processing**: Database operations in batches of 1,000
3. **Rate Limit Awareness**: Proactive rate limit checking
4. **Retry Logic**: Exponential backoff for transient failures
5. **Minimal Data Transfer**: Only fetches required fields

## 📝 Scaling to 500 Million Repositories

See [SCALING.md](./SCALING.md) for detailed analysis of scaling strategies, including:

- Distributed crawling architecture
- Sharding strategies
- Message queue integration
- Caching layers
- Infrastructure recommendations

## 🧪 Testing

### Manual Testing

```bash
# Test with smaller dataset
export MAX_REPOS=1000
python crawl_stars.py

# Verify data
python export_data.py
cat output/summary.txt
```

### Database Verification

```sql
-- Count repositories
SELECT COUNT(*) FROM repositories;

-- Check star counts
SELECT COUNT(*) FROM repository_stars;

-- Top repositories by stars
SELECT r.name_with_owner, rs.star_count
FROM repository_stars rs
JOIN repositories r ON rs.repository_id = r.id
ORDER BY rs.star_count DESC
LIMIT 10;
```

## 🤝 Contributing

This is a technical assignment project, but improvements are welcome:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## 📄 License

This project is created for educational purposes as part of a technical assessment.

## 🙏 Acknowledgments

- GitHub GraphQL API documentation
- PostgreSQL performance optimization guides
- Clean Architecture principles by Robert C. Martin

## 📞 Support

For questions or issues:
1. Check the documentation
2. Review the GitHub Actions logs
3. Examine database error logs
4. Verify environment configuration

---

**Built with ❤️ using Clean Architecture principles**
