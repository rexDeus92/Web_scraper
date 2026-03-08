"""
Web Scraper Package

A robust web scraper for extracting product data from e-commerce websites.
"""

from .scraper import WebScraper, Product, main
from .config import config, Config

__version__ = "1.0.0"
__all__ = ["WebScraper", "Product", "config", "Config", "main"]
