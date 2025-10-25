# Documentation Scraper & Vector Database Tool

A powerful tool for scraping documentation websites and creating searchable vector databases for AI chat applications.

## Features

- **Asynchronous scraping** for fast documentation crawling
- **Vector database creation** using sentence transformers
- **Semantic search** capability with similarity scoring  
- **Batch processing** with configurable output directories
- **Virtual environment management** with uv integration
- **Clean CLI interface** with helpful error messages

## Installation

### Prerequisites
- Python 3.8+
- [uv package manager](https://astral.sh/uv/) (recommended)

### Setup
```bash
git clone <repository-url>
cd scrape-docs-tool
chmod +x scrape_docs.sh
./scrape_docs.sh install
```

## Usage

### Scraping Documentation
```bash
# Basic usage
./scrape_docs.sh https://docs.example.com

# Custom output directory
./scrape_docs.sh https://docs.python.org/3/ python_docs

# Get help
./scrape_docs.sh help
```

### Querying the Database
```bash
# Query default database
./scrape_docs.sh query "How do I install packages?"

# Query specific database
./scrape_docs.sh query "API authentication" python_docs/docs.db
```

### Direct Python Usage
```bash
# Scraping
uv run python docs_scraper.py https://docs.example.com --output my_docs

# Querying
uv run python query_docs.py "your question" --db-path my_docs/docs.db --top-k 3
```

## How It Works

1. **Crawling**: Starts from base URL and recursively follows internal links
2. **Content Extraction**: Cleans HTML and extracts meaningful text content
3. **Embedding Generation**: Uses `all-MiniLM-L6-v2` model to create vector embeddings
4. **Database Storage**: Stores content and embeddings in SQLite database
5. **Semantic Search**: Enables similarity-based document retrieval

## Output Structure

```
docs_vectordb/
├── docs.db          # SQLite database with vectors
└── metadata.json    # Scraping metadata
```

## Configuration

The tool automatically:
- Creates virtual environments
- Handles duplicate detection via content hashing
- Manages concurrent requests (10 per batch)
- Filters out minimal content pages (<100 chars)

## Examples

### Scraping API Documentation
```bash
./scrape_docs.sh https://dev.jup.ag/docs/ jupiter_docs
./scrape_docs.sh query "How to swap tokens?" jupiter_docs/docs.db
```

### Scraping Python Docs
```bash
./scrape_docs.sh https://docs.python.org/3/ python_docs
./scrape_docs.sh query "list comprehensions" python_docs/docs.db
```

## Troubleshooting

### Common Issues
- **uv not found**: Install uv with `curl -LsSf https://astral.sh/uv/install.sh | sh`
- **Permission denied**: Make script executable with `chmod +x scrape_docs.sh`
- **Network errors**: Check URL accessibility and try again

### Debugging
- Check virtual environment: `ls .venv/`
- Verify database: `sqlite3 docs_vectordb/docs.db ".tables"`
- Monitor scraping: Watch console output for progress

## Technical Details

- **Embedding Model**: sentence-transformers/all-MiniLM-L6-v2 (384 dimensions)
- **Database**: SQLite with BLOB storage for vectors
- **Async Framework**: aiohttp for concurrent HTTP requests
- **HTML Parsing**: BeautifulSoup4 with lxml parser

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Test thoroughly
5. Submit a pull request

## License

MIT License - see LICENSE file for details