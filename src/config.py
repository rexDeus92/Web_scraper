"""
Configuration module for the web scraper.
Loads settings from environment variables with sensible defaults.
"""

import os
from dataclasses import dataclass
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    """Scraper configuration settings."""
    
    # Request settings
    request_timeout: int = int(os.getenv("REQUEST_TIMEOUT", "30"))
    max_retries: int = int(os.getenv("MAX_RETRIES", "3"))
    retry_delay: float = float(os.getenv("RETRY_DELAY", "2"))
    
    # User-Agent
    user_agent: str = os.getenv(
        "USER_AGENT",
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    )
    
    # Playwright settings
    use_playwright: bool = os.getenv("USE_PLAYWRIGHT", "false").lower() == "true"
    headless: bool = os.getenv("HEADLESS", "true").lower() == "true"
    
    # Rate limiting
    request_delay: float = float(os.getenv("REQUEST_DELAY", "1"))
    
    # File paths
    urls_file: str = os.getenv("URLS_FILE", "data/urls.txt")
    output_file: str = os.getenv("OUTPUT_FILE", "output/products.csv")
    
    # Selectors (can be overridden via environment for different sites)
    product_name_selector: str = os.getenv("PRODUCT_NAME_SELECTOR", "h1, .product-title, .product-name")
    price_selector: str = os.getenv("PRICE_SELECTOR", ".price, .product-price, [data-price]")
    rating_selector: str = os.getenv("RATING_SELECTOR", ".rating, .stars, [data-rating]")


# Global config instance
config = Config()
