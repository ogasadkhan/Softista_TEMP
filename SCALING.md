# Scaling to 500 Million Repositories

This document outlines the architectural changes, infrastructure requirements, and optimization strategies needed to scale the GitHub crawler from 100,000 to 500 million repositories.

## 📊 Scale Analysis

### Current State (100k repos)
- **API Calls**: ~1,000 GraphQL queries
- **Duration**: 15-20 minutes
- **Database Size**: ~10 MB
- **Rate Limit**: Single token (5,000 points/hour)

### Target State (500M repos)
- **API Calls**: ~5,000,000 GraphQL queries
- **Duration**: Weeks with single token → Hours with distributed system
- **Database Size**: ~50 GB (repos) + star history
- **Rate Limit**: Multiple tokens required

## 🏗️ Architectural Changes

### 1. Distributed Crawling System

#### Message Queue Architecture
```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│  Scheduler  │─────▶│ Message Queue│◀────▶│   Workers   │
│  (Master)   │      │  (RabbitMQ/  │      │   (Pool)    │
└─────────────┘      │   Kafka)     │      └─────────────┘
                     └──────────────┘
                            │
                            ▼
                     ┌──────────────┐
                     │  PostgreSQL  │
                     │   (Sharded)  │
                     └──────────────┘
```

**Implementation Strategy**:
- **Scheduler**: Generates work units (repository ID ranges)
- **Message Queue**: Distributes work across workers
- **Workers**: Independent crawler instances (horizontally scalable)
- **Dead Letter Queue**: Handle failed tasks for retry

**Benefits**:
- Horizontal scalability
- Fault tolerance
- Load balancing
- Progress tracking

### 2. Multiple GitHub API Tokens

#### Token Pool Management
```python
class TokenPool:
    """Manages multiple GitHub tokens with round-robin and rate limit tracking."""
    
    def __init__(self, tokens: List[str]):
        self.tokens = [Token(t) for t in tokens]
        self.current_index = 0
    
    def get_available_token(self) -> Token:
        """Get token with available rate limit."""
        for _ in range(len(self.tokens)):
            token = self.tokens[self.current_index]
            self.current_index = (self.current_index + 1) % len(self.tokens)
            
            if token.has_available_quota():
                return token
        
        # All tokens exhausted, wait for reset
        self._wait_for_token_reset()
        return self.get_available_token()
```

**Token Requirements**:
- ~100-200 tokens for 24-hour completion
- GitHub Apps provide 15,000 points/hour (3x regular tokens)
- Consider GitHub Enterprise for unlimited rate limits

### 3. Database Sharding

#### Horizontal Partitioning Strategy

**Shard by Repository ID**:
```sql
-- Shard 1: repo_id % 10 = 0
-- Shard 2: repo_id % 10 = 1
-- ...
-- Shard 10: repo_id % 10 = 9

CREATE TABLE repositories_shard_0 (
    CHECK (id % 10 = 0)
) INHERITS (repositories);

CREATE TABLE repositories_shard_1 (
    CHECK (id % 10 = 1)
) INHERITS (repositories);
```

**Shard Routing Layer**:
```python
class ShardedRepository:
    def __init__(self, shard_connections: Dict[int, Connection]):
        self.shards = shard_connections
    
    def get_shard(self, repo_id: int) -> Connection:
        shard_id = repo_id % len(self.shards)
        return self.shards[shard_id]
    
    def save_repository(self, repo: Repository):
        shard = self.get_shard(repo.id)
        # Save to appropriate shard
```

**Alternative: Time-based Partitioning**:
- Partition by crawl date for temporal queries
- Easier archival of old data
- Better for analytics workloads

### 4. Caching Layer

#### Multi-tier Caching Strategy

**Redis Cache**:
```python
class CachedRepository:
    def __init__(self, redis_client, postgres_repo):
        self.cache = redis_client
        self.db = postgres_repo
    
    def get_repository(self, repo_id: int) -> Repository:
        # Check cache first
        cached = self.cache.get(f"repo:{repo_id}")
        if cached:
            return Repository.from_json(cached)
        
        # Cache miss, fetch from DB
        repo = self.db.get_repository_by_id(repo_id)
        
        # Store in cache (TTL: 1 hour)
        self.cache.setex(
            f"repo:{repo_id}", 
            3600, 
            repo.to_json()
        )
        
        return repo
```

