import logging
import requests
from typing import Optional
from dataclasses import dataclass
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


@dataclass
class ScrapedArticle:
    """
    Result of scraping a news article URL.
    Contains everything we extracted from the page.
    """
    title:       str
    text:        str
    source:      str   # Domain name like 'bbc.com'
    author:      str
    description: str
    image_url:   str
    url:         str
    success:     bool  # True if scraping worked
    error:       str   # Error message if failed


class ArticleScraper:
    """
    Extracts article content from news URLs.

    Tries multiple methods in order:
    1. newspaper4k  → Best for news articles
    2. trafilatura  → Good backup option
    3. requests + BeautifulSoup → Basic fallback

    Why multiple methods?
    Some websites block newspaper4k but not trafilatura.
    Having fallbacks means more URLs work successfully.
    """

    def __init__(self):
        # Request headers - pretend to be a real browser
        # Without this, many websites block scraping
        self.headers = {
            'User-Agent': (
                'Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
                'AppleWebKit/537.36 (KHTML, like Gecko) '
                'Chrome/120.0.0.0 Safari/537.36'
            ),
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
        }
        # Timeout: stop waiting after 15 seconds
        self.timeout = 15

    def scrape(self, url: str) -> ScrapedArticle:
        """
        Main scraping function.
        Tries each method until one works.
        """
        # Step 1: Validate URL
        if not self._is_valid_url(url):
            return ScrapedArticle(
                title='', text='', source='', author='',
                description='', image_url='', url=url,
                success=False, error='Invalid URL format'
            )

        # Extract domain name (bbc.com, cnn.com etc.)
        source = self._get_domain(url)

        # Step 2: Try newspaper4k first (best method)
        result = self._scrape_with_newspaper(url, source)
        if result.success and len(result.text) > 100:
            logger.info(f"Scraped with newspaper4k: {url}")
            return result

        # Step 3: Try trafilatura (backup)
        result = self._scrape_with_trafilatura(url, source)
        if result.success and len(result.text) > 100:
            logger.info(f"Scraped with trafilatura: {url}")
            return result

        # Step 4: Basic requests fallback
        result = self._scrape_basic(url, source)
        if result.success:
            logger.info(f"Scraped with basic method: {url}")
            return result

        # All methods failed
        logger.warning(f"All scraping methods failed for: {url}")
        return ScrapedArticle(
            title='', text='', source=source, author='',
            description='', image_url='', url=url,
            success=False,
            error='Could not extract content from this URL'
        )

    def _scrape_with_newspaper(self, url: str, source: str) -> ScrapedArticle:
        """Uses newspaper4k to extract article."""
        try:
            import newspaper
            article = newspaper.Article(url)
            article.download()
            article.parse()

            # Need at least some text
            if not article.text:
                return ScrapedArticle(
                    title='', text='', source=source, author='',
                    description='', image_url='', url=url,
                    success=False, error='No text extracted'
                )

            return ScrapedArticle(
                title=article.title or '',
                text=article.text,
                source=source,
                author=', '.join(article.authors) if article.authors else '',
                description=article.meta_description or '',
                image_url=str(article.top_image) if article.top_image else '',
                url=url,
                success=True,
                error=''
            )

        except Exception as e:
            logger.debug(f"newspaper4k failed for {url}: {e}")
            return ScrapedArticle(
                title='', text='', source=source, author='',
                description='', image_url='', url=url,
                success=False, error=str(e)
            )

    def _scrape_with_trafilatura(self, url: str, source: str) -> ScrapedArticle:
        """Uses trafilatura to extract article text."""
        try:
            import trafilatura
            from trafilatura.settings import use_config

            # Download page
            response = requests.get(
                url, headers=self.headers, timeout=self.timeout
            )
            response.raise_for_status()

            # Extract main content
            text = trafilatura.extract(
                response.text,
                include_comments=False,
                include_tables=False,
                no_fallback=False,
            )

            if not text:
                return ScrapedArticle(
                    title='', text='', source=source, author='',
                    description='', image_url='', url=url,
                    success=False, error='trafilatura extracted no text'
                )

            # Try to get title from HTML
            title = self._extract_title_from_html(response.text)

            return ScrapedArticle(
                title=title,
                text=text,
                source=source,
                author='',
                description='',
                image_url='',
                url=url,
                success=True,
                error=''
            )

        except Exception as e:
            logger.debug(f"trafilatura failed for {url}: {e}")
            return ScrapedArticle(
                title='', text='', source=source, author='',
                description='', image_url='', url=url,
                success=False, error=str(e)
            )

    def _scrape_basic(self, url: str, source: str) -> ScrapedArticle:
        """
        Basic fallback using BeautifulSoup.
        Works on simple websites.
        """
        try:
            from bs4 import BeautifulSoup

            response = requests.get(
                url, headers=self.headers, timeout=self.timeout
            )
            response.raise_for_status()

            soup = BeautifulSoup(response.text, 'html.parser')

            # Remove script and style tags
            for tag in soup(['script', 'style', 'nav', 'footer', 'header']):
                tag.decompose()

            # Get title
            title = ''
            if soup.title:
                title = soup.title.string or ''
            elif soup.find('h1'):
                title = soup.find('h1').get_text()

            # Get main text - try article tag first, then body
            article_tag = soup.find('article')
            if article_tag:
                text = article_tag.get_text(separator=' ', strip=True)
            else:
                # Get all paragraphs
                paragraphs = soup.find_all('p')
                text = ' '.join(p.get_text() for p in paragraphs)

            if not text or len(text) < 50:
                return ScrapedArticle(
                    title='', text='', source=source, author='',
                    description='', image_url='', url=url,
                    success=False, error='Not enough text found'
                )

            return ScrapedArticle(
                title=title.strip(),
                text=text.strip(),
                source=source,
                author='',
                description='',
                image_url='',
                url=url,
                success=True,
                error=''
            )

        except Exception as e:
            logger.debug(f"Basic scraping failed for {url}: {e}")
            return ScrapedArticle(
                title='', text='', source=source, author='',
                description='', image_url='', url=url,
                success=False, error=str(e)
            )

    def _extract_title_from_html(self, html: str) -> str:
        """Extract page title from HTML."""
        try:
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(html, 'html.parser')

            # Try og:title meta tag first (more accurate)
            og_title = soup.find('meta', property='og:title')
            if og_title and og_title.get('content'):
                return og_title['content']

            # Fall back to <title> tag
            if soup.title:
                return soup.title.string or ''

            return ''
        except:
            return ''

    def _is_valid_url(self, url: str) -> bool:
        """Check if URL is valid."""
        try:
            result = urlparse(url)
            return all([result.scheme in ('http', 'https'), result.netloc])
        except:
            return False

    def _get_domain(self, url: str) -> str:
        """
        Extract domain from URL.
        'https://www.bbc.com/news/article' → 'bbc.com'
        """
        try:
            parsed = urlparse(url)
            domain = parsed.netloc
            # Remove 'www.' prefix
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except:
            return ''


