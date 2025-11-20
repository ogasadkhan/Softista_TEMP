-- GitHub Repositories Table
-- Stores basic repository information with efficient indexing for updates
CREATE TABLE IF NOT EXISTS repositories (
    id BIGINT PRIMARY KEY,
    name_with_owner VARCHAR(255) NOT NULL,
    name VARCHAR(255) NOT NULL,
    owner_login VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE,
    pushed_at TIMESTAMP WITH TIME ZONE,
    is_archived BOOLEAN DEFAULT FALSE,
    is_fork BOOLEAN DEFAULT FALSE,
    is_private BOOLEAN DEFAULT FALSE,
    last_crawled_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(name_with_owner)
);

-- Repository Stars Table
-- Stores star counts with temporal tracking for daily updates
CREATE TABLE IF NOT EXISTS repository_stars (
    id SERIAL PRIMARY KEY,
    repository_id BIGINT NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    star_count INTEGER NOT NULL DEFAULT 0,
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(repository_id, recorded_at)
);

-- Repository Metadata Table (Future Extension)
-- Flexible schema for additional metadata like forks, watchers, etc.
CREATE TABLE IF NOT EXISTS repository_metadata (
    id SERIAL PRIMARY KEY,
    repository_id BIGINT NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    metadata_type VARCHAR(50) NOT NULL,
    metadata_value JSONB NOT NULL,
    recorded_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Issues Table (Future Extension)
CREATE TABLE IF NOT EXISTS issues (
    id BIGINT PRIMARY KEY,
    repository_id BIGINT NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    number INTEGER NOT NULL,
    title TEXT NOT NULL,
    state VARCHAR(20) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE,
    closed_at TIMESTAMP WITH TIME ZONE,
    comment_count INTEGER DEFAULT 0,
    last_crawled_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(repository_id, number)
);

-- Pull Requests Table (Future Extension)
CREATE TABLE IF NOT EXISTS pull_requests (
    id BIGINT PRIMARY KEY,
    repository_id BIGINT NOT NULL REFERENCES repositories(id) ON DELETE CASCADE,
    number INTEGER NOT NULL,
    title TEXT NOT NULL,
    state VARCHAR(20) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE,
    closed_at TIMESTAMP WITH TIME ZONE,
    merged_at TIMESTAMP WITH TIME ZONE,
    comment_count INTEGER DEFAULT 0,
    review_count INTEGER DEFAULT 0,
    commit_count INTEGER DEFAULT 0,
    last_crawled_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    UNIQUE(repository_id, number)
);

-- Comments Table (Future Extension - handles both issue and PR comments)
CREATE TABLE IF NOT EXISTS comments (
    id BIGINT PRIMARY KEY,
    parent_type VARCHAR(20) NOT NULL, -- 'issue' or 'pull_request'
    parent_id BIGINT NOT NULL,
    body TEXT,
    author_login VARCHAR(255),
    created_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE,
    last_crawled_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- PR Reviews Table (Future Extension)
CREATE TABLE IF NOT EXISTS pull_request_reviews (
    id BIGINT PRIMARY KEY,
    pull_request_id BIGINT NOT NULL REFERENCES pull_requests(id) ON DELETE CASCADE,
    state VARCHAR(20) NOT NULL,
    author_login VARCHAR(255),
    submitted_at TIMESTAMP WITH TIME ZONE,
    last_crawled_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Commits Table (Future Extension)
CREATE TABLE IF NOT EXISTS commits (
    sha VARCHAR(40) PRIMARY KEY,
    pull_request_id BIGINT REFERENCES pull_requests(id) ON DELETE CASCADE,
    message TEXT,
    author_name VARCHAR(255),
    author_email VARCHAR(255),
    committed_at TIMESTAMP WITH TIME ZONE,
    last_crawled_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- CI Checks Table (Future Extension)
CREATE TABLE IF NOT EXISTS ci_checks (
    id BIGINT PRIMARY KEY,
    commit_sha VARCHAR(40) NOT NULL,
    check_name VARCHAR(255) NOT NULL,
    status VARCHAR(50) NOT NULL,
    conclusion VARCHAR(50),
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    last_crawled_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for efficient queries
CREATE INDEX IF NOT EXISTS idx_repositories_owner ON repositories(owner_login);
CREATE INDEX IF NOT EXISTS idx_repositories_last_crawled ON repositories(last_crawled_at);
CREATE INDEX IF NOT EXISTS idx_repo_stars_repo_id ON repository_stars(repository_id);
CREATE INDEX IF NOT EXISTS idx_repo_stars_recorded ON repository_stars(recorded_at);
CREATE INDEX IF NOT EXISTS idx_metadata_type ON repository_metadata(metadata_type);
CREATE INDEX IF NOT EXISTS idx_metadata_recorded ON repository_metadata(recorded_at);
CREATE INDEX IF NOT EXISTS idx_issues_repo ON issues(repository_id);
CREATE INDEX IF NOT EXISTS idx_issues_updated ON issues(updated_at);
CREATE INDEX IF NOT EXISTS idx_prs_repo ON pull_requests(repository_id);
CREATE INDEX IF NOT EXISTS idx_prs_updated ON pull_requests(updated_at);
CREATE INDEX IF NOT EXISTS idx_comments_parent ON comments(parent_type, parent_id);
CREATE INDEX IF NOT EXISTS idx_commits_pr ON commits(pull_request_id);
CREATE INDEX IF NOT EXISTS idx_ci_checks_commit ON ci_checks(commit_sha);