**Cache Strategy**:
- **Hot Data**: Recently crawled repos (Redis)
- **Warm Data**: Recent star counts (Redis/Memcached)
- **Cold Data**: Historical data (PostgreSQL)

### 5. Incremental Crawling

#### Smart Update Strategy

```python
class IncrementalCrawler:
    """Only crawl repositories that need updating."""
    
    def get_repositories_to_crawl(self) -> List[int]:
        """
        Prioritize repositories by:
        1. Never crawled
        2. High activity (frequent updates)
        3. Last crawled > 24 hours ago
        """
        query = """
            SELECT id, updated_at, last_crawled_at
            FROM repositories
            WHERE 
                last_crawled_at IS NULL OR
                last_crawled_at < NOW() - INTERVAL '24 hours' OR
                (updated_at > last_crawled_at AND is_archived = false)
            ORDER BY 
                CASE 
                    WHEN last_crawled_at IS NULL THEN 0
                    WHEN updated_at > last_crawled_at THEN 1
                    ELSE 2
                END,
                last_crawled_at ASC NULLS FIRST
            LIMIT 1000000;
        """
```

**Benefits**:
- Reduces API calls by ~80-90% for daily updates
- Focuses on active repositories
- Archived repos checked less frequently

### 6. Data Compression and Archival

#### Historical Data Management

```sql
-- Archive old star counts to compressed format
CREATE TABLE repository_stars_archive (
    repository_id BIGINT,
    star_history JSONB,  -- Compressed daily snapshots
    year_month VARCHAR(7),
    PRIMARY KEY (repository_id, year_month)
);

-- Compress data older than 3 months
INSERT INTO repository_stars_archive
SELECT 
    repository_id,
    jsonb_object_agg(DATE(recorded_at), star_count) as star_history,
    TO_CHAR(recorded_at, 'YYYY-MM') as year_month
FROM repository_stars
WHERE recorded_at < NOW() - INTERVAL '3 months'
GROUP BY repository_id, TO_CHAR(recorded_at, 'YYYY-MM');

-- Delete archived data from main table
DELETE FROM repository_stars
WHERE recorded_at < NOW() - INTERVAL '3 months';
```

## 🚀 Infrastructure Requirements

### Compute Resources

#### Worker Nodes
- **Count**: 50-100 crawler workers
- **Type**: c5.xlarge (4 vCPU, 8 GB RAM)
- **Purpose**: Parallel API requests
- **Cost**: ~$3,000-6,000/month

#### Database Servers
- **Primary**: PostgreSQL cluster (master + 2 replicas)
- **Type**: db.r6g.2xlarge (8 vCPU, 64 GB RAM)
- **Storage**: 1 TB SSD with auto-scaling
- **Cost**: ~$2,000-3,000/month

#### Cache Servers
- **Type**: Redis cluster
- **Size**: cache.r6g.large (2 vCPU, 13 GB RAM)
- **Purpose**: Hot data caching
- **Cost**: ~$400-600/month

#### Message Queue
- **Type**: Amazon MQS (RabbitMQ) or Kafka
- **Purpose**: Task distribution
- **Cost**: ~$200-400/month

### Network Architecture

```
┌──────────────────────────────────────────────────────────┐
│                     Load Balancer                        │
└───────────────────┬──────────────────────────────────────┘
                    │
    ┌───────────────┼───────────────┐
    │               │               │
    ▼               ▼               ▼
┌────────┐    ┌────────┐    ┌────────┐
│Worker 1│    │Worker 2│... │Worker N│
└────┬───┘    └────┬───┘    └────┬───┘
     │             │             │
     └─────────────┼─────────────┘
                   │
         ┌─────────┴─────────┐
         │                   │
         ▼                   ▼
    ┌────────┐         ┌──────────┐
    │ Cache  │         │ Database │
    │(Redis) │         │(Postgres)│
    └────────┘         └──────────┘
```

### Storage Optimization

