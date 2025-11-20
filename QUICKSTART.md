# Quick Start Guide

## For Windows Users

### Step 1: Run the setup script
```powershell
# Run in PowerShell
.\setup.ps1
```

If you get an execution policy error, run:
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
.\setup.ps1
```

### Step 2: Configure your GitHub token
1. Go to https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Give it a name like "GitHub Crawler"
4. Select scope: `public_repo`
5. Click "Generate token"
6. Copy the token
7. Open `.env` file and replace `your_github_token_here` with your actual token

### Step 3: Setup PostgreSQL Database

Option A - Local PostgreSQL:
```powershell
# Start PostgreSQL service (if installed)
# Create database
psql -U postgres -c "CREATE DATABASE github_crawler;"

# Run setup script
python setup_postgres.py
```

Option B - Docker (Recommended):
```powershell
# Pull and run PostgreSQL container
docker run -d --name github-crawler-db -p 5432:5432 -e POSTGRES_PASSWORD=postgres postgres:15

# Wait a few seconds for DB to start, then run setup
python setup_postgres.py
```

### Step 4: Run the crawler
```powershell
# Test with smaller dataset first (optional)
$env:MAX_REPOS=1000
python crawl_stars.py

# Or run with full 100k repos
python crawl_stars.py
```

### Step 5: Export and view results
```powershell
python export_data.py

# View summary
cat output/summary.txt

# View data files
dir output/
```

---

## For Linux/Mac Users

### Step 1: Run the setup script
```bash
# Make script executable
chmod +x setup.sh

# Run setup
./setup.sh
```

### Step 2: Configure your GitHub token
1. Go to https://github.com/settings/tokens
2. Click "Generate new token (classic)"
3. Give it a name like "GitHub Crawler"
4. Select scope: `public_repo`
5. Click "Generate token"
6. Copy the token
7. Edit `.env` file: `nano .env` or `vim .env`
8. Replace `your_github_token_here` with your actual token

### Step 3: Setup PostgreSQL Database

Option A - Local PostgreSQL:
```bash
# Ubuntu/Debian
sudo systemctl start postgresql
sudo -u postgres psql -c "CREATE DATABASE github_crawler;"

# macOS
brew services start postgresql
psql postgres -c "CREATE DATABASE github_crawler;"

# Run setup script
python setup_postgres.py
```

Option B - Docker (Recommended):
```bash
# Pull and run PostgreSQL container
docker run -d --name github-crawler-db -p 5432:5432 \
  -e POSTGRES_PASSWORD=postgres postgres:15

# Wait a few seconds for DB to start, then run setup
python setup_postgres.py
```

### Step 4: Activate virtual environment (if not already active)
```bash
source venv/bin/activate
```

### Step 5: Run the crawler
```bash
# Test with smaller dataset first (optional)
export MAX_REPOS=1000
python crawl_stars.py

# Or run with full 100k repos
python crawl_stars.py
```

### Step 6: Export and view results
```bash
python export_data.py

# View summary
cat output/summary.txt

# View data files
ls -lh output/
```

---

## Troubleshooting

### "GITHUB_TOKEN environment variable not set"
- Make sure you created `.env` file from `.env.example`
- Add your GitHub token to the `.env` file
- Token should be on the line: `GITHUB_TOKEN=your_actual_token_here`

### "Connection refused" database error
- Make sure PostgreSQL is running
- Check database credentials in `.env` file match your PostgreSQL setup
- For Docker: wait 10-15 seconds after starting container

### "Rate limit exceeded"
- The script will automatically wait and retry
- Consider using multiple GitHub tokens (requires code modification)
- Default token allows 5000 API points per hour

### "Module not found" errors
- Make sure virtual environment is activated
- Run: `pip install -r requirements.txt` again

### PowerShell execution policy error
```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

---

## Testing the Setup

### Quick test with 100 repos
```bash
# Windows (PowerShell)
$env:MAX_REPOS=100
python crawl_stars.py

# Linux/Mac
export MAX_REPOS=100
python crawl_stars.py
```

### Verify database
```bash
# Connect to database
psql -U postgres -d github_crawler

# Run queries
SELECT COUNT(*) FROM repositories;
SELECT COUNT(*) FROM repository_stars;
SELECT name_with_owner, star_count FROM repository_stars rs 
JOIN repositories r ON rs.repository_id = r.id 
ORDER BY star_count DESC LIMIT 5;

# Exit
\q
```

---

## Running on GitHub Actions

1. Push your code to GitHub
2. Go to repository Settings → Secrets and variables → Actions
3. The workflow uses the default `GITHUB_TOKEN` automatically
4. Workflow will run automatically on push, or trigger manually from Actions tab
5. Download artifacts from the workflow run

---

## Next Steps

- Check `README.md` for detailed architecture information
- Read `SCALING.md` for scaling to 500M repositories
- Modify `MAX_REPOS` in `.env` to control crawl size
- Set up scheduled runs in GitHub Actions (already configured for daily at midnight UTC)

---

## Docker Compose (Alternative Setup)

Create `docker-compose.yml`:
```yaml
version: '3.8'
services:
  postgres:
    image: postgres:15
    environment:
      POSTGRES_DB: github_crawler
      POSTGRES_USER: postgres
      POSTGRES_PASSWORD: postgres
    ports:
      - "5432:5432"
    volumes:
      - postgres_data:/var/lib/postgresql/data

volumes:
  postgres_data:
```

Then run:
```bash
docker-compose up -d
python setup_postgres.py
python crawl_stars.py
```
