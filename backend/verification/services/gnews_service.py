import logging
import requests
from typing import Dict
from django.conf import settings
import re

logger = logging.getLogger(__name__)


class GNewsService:
    """
    Searches GNews API for related articles.
    GNews covers news from around the world
    including Indian regional news sources.
    """

    BASE_URL = "https://gnews.io/api/v4"

    def __init__(self):
        self.api_key = settings.GNEWS_API_KEY

    def search(
        self,
        query: str,
        language: str = 'en',
        max_results: int = 5,
    ) -> Dict:
        """
        Search GNews for related articles.
        Returns similar format to NewsAPIService.
        """

        if not self.api_key:
            logger.warning("GNews API key not configured")
            return self._empty_result("GNews key not configured")

        try:
            # Clean query to important words only
            clean_query = self._clean_query(query)

            if not clean_query:
                return self._empty_result("Query too short")

            response = requests.get(
                f"{self.BASE_URL}/search",
                params={
                    'q':        clean_query,
                    'lang':     language,
                    'max':      max_results,
                    'token':    self.api_key,
                    'sortby':   'relevance',
                },
                timeout=10
            )

            if response.status_code == 403:
                return self._empty_result("Invalid GNews API key")

            if response.status_code != 200:
                return self._empty_result(f"GNews error: {response.status_code}")

            data = response.json()
            articles_data = data.get('articles', [])

            if not articles_data:
                return {
                    'found':             False,
                    'total_results':     0,
                    'articles':          [],
                    'credibility_boost': -5,
                    'signal':            'not_found',
                    'explanation':       'Story not found in GNews database',
                }

            articles = []
            for article in articles_data:
                articles.append({
                    'title':       article.get('title', ''),
                    'source':      article.get('source', {}).get('name', ''),
                    'url':         article.get('url', ''),
                    'published':   article.get('publishedAt', ''),
                    'description': article.get('description', ''),
                    'image':       article.get('image', ''),
                })

            credibility_boost = min(len(articles) * 5, 20)

            return {
                'found':             True,
                'total_results':     data.get('totalArticles', len(articles)),
                'articles':          articles,
                'credibility_boost': credibility_boost,
                'signal':            'found',
                'explanation': (
                    f"Found {len(articles)} related articles on GNews."
                )
            }

        except requests.Timeout:
            return self._empty_result("GNews request timed out")
        except Exception as e:
            logger.error(f"GNews error: {e}")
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

    def _empty_result(self, reason: str) -> Dict:
        return {
            'found':             False,
            'total_results':     0,
            'articles':          [],
            'credibility_boost': 0,
            'signal':            'unavailable',
            'explanation':       reason,
        }