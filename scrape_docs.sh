#!/bin/bash

# Documentation scraper alias script
# Usage: scrape_docs <url> [output_dir]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SCRAPER_SCRIPT="$SCRIPT_DIR/docs_scraper.py"
QUERY_SCRIPT="$SCRIPT_DIR/query_docs.py"
REQUIREMENTS_FILE="$SCRIPT_DIR/requirements.txt"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

print_help() {
    echo -e "${BLUE}Documentation Scraper & Vector Database Tool${NC}"
    echo ""
    echo "Usage:"
    echo "  scrape_docs <url> [output_dir]           - Scrape docs and create vector DB"
    echo "  scrape_docs query \"<question>\" [db_path] - Query existing vector DB"
    echo "  scrape_docs install                      - Install required Python packages"
    echo "  scrape_docs help                         - Show this help message"
    echo ""
    echo "Examples:"
    echo "  scrape_docs https://dev.jup.ag/docs/"
    echo "  scrape_docs https://docs.python.org/3/ python_docs"
    echo "  scrape_docs query \"How do I swap tokens?\" python_docs/docs.db"
    echo ""
}

check_python() {
    if ! command -v python3 &> /dev/null; then
        echo -e "${RED}Error: python3 is required but not installed.${NC}"
        exit 1
    fi
}

install_requirements() {
    echo -e "${YELLOW}Installing Python requirements with uv...${NC}"
    
    # Check if uv is installed
    if ! command -v uv &> /dev/null; then
        echo -e "${RED}Error: uv is required but not installed.${NC}"
        echo "Install uv with: curl -LsSf https://astral.sh/uv/install.sh | sh"
        exit 1
    fi
    
    if [[ ! -f "$REQUIREMENTS_FILE" ]]; then
        echo -e "${RED}Error: requirements.txt not found at $REQUIREMENTS_FILE${NC}"
        exit 1
    fi
    
    # Create virtual environment if it doesn't exist
    if [[ ! -d "$SCRIPT_DIR/.venv" ]]; then
        echo -e "${BLUE}Creating virtual environment...${NC}"
        cd "$SCRIPT_DIR" && uv venv
    fi
    
    # Install requirements in venv
    cd "$SCRIPT_DIR" && uv pip install -r "$REQUIREMENTS_FILE"
    echo -e "${GREEN}Requirements installed successfully in virtual environment!${NC}"
}

scrape_docs() {
    local url="$1"
    local output_dir="${2:-docs_vectordb}"
    
    if [[ -z "$url" ]]; then
        echo -e "${RED}Error: URL is required${NC}"
        print_help
        exit 1
    fi
    
    # Check if virtual environment exists
    if [[ ! -d "$SCRIPT_DIR/.venv" ]]; then
        echo -e "${RED}Error: Virtual environment not found. Run 'scrape_docs install' first.${NC}"
        exit 1
    fi
    
    echo -e "${YELLOW}Starting documentation scraping for: $url${NC}"
    echo -e "${BLUE}Output directory: $output_dir${NC}"
    
    # Check if scraper script exists
    if [[ ! -f "$SCRAPER_SCRIPT" ]]; then
        echo -e "${RED}Error: Scraper script not found at $SCRAPER_SCRIPT${NC}"
        exit 1
    fi
    
    # Run the scraper with virtual environment
    cd "$SCRIPT_DIR" && uv run python "$SCRAPER_SCRIPT" "$url" --output "$output_dir"
    
    if [[ $? -eq 0 ]]; then
        echo -e "${GREEN}✅ Scraping completed successfully!${NC}"
        echo -e "${BLUE}Vector database created at: $output_dir/docs.db${NC}"
        echo ""
        echo -e "${YELLOW}To query the database:${NC}"
        echo "scrape_docs query \"your question\" \"$output_dir/docs.db\""
    else
        echo -e "${RED}❌ Scraping failed. Check the output above for errors.${NC}"
        exit 1
    fi
}

query_docs() {
    local query="$1"
    local db_path="${2:-docs_vectordb/docs.db}"
    
    if [[ -z "$query" ]]; then
        echo -e "${RED}Error: Query is required${NC}"
        echo "Usage: scrape_docs query \"your question\" [db_path]"
        exit 1
    fi
    
    # Check if virtual environment exists
    if [[ ! -d "$SCRIPT_DIR/.venv" ]]; then
        echo -e "${RED}Error: Virtual environment not found. Run 'scrape_docs install' first.${NC}"
        exit 1
    fi
    
    # Check if query script exists
    if [[ ! -f "$QUERY_SCRIPT" ]]; then
        echo -e "${RED}Error: Query script not found at $QUERY_SCRIPT${NC}"
        exit 1
    fi
    
    # Check if database exists
    if [[ ! -f "$db_path" ]]; then
        echo -e "${RED}Error: Database not found at $db_path${NC}"
        echo "Have you run the scraper yet?"
        exit 1
    fi
    
    echo -e "${BLUE}Querying database: $db_path${NC}"
    cd "$SCRIPT_DIR" && uv run python "$QUERY_SCRIPT" "$query" --db-path "$db_path"
}

# Main script logic
case "${1:-}" in
    "help"|"-h"|"--help")
        print_help
        ;;
    "install")
        install_requirements
        ;;
    "query")
        check_python
        query_docs "$2" "$3"
        ;;
    "")
        echo -e "${RED}Error: No arguments provided${NC}"
        print_help
        exit 1
        ;;
    *)
        check_python
        scrape_docs "$1" "$2"
        ;;
esac