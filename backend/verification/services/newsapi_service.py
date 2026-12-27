import logging
import requests
from typing import Dict, List, Optional
from django.conf import settings
import re

logger = logging.getLogger(__name__)


class NewsAPIService:
    """
    Searches NewsAPI for related articles.
    NewsAPI covers 80,000+ news sources worldwide.

    How it works:
    1. Extract key phrases from the article
    2. Search NewsAPI for those phrases
    3. If found in trusted sources → real news signal
    4. If not found anywhere → suspicious signal
    5. Return related articles as evidence
    """

    BASE_URL = "https://newsapi.org/v2"

    # Trusted news domains
    # If article appears in these → strong real news signal
    TRUSTED_DOMAINS = {
        'bbc.com', 'bbc.co.uk', 'reuters.com', 'apnews.com',
        'theguardian.com', 'nytimes.com', 'washingtonpost.com',
        'thehindu.com', 'ndtv.com', 'timesofindia.indiatimes.com',
        'hindustantimes.com', 'indianexpress.com', 'theprint.in',
        'scroll.in', 'aljazeera.com', 'bloomberg.com', 'cnbc.com',
        'ft.com', 'economist.com', 'nature.com', 'science.org',
    }

    def __init__(self):
        self.api_key = settings.NEWSAPI_KEY

    def search(
        self,
        query: str,
        language: str = 'en',
        max_results: int = 5,
    ) -> Dict:
        """
        Searches NewsAPI for articles matching the query.

        Args:
            query:       Search terms (extracted from article)
            language:    Language code ('en', 'hi', etc.)
            max_results: Maximum articles to return

        Returns dict with:
            found:            True if related articles found
            trusted_count:    How many are from trusted sources
            articles:         List of related articles
            credibility_boost: Score adjustment based on findings
        """

        # Return empty result if no API key configured
        if not self.api_key:
            logger.warning("NewsAPI key not configured")
            return self._empty_result("NewsAPI key not configured")

        try:
            # Clean query - remove very short words
            clean_query = self._clean_query(query)

            if not clean_query:
                return self._empty_result("Query too short")

            # Call NewsAPI everything endpoint
            # 'everything' searches all articles (not just top headlines)
            response = requests.get(
                f"{self.BASE_URL}/everything",
                params={
                    'q':        clean_query,
                    'language': language,
                    'sortBy':   'relevancy',
                    'pageSize': max_results,
                    'apiKey':   self.api_key,
                },
                timeout=10  # Stop waiting after 10 seconds
            )

            # Check if request was successful
            if response.status_code == 401:
                return self._empty_result("Invalid NewsAPI key")

            if response.status_code == 429:
                return self._empty_result("NewsAPI rate limit reached")

            if response.status_code != 200:
                return self._empty_result(f"NewsAPI error: {response.status_code}")

            data = response.json()

            # No articles found
            if data.get('totalResults', 0) == 0:
                return {
                    'found':             False,
                    'total_results':     0,
                    'trusted_count':     0,
                    'articles':          [],
                    'credibility_boost': -10,
                    'signal':            'no_coverage',
                    'explanation': (
                        'No major news sources found covering this story. '
                        'Legitimate news is usually covered by multiple outlets.'
                    )
                }

            # Process found articles
            articles         = []
            trusted_count    = 0
            credibility_boost = 0

            for article in data.get('articles', []):
                source_name = article.get('source', {}).get('name', '')
                source_url  = article.get('url', '')
                domain      = self._extract_domain(source_url)

                is_trusted = domain in self.TRUSTED_DOMAINS

                if is_trusted:
                    trusted_count    += 1
                    credibility_boost += 15  # Trusted source = big boost

                articles.append({
                    'title':      article.get('title', ''),
                    'source':     source_name,
                    'url':        source_url,
                    'published':  article.get('publishedAt', ''),
                    'description':article.get('description', ''),
                    'is_trusted': is_trusted,
                })

            # Determine signal based on findings
            if trusted_count >= 3:
                signal      = 'highly_verified'
                credibility_boost = 30
            elif trusted_count >= 1:
                signal      = 'partially_verified'
                credibility_boost = 15
            elif len(articles) > 0:
                signal      = 'found_unchecked_sources'
                credibility_boost = 5
            else:
                signal      = 'not_found'
                credibility_boost = -10

            return {
                'found':             True,
                'total_results':     data.get('totalResults', 0),
                'trusted_count':     trusted_count,
                'articles':          articles[:5],
                'credibility_boost': credibility_boost,
                'signal':            signal,
                'explanation': (
                    f"Found {len(articles)} related articles, "
                    f"{trusted_count} from trusted sources."
                )
            }

        except requests.Timeout:
            return self._empty_result("NewsAPI request timed out")
        except requests.ConnectionError:
            return self._empty_result("Could not connect to NewsAPI")
        except Exception as e:
            logger.error(f"NewsAPI error: {e}")
            return self._empty_result(str(e))

    def _clean_query(self, query: str, max_words: int = 4) -> str:
        stop_words = {
            'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to',
            'for', 'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were',
            'this', 'that', 'it', 'its', 'have', 'has', 'had', 'will',
        }
        words = re.findall(r"[A-Za-z0-9']+", query)
        important = [w for w in words
                     if len(w) > 3 and w.lower() not in stop_words]
        # Names, places and organisations (capitalised) work best
        caps   = [w for w in important if w[0].isupper()]
        others = [w for w in important if w not in caps]
        return ' '.join((caps + others)[:max_words])

    def _extract_domain(self, url: str) -> str:
        """Extract domain from URL."""
        try:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            domain = parsed.netloc
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except:
            return ''

    def _empty_result(self, reason: str) -> Dict:
        """Returns empty result when API fails."""
        return {
            'found':             False,
            'total_results':     0,
            'trusted_count':     0,
            'articles':          [],
            'credibility_boost': 0,
            'signal':            'unavailable',
            'explanation':       reason,
        }