#### Data Volume Estimates
```
Repositories:     500M × 500 bytes  = 250 GB
Star History:     500M × 2 KB/year  = 1 TB/year
Metadata (JSONB): 500M × 1 KB       = 500 GB
Indexes:          ~30% overhead     = 525 GB
─────────────────────────────────────────────
Total:                               ~2.3 TB
```

#### Partitioning Strategy
- Monthly partitions for star history
- Archive partitions to S3/Glacier after 1 year
- Keep last 3 months in hot storage

## ⚡ Performance Optimizations

### 1. GraphQL Query Optimization

```graphql
# Fetch multiple repos in single query (current: 100)
# Increase to maximum allowed

query($ids: [ID!]!) {
  nodes(ids: $ids) {
    ... on Repository {
      databaseId
      nameWithOwner
      stargazerCount
      # Only fetch needed fields
    }
  }
}
```

### 2. Database Connection Pooling

```python
from psycopg2.pool import ThreadedConnectionPool

class PooledRepository:
    def __init__(self, min_conn=10, max_conn=100):
        self.pool = ThreadedConnectionPool(
            min_conn, max_conn,
            **connection_params
        )
    
    def get_connection(self):
        return self.pool.getconn()
    
    def return_connection(self, conn):
        self.pool.putconn(conn)
```

### 3. Batch Size Tuning

```python
# Optimize batch sizes based on data size
BATCH_SIZE = 5000  # Increase from 1000
COMMIT_INTERVAL = 10000  # Commit every N records
```

### 4. Index Optimization

```sql
-- Composite indexes for common queries
CREATE INDEX idx_repos_crawl_priority 
ON repositories (last_crawled_at, updated_at, is_archived);

-- Partial indexes for active repos
CREATE INDEX idx_active_repos 
ON repositories (last_crawled_at)
WHERE is_archived = false AND is_private = false;

-- Covering indexes to avoid table lookups
CREATE INDEX idx_repo_stars_covering 
ON repository_stars (repository_id, recorded_at) 
INCLUDE (star_count);
```

## 📈 Schema Evolution for Extended Metadata

### Flexible Extension Pattern

```sql
-- Core tables remain normalized
-- New metadata uses JSONB for flexibility

-- Example: Adding issue tracking
ALTER TABLE issues ADD COLUMN IF NOT EXISTS 
    metadata JSONB DEFAULT '{}';

-- Efficient updates using JSONB operations
UPDATE issues 
SET metadata = metadata || jsonb_build_object(
    'label_count', (
        SELECT COUNT(*) 
        FROM issue_labels 
        WHERE issue_id = issues.id
    )
)
WHERE id = 123;

-- Index on JSONB for fast queries
CREATE INDEX idx_issues_metadata ON issues 
USING gin(metadata);
```

### Incremental Comment Updates

```python
def update_comments_incrementally(pr_id: int, new_comment_count: int):
    """
    Efficiently update comment count without fetching all comments.
    Only sync when count changes.
    """
    query = """
        UPDATE pull_requests
        SET comment_count = %s,
            last_crawled_at = NOW()
        WHERE id = %s AND comment_count != %s
        RETURNING id;
    """
    
    cursor.execute(query, (new_comment_count, pr_id, new_comment_count))
    
    # Only affected if count changed
    return cursor.rowcount > 0
```

### Event Sourcing for Audit Trail

```sql
-- Track all changes as events
CREATE TABLE repository_events (
    id BIGSERIAL PRIMARY KEY,
    repository_id BIGINT NOT NULL,
    event_type VARCHAR(50) NOT NULL,
    event_data JSONB NOT NULL,
    occurred_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
);

-- Example events:
-- { "type": "stars_changed", "old": 100, "new": 150 }
-- { "type": "pr_created", "pr_id": 456 }
-- { "type": "comment_added", "comment_id": 789 }

-- Partition by time for efficient queries
CREATE TABLE repository_events_2025_01 
PARTITION OF repository_events
FOR VALUES FROM ('2025-01-01') TO ('2025-02-01');
```

## 🔄 Daily Update Strategy

### Differential Sync

```python
class DifferentialCrawler:
    """Smart crawler that minimizes API calls."""
    
    def sync_repository(self, repo_id: int):
        # 1. Fetch only changed data
        last_sync = self.get_last_sync_time(repo_id)
        
        # 2. Query only updated resources
        query = """
            query($id: ID!, $since: DateTime!) {
                node(id: $id) {
                    ... on Repository {
                        # Only fetch if updated
                        stargazerCount
                        
                        # Fetch new issues
                        issues(first: 100, filterBy: {since: $since}) {
                            nodes { ... }
                        }
                        
                        # Fetch new PRs
                        pullRequests(first: 100, orderBy: {field: UPDATED_AT, direction: DESC}) {
                            nodes { ... }
                        }
                    }
                }
            }
        """
        
        # 3. Update only changed records
        self.update_changed_records(repo_id, data)
```

## 💰 Cost Optimization

### Estimated Monthly Costs (AWS)

| Component | Configuration | Cost |
|-----------|--------------|------|
| Crawler Workers (100) | c5.xlarge spot instances | $3,000 |
| PostgreSQL Cluster | db.r6g.2xlarge + replicas | $2,500 |
| Redis Cache | cache.r6g.large | $500 |
| S3 Storage (Archives) | 10 TB Standard-IA | $200 |
| Data Transfer | 5 TB/month | $450 |
| Message Queue | RabbitMQ cluster | $300 |
| **Total** | | **~$7,000/month** |

### Cost Reduction Strategies

1. **Spot Instances**: Use for crawler workers (60-80% savings)
2. **Reserved Instances**: For database servers (40% savings)
3. **S3 Glacier**: Archive old data (90% storage savings)
4. **Compression**: JSONB compression reduces storage by 50%
5. **Smart Scheduling**: Crawl during off-peak API hours

## 🎯 Implementation Roadmap

### Phase 1: Foundation (Weeks 1-2)
- [ ] Implement message queue infrastructure
- [ ] Set up token pool management
- [ ] Create worker deployment scripts
- [ ] Test with 1M repositories

### Phase 2: Scaling (Weeks 3-4)
- [ ] Deploy database sharding
- [ ] Implement caching layer
- [ ] Set up monitoring and alerting
- [ ] Test with 10M repositories

### Phase 3: Optimization (Weeks 5-6)
- [ ] Fine-tune batch sizes
- [ ] Optimize database indexes
- [ ] Implement incremental crawling
- [ ] Load testing

### Phase 4: Production (Week 7+)
- [ ] Full 500M repository crawl
- [ ] Daily differential updates
- [ ] Performance monitoring
- [ ] Cost optimization

## 📊 Monitoring and Observability

### Key Metrics

```python
# Prometheus metrics
crawler_repos_processed = Counter('crawler_repos_processed_total')
crawler_api_calls = Counter('crawler_api_calls_total')
crawler_rate_limit_hits = Counter('crawler_rate_limit_hits_total')
crawler_errors = Counter('crawler_errors_total', ['error_type'])
crawler_duration = Histogram('crawler_request_duration_seconds')
db_query_duration = Histogram('db_query_duration_seconds', ['query_type'])
```

### Alerting Thresholds

- API rate limit > 90%: Scale down workers
- Error rate > 5%: Investigate failures
- Database CPU > 80%: Add read replicas
- Queue depth > 10,000: Add more workers

## 🔒 Security Considerations

1. **Token Security**: Store in AWS Secrets Manager / HashiCorp Vault
2. **Database Encryption**: Enable at-rest and in-transit encryption
3. **Network Isolation**: VPC with private subnets
4. **Access Control**: IAM roles with least privilege
5. **Audit Logging**: CloudWatch/CloudTrail for all operations

## 🎓 Lessons Learned

### What Works Well
✅ Immutable domain models simplify concurrency
✅ UPSERT operations minimize database contention
✅ Anti-corruption layer isolates API changes
✅ Batch operations improve throughput 10x

### What to Improve
⚠️ Need connection pooling for high concurrency
⚠️ Monitoring essential at scale
⚠️ Data archival strategy critical for storage costs
⚠️ Token management becomes complex at scale

---

**Summary**: Scaling to 500M repositories requires distributed architecture, database sharding, intelligent caching, and significant infrastructure investment. The key is incremental crawling and efficient update strategies to minimize API calls and database operations.