class SocialMediaScraper:
    """
    Detects and extracts content from social media URLs.

    Supported:
    - Twitter/X (twitter.com, x.com)
    - Facebook (facebook.com)
    - Instagram (instagram.com)
    - YouTube (youtube.com)
    - WhatsApp forwarded messages (just text, no URL)
    """

    SOCIAL_DOMAINS = {
        'twitter.com':   'twitter',
        'x.com':         'twitter',
        'facebook.com':  'facebook',
        'fb.com':        'facebook',
        'instagram.com': 'instagram',
        'youtube.com':   'youtube',
        'youtu.be':      'youtube',
        'reddit.com':    'reddit',
        'linkedin.com':  'linkedin',
    }

    def detect_platform(self, url: str) -> Optional[str]:
        """Detect which social media platform a URL is from."""
        try:
            from urllib.parse import urlparse
            domain = urlparse(url).netloc.lower()
            if domain.startswith('www.'):
                domain = domain[4:]
            return self.SOCIAL_DOMAINS.get(domain)
        except:
            return None

    def extract_tweet_text(self, url: str) -> Optional[str]:
        """
        Extracts tweet text from Twitter/X URL.
        Uses nitter (Twitter's open-source frontend) as proxy.
        """
        try:
            import requests
            from bs4 import BeautifulSoup

            # Convert twitter.com to nitter.net
            nitter_url = url.replace('twitter.com', 'nitter.net')
            nitter_url = nitter_url.replace('x.com', 'nitter.net')

            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            resp = requests.get(nitter_url, headers=headers, timeout=10)

            if resp.status_code != 200:
                return None

            soup = BeautifulSoup(resp.text, 'html.parser')

            # Find tweet content
            tweet_div = soup.find('div', class_='tweet-content')
            if tweet_div:
                return tweet_div.get_text(strip=True)

            return None

        except Exception as e:
            logger.debug(f"Tweet extraction failed: {e}")
            return None

    def get_input_type(self, url: str) -> str:
        """Returns input type for detection model."""
        platform = self.detect_platform(url)
        if platform in ['twitter']:
            return 'social'
        elif platform in ['facebook', 'instagram']:
            return 'social'
        return 'url'