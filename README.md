# Web Scraper

A robust, production-ready web scraper for extracting product data (names, prices, ratings) from e-commerce websites. Built with Python, BeautifulSoup, and optional Playwright support for JavaScript-heavy sites.

## Features

- **Dual Engine Support**: Uses BeautifulSoup for static pages, Playwright for JavaScript-rendered content
- **Robust Error Handling**: Automatic retries, timeout handling, and connection error recovery
- **Progress Tracking**: Real-time progress bar with `tqdm`
- **Configurable**: Environment-based configuration for easy customization
- **Clean Output**: Exports data to well-formatted CSV files
- **Rate Limiting**: Built-in request delays to respect server resources
- **User-Agent Rotation**: Configurable headers to avoid blocking

## Project Structure

```
web_scraper/
├── src/
│   ├── __init__.py      # Package initialization
│   ├── scraper.py       # Main scraper logic
│   └── config.py        # Configuration management
├── data/
│   ├── urls.txt         # Your target URLs (one per line)
│   └── sample_urls.txt  # Example URLs for testing
├── output/
│   └── products.csv     # Scraped data output
├── .env                 # Environment configuration
├── .env.example         # Configuration template
├── requirements.txt     # Python dependencies
└── README.md           # This file
```

## Installation

### 1. Clone or navigate to the project directory

```bash
cd web_scraper
```

### 2. Create a virtual environment (recommended)

```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS/Linux
python3 -m venv .venv
source .venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Install Playwright browsers (optional, for JS-heavy sites)

```bash
playwright install
```

### 5. Configure environment

```bash
# Copy the example environment file
cp .env.example .env  # macOS/Linux
copy .env.example .env  # Windows
```

Edit `.env` to customize settings (see [Configuration](#configuration) below).

## Usage

### Basic Usage

1. Add your target URLs to `data/urls.txt` (one URL per line):

```
https://example.com/product1
https://example.com/product2
https://example.com/product3
```

2. Run the scraper:

```bash
python -m src.scraper
```

3. Find your scraped data in `output/products.csv`

### Command Line Options

```bash
# Specify custom URLs file and output
python -m src.scraper --urls data/my_urls.txt --output output/my_products.csv

# Use Playwright for JavaScript rendering
python -m src.scraper --playwright

# Verbose output
python -m src.scraper --verbose

# All options
python -m src.scraper -u data/urls.txt -o output/products.csv -v --playwright
```

### As a Python Module

```python
from src.scraper import WebScraper

# Using context manager (recommended)
with WebScraper() as scraper:
    urls = scraper.load_urls("data/urls.txt")
    products = scraper.scrape_urls(urls)
    scraper.save_to_csv(products, "output/products.csv")

# Manual usage
scraper = WebScraper(use_playwright=True)
try:
    urls = ["https://example.com/product1", "https://example.com/product2"]
    products = scraper.scrape_urls(urls)
    for product in products:
        print(f"{product.name}: {product.price} ({product.rating})")
finally:
    scraper.close()
```

## Configuration

Edit `.env` to customize scraper behavior:

| Variable | Default | Description |
|----------|---------|-------------|
| `REQUEST_TIMEOUT` | 30 | Timeout in seconds for each request |
| `MAX_RETRIES` | 3 | Number of retry attempts on failure |
| `RETRY_DELAY` | 2 | Delay between retries (seconds) |
| `USER_AGENT` | Chrome UA | Browser user-agent string |
| `USE_PLAYWRIGHT` | false | Enable Playwright for JS rendering |
| `HEADLESS` | true | Run Playwright in headless mode |
| `REQUEST_DELAY` | 1 | Delay between requests (rate limiting) |
| `URLS_FILE` | data/urls.txt | Default input URLs file |
| `OUTPUT_FILE` | output/products.csv | Default output CSV file |

### Custom Selectors

For different website structures, override CSS selectors:

```env
PRODUCT_NAME_SELECTOR=h1, .product-title, .product-name
PRICE_SELECTOR=.price, .product-price, [data-price]
RATING_SELECTOR=.rating, .stars, [data-rating]
```

## Output Format

The CSV output includes the following columns:

| Column | Description |
|--------|-------------|
| `name` | Product name |
| `price` | Product price |
| `rating` | Product rating (if available) |
| `url` | Source URL |
| `status` | success/failed/error |

Example:
```csv
name,price,rating,url,status
"A Light in the Attic","$50.00","4.5","https://...",success
"The Secret Garden","$25.99","4.2","https://...",success
```

## Error Handling

The scraper handles various error scenarios:

- **Connection timeouts**: Automatic retry with exponential backoff
- **Missing elements**: Graceful fallbacks and "N/A" values
- **JavaScript rendering**: Automatic switch to Playwright when needed
- **Rate limiting**: Built-in delays to avoid server blocks
- **Interrupted runs**: Clean shutdown on Ctrl+C

## Best Practices

1. **Respect robots.txt**: Always check `https://target-site.com/robots.txt`
2. **Rate limiting**: Use appropriate `REQUEST_DELAY` to avoid overloading servers
3. **User-Agent**: Use a legitimate browser user-agent string
4. **Terms of Service**: Ensure scraping complies with the target site's ToS
5. **Start small**: Test with a few URLs before scaling up

## Troubleshooting

### "No module named 'src'"
Make sure you're running from the project root directory.

### "Playwright browser not found"
Run `playwright install` to download browser binaries.

### "Connection timeout"
- Increase `REQUEST_TIMEOUT` in `.env`
- Check your internet connection
- The target site may be blocking automated requests

### "No data extracted"
- The site may require JavaScript (enable `USE_PLAYWRIGHT=true`)
- CSS selectors may not match (customize in `.env`)
- Check if the site has anti-bot protection

## Testing with Demo Sites

Test the scraper with these practice sites:

```bash
# Copy sample URLs
copy data\sample_urls.txt data\urls.txt

# Run scraper
python -m src.scraper
```

Recommended test sites:
- [Books to Scrape](http://books.toscrape.com/) - Practice e-commerce site
- [Scrape This Site](https://www.scrapethissite.com/) - Various practice pages

## License

MIT License - See LICENSE file for details.

## Contributing

Contributions welcome! Please feel free to submit issues and pull requests.
