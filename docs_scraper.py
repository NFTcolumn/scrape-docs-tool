#!/usr/bin/env python3
"""
Documentation scraper that creates a vector database for chat applications.
Usage: python docs_scraper.py <base_url> [output_dir]
"""

import os
import sys
import json
import hashlib
import asyncio
import aiohttp
from urllib.parse import urljoin, urlparse, urljoin
from pathlib import Path
from bs4 import BeautifulSoup, NavigableString
import sqlite3
import numpy as np
from sentence_transformers import SentenceTransformer
import argparse
from typing import List, Dict, Set, Tuple
import re
from dataclasses import dataclass

@dataclass
class DocPage:
    url: str
    title: str
    content: str
    html: str
    hash: str

class DocsScraper:
    def __init__(self, base_url: str, output_dir: str = "docs_vectordb"):
        self.base_url = base_url.rstrip('/')
        self.domain = urlparse(base_url).netloc
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        self.visited_urls: Set[str] = set()
        self.pages: List[DocPage] = []
        self.model = SentenceTransformer('all-MiniLM-L6-v2')
        
        # Initialize database
        self.db_path = self.output_dir / "docs.db"
        self._init_database()
    
    def _init_database(self):
        """Initialize SQLite database for vector storage."""
        conn = sqlite3.connect(self.db_path)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS documents (
                id INTEGER PRIMARY KEY,
                url TEXT UNIQUE,
                title TEXT,
                content TEXT,
                html TEXT,
                hash TEXT,
                embedding BLOB
            )
        """)
        conn.commit()
        conn.close()
    
    def _clean_text(self, soup: BeautifulSoup) -> str:
        """Extract and clean text content from HTML."""
        # Remove script and style elements
        for script in soup(["script", "style", "nav", "header", "footer"]):
            script.decompose()
        
        # Get text content
        text = soup.get_text()
        
        # Clean up whitespace
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return text
    
    def _extract_title(self, soup: BeautifulSoup) -> str:
        """Extract page title."""
        title_tag = soup.find('title')
        if title_tag:
            return title_tag.get_text().strip()
        
        h1_tag = soup.find('h1')
        if h1_tag:
            return h1_tag.get_text().strip()
        
        return "Untitled"
    
    def _get_links(self, soup: BeautifulSoup, current_url: str) -> List[str]:
        """Extract all internal links from the page."""
        links = []
        for link in soup.find_all('a', href=True):
            href = link['href']
            
            # Convert relative URLs to absolute
            absolute_url = urljoin(current_url, href)
            parsed = urlparse(absolute_url)
            
            # Only include links from the same domain
            if parsed.netloc == self.domain and parsed.fragment == '':
                # Remove query parameters for cleaner URLs
                clean_url = f"{parsed.scheme}://{parsed.netloc}{parsed.path}"
                if clean_url.endswith('/'):
                    clean_url = clean_url.rstrip('/')
                links.append(clean_url)
        
        return list(set(links))  # Remove duplicates
    
    async def _fetch_page(self, session: aiohttp.ClientSession, url: str) -> Tuple[str, str]:
        """Fetch a single page and return URL and HTML content."""
        try:
            async with session.get(url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                if response.status == 200:
                    html = await response.text()
                    return url, html
                else:
                    print(f"Failed to fetch {url}: HTTP {response.status}")
                    return url, ""
        except Exception as e:
            print(f"Error fetching {url}: {e}")
            return url, ""
    
    async def scrape_docs(self):
        """Main scraping function."""
        print(f"Starting to scrape documentation from {self.base_url}")
        
        to_visit = [self.base_url]
        
        async with aiohttp.ClientSession() as session:
            while to_visit:
                # Batch requests for better performance
                current_batch = to_visit[:10]  # Process 10 URLs at a time
                to_visit = to_visit[10:]
                
                # Fetch pages concurrently
                tasks = [self._fetch_page(session, url) for url in current_batch if url not in self.visited_urls]
                results = await asyncio.gather(*tasks)
                
                new_links = []
                
                for url, html in results:
                    if not html or url in self.visited_urls:
                        continue
                    
                    self.visited_urls.add(url)
                    print(f"Processing: {url}")
                    
                    # Parse HTML
                    soup = BeautifulSoup(html, 'html.parser')
                    
                    # Extract content
                    title = self._extract_title(soup)
                    content = self._clean_text(soup)
                    
                    if len(content.strip()) < 100:  # Skip pages with minimal content
                        continue
                    
                    # Create page object
                    page_hash = hashlib.md5(content.encode()).hexdigest()
                    page = DocPage(
                        url=url,
                        title=title,
                        content=content,
                        html=html,
                        hash=page_hash
                    )
                    
                    self.pages.append(page)
                    
                    # Find new links to visit
                    links = self._get_links(soup, url)
                    new_links.extend([link for link in links if link not in self.visited_urls])
                
                # Add new unique links to visit queue
                to_visit.extend(list(set(new_links)))
                
                print(f"Processed batch. Total pages: {len(self.pages)}, Remaining: {len(to_visit)}")
    
    def create_vector_database(self):
        """Create embeddings and store in vector database."""
        print("Creating vector database...")
        
        conn = sqlite3.connect(self.db_path)
        
        for i, page in enumerate(self.pages):
            print(f"Processing embeddings {i+1}/{len(self.pages)}: {page.title}")
            
            # Check if page already exists (by hash)
            cursor = conn.execute("SELECT id FROM documents WHERE hash = ?", (page.hash,))
            if cursor.fetchone():
                print(f"Skipping duplicate: {page.url}")
                continue
            
            # Create embedding
            embedding = self.model.encode(page.content)
            embedding_blob = embedding.astype(np.float32).tobytes()
            
            # Store in database
            conn.execute("""
                INSERT OR REPLACE INTO documents 
                (url, title, content, html, hash, embedding) 
                VALUES (?, ?, ?, ?, ?, ?)
            """, (page.url, page.title, page.content, page.html, page.hash, embedding_blob))
        
        conn.commit()
        conn.close()
        
        # Save metadata
        metadata = {
            "base_url": self.base_url,
            "total_pages": len(self.pages),
            "model_name": "all-MiniLM-L6-v2",
            "embedding_dimension": 384
        }
        
        with open(self.output_dir / "metadata.json", "w") as f:
            json.dump(metadata, f, indent=2)
        
        print(f"Vector database created successfully!")
        print(f"Total pages: {len(self.pages)}")
        print(f"Database location: {self.db_path}")

def main():
    parser = argparse.ArgumentParser(description="Scrape documentation and create vector database")
    parser.add_argument("base_url", help="Base URL of the documentation site")
    parser.add_argument("--output", "-o", default="docs_vectordb", help="Output directory")
    
    args = parser.parse_args()
    
    scraper = DocsScraper(args.base_url, args.output)
    
    # Run scraping
    asyncio.run(scraper.scrape_docs())
    
    # Create vector database
    scraper.create_vector_database()
    
    print(f"\nScraping complete! Vector database saved to: {scraper.output_dir}")
    print("You can now use this database with any chat application that supports vector search.")

if __name__ == "__main__":
    main()