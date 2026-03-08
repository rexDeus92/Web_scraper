"""
Robust web scraper with BeautifulSoup and Playwright support.
Extracts product names, prices, and ratings from e-commerce websites.
"""

import csv
import logging
import re
import time
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Optional

import requests
from bs4 import BeautifulSoup
from tqdm import tqdm

from .config import config

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)


@dataclass
class Product:
    """Represents a scraped product."""
    name: str
    price: str
    rating: str
    url: str
    status: str = "success"


class ScraperError(Exception):
    """Custom exception for scraper errors."""
    pass


class WebScraper:
    """
    A robust web scraper supporting both BeautifulSoup and Playwright.
    
    Features:
    - Automatic retry on connection failures
    - Timeout handling
    - Progress tracking with tqdm
    - CSV export
    - JavaScript rendering support (via Playwright)
    """
    
    def __init__(self, use_playwright: bool = None):
        """
        Initialize the scraper.
        
        Args:
            use_playwright: Force Playwright usage. Defaults to config setting.
        """
        self.use_playwright = use_playwright if use_playwright is not None else config.use_playwright
        self.session = self._create_session()
        self.playwright_browser = None
        self.playwright_context = None
        
        if self.use_playwright:
            self._init_playwright()
    
    def _create_session(self) -> requests.Session:
        """Create a configured requests session."""
        session = requests.Session()
        session.headers.update({
            "User-Agent": config.user_agent,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
            "Accept-Encoding": "gzip, deflate, br",
            "Connection": "keep-alive",
        })
        return session
    
    def _init_playwright(self):
        """Initialize Playwright for JavaScript-heavy sites."""
        try:
            from playwright.sync_api import sync_playwright
            
            playwright = sync_playwright().start()
            self.playwright_browser = playwright.chromium.launch(headless=config.headless)
            self.playwright_context = self.playwright_browser.new_context(
                user_agent=config.user_agent
            )
            logger.info("Playwright initialized successfully")
        except ImportError:
            logger.warning("Playwright not installed. Falling back to BeautifulSoup.")
            self.use_playwright = False
        except Exception as e:
            logger.warning(f"Failed to initialize Playwright: {e}. Falling back to BeautifulSoup.")
            self.use_playwright = False
    
    def fetch_page(self, url: str) -> Optional[str]:
        """
        Fetch page content with retry logic and error handling.
        
        Args:
            url: The URL to fetch.
            
        Returns:
            Page HTML content or None if failed.
        """
        for attempt in range(config.max_retries):
            try:
                if self.use_playwright and self.playwright_context:
                    return self._fetch_with_playwright(url)
                else:
                    return self._fetch_with_requests(url)
                    
            except requests.exceptions.Timeout:
                logger.warning(f"Timeout fetching {url} (attempt {attempt + 1}/{config.max_retries})")
            except requests.exceptions.ConnectionError:
                logger.warning(f"Connection error fetching {url} (attempt {attempt + 1}/{config.max_retries})")
            except requests.exceptions.RequestException as e:
                logger.error(f"Request error fetching {url}: {e}")
                return None
            except Exception as e:
                logger.error(f"Unexpected error fetching {url}: {e}")
                return None
            
            if attempt < config.max_retries - 1:
                time.sleep(config.retry_delay * (attempt + 1))  # Exponential backoff
        
        logger.error(f"Failed to fetch {url} after {config.max_retries} attempts")
        return None
    
    def _fetch_with_requests(self, url: str) -> Optional[str]:
        """Fetch page using requests/BeautifulSoup."""
        response = self.session.get(url, timeout=config.request_timeout)
        response.raise_for_status()
        time.sleep(config.request_delay)
        return response.text
    
    def _fetch_with_playwright(self, url: str) -> Optional[str]:
        """Fetch page using Playwright (for JavaScript-rendered content)."""
        try:
            page = self.playwright_context.new_page()
            page.goto(url, timeout=config.request_timeout * 1000)
            page.wait_for_load_state("networkidle")
            content = page.content()
            page.close()
            time.sleep(config.request_delay)
            return content
        except Exception as e:
            raise requests.exceptions.RequestException(f"Playwright error: {e}")
    
    def extract_product_info(self, html: str, url: str) -> Product:
        """
        Extract product information from HTML content.
        
        Args:
            html: The HTML content to parse.
            url: The source URL for reference.
            
        Returns:
            Product dataclass with extracted information.
        """
        soup = BeautifulSoup(html, "lxml")
        
        # Extract product name
        name = self._extract_text(soup, config.product_name_selector)
        if not name:
            # Fallback: try common patterns
            name = self._extract_text(soup, "h1") or "Unknown Product"
        
        # Extract price
        price = self._extract_text(soup, config.price_selector)
        if not price:
            # Fallback: look for price patterns
            price = self._find_price_pattern(soup) or "N/A"
        
        # Extract rating
        rating = self._extract_rating(soup)
        
        # Clean extracted data
        name = self._clean_text(name)
        price = self._clean_text(price)
        rating = self._clean_text(rating) if rating else "N/A"
        
        return Product(
            name=name,
            price=price,
            rating=rating,
            url=url,
            status="success"
        )
    
    def _extract_text(self, soup: BeautifulSoup, selector: str) -> Optional[str]:
        """Extract text using CSS selector."""
        for sel in selector.split(","):
            element = soup.select_one(sel.strip())
            if element:
                return element.get_text(strip=True)
        return None
    
    def _find_price_pattern(self, soup: BeautifulSoup) -> Optional[str]:
        """Find price using regex patterns."""
        price_pattern = re.compile(r'\$?\d+(?:,\d{3})*(?:\.\d{2})?')
        
        # Search in common price containers
        for tag in soup.find_all(["span", "div", "p"]):
            text = tag.get_text(strip=True)
            if price_pattern.search(text):
                match = price_pattern.search(text)
                if match:
                    return match.group()
        return None
    
    def _extract_rating(self, soup: BeautifulSoup) -> Optional[str]:
        """Extract rating from various formats."""
        # Try data attribute
        for sel in config.rating_selector.split(","):
            element = soup.select_one(sel.strip())
            if element:
                # Check for data-rating attribute
                rating = element.get("data-rating")
                if rating:
                    return rating
                # Check for aria-label
                aria = element.get("aria-label")
                if aria:
                    match = re.search(r'(\d+(?:\.\d+)?)\s*(?:out of|/)', aria)
                    if match:
                        return match.group(1)
                # Check for class-based rating
                class_attr = element.get("class", [])
                for cls in class_attr:
                    match = re.search(r'rating[-_]?\s*(\d+(?:\.\d+)?)', cls)
                    if match:
                        return match.group(1)
                # Get text content
                text = element.get_text(strip=True)
                if text:
                    match = re.search(r'(\d+(?:\.\d+)?)', text)
                    if match:
                        return match.group(1)
        return None
    
    def _clean_text(self, text: str) -> str:
        """Clean and normalize extracted text."""
        if not text:
            return ""
        # Remove extra whitespace
        text = re.sub(r'\s+', ' ', text).strip()
        # Remove special characters that might cause CSV issues
        text = text.replace('\n', ' ').replace('\r', '')
        return text
    
    def load_urls(self, filepath: str) -> list:
        """
        Load URLs from a text file.
        
        Args:
            filepath: Path to the file containing URLs (one per line).
            
        Returns:
            List of URLs.
        """
        path = Path(filepath)
        if not path.exists():
            raise ScraperError(f"URLs file not found: {filepath}")
        
        with open(path, "r", encoding="utf-8") as f:
            urls = [line.strip() for line in f if line.strip() and not line.startswith("#")]
        
        if not urls:
            raise ScraperError("No URLs found in the file")
        
        logger.info(f"Loaded {len(urls)} URLs from {filepath}")
        return urls
    
    def scrape_urls(self, urls: list) -> list:
        """
        Scrape multiple URLs and extract product information.
        
        Args:
            urls: List of URLs to scrape.
            
        Returns:
            List of Product dataclasses.
        """
        products = []
        
        with tqdm(urls, desc="Scraping", unit="url") as pbar:
            for url in pbar:
                pbar.set_postfix_str(url[-50:] if len(url) > 50 else url)
                
                html = self.fetch_page(url)
                if html is None:
                    product = Product(
                        name="Failed",
                        price="N/A",
                        rating="N/A",
                        url=url,
                        status="failed"
                    )
                    products.append(product)
                    logger.error(f"Failed to scrape: {url}")
                    continue
                
                try:
                    product = self.extract_product_info(html, url)
                    products.append(product)
                    logger.info(f"Scraped: {product.name}")
                except Exception as e:
                    logger.error(f"Error extracting data from {url}: {e}")
                    product = Product(
                        name="Error",
                        price="N/A",
                        rating="N/A",
                        url=url,
                        status="error"
                    )
                    products.append(product)
        
        return products
    
    def save_to_csv(self, products: list, filepath: str):
        """
        Save scraped products to a CSV file.
        
        Args:
            products: List of Product dataclasses.
            filepath: Output CSV file path.
        """
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(path, "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["name", "price", "rating", "url", "status"])
            writer.writeheader()
            writer.writerows(asdict(p) for p in products)
        
        logger.info(f"Saved {len(products)} products to {filepath}")
    
    def close(self):
        """Clean up resources."""
        if self.playwright_browser:
            self.playwright_browser.close()
        self.session.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


def main():
    """Main entry point for the scraper."""
    import argparse
    
    parser = argparse.ArgumentParser(description="Web scraper for product data")
    parser.add_argument("--urls", "-u", default=config.urls_file, help="Path to URLs file")
    parser.add_argument("--output", "-o", default=config.output_file, help="Output CSV file")
    parser.add_argument("--playwright", action="store_true", help="Use Playwright for JS rendering")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose output")
    
    args = parser.parse_args()
    
    if args.verbose:
        logging.getLogger().setLevel(logging.DEBUG)
    
    try:
        with WebScraper(use_playwright=args.playwright) as scraper:
            urls = scraper.load_urls(args.urls)
            products = scraper.scrape_urls(urls)
            scraper.save_to_csv(products, args.output)
            
            # Summary
            success = sum(1 for p in products if p.status == "success")
            failed = sum(1 for p in products if p.status == "failed")
            errors = sum(1 for p in products if p.status == "error")
            
            print(f"\n{'='*50}")
            print(f"Scraping Complete!")
            print(f"{'='*50}")
            print(f"Total URLs:    {len(products)}")
            print(f"Successful:    {success}")
            print(f"Failed:        {failed}")
            print(f"Errors:        {errors}")
            print(f"Output file:   {args.output}")
            
    except ScraperError as e:
        logger.error(f"Scraper error: {e}")
        return 1
    except KeyboardInterrupt:
        logger.info("Scraping interrupted by user")
        return 1
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        return 1
    
    return 0


if __name__ == "__main__":
    exit(main())
