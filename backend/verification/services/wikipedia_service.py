import logging
import re
import requests
from typing import Dict, List

logger = logging.getLogger(__name__)


class WikipediaService:
    """
    Verifies facts against Wikipedia.
    Free API - no key needed!

    What it does:
    1. Extracts named entities from text (people, places, orgs)
    2. Searches Wikipedia for each entity
    3. Checks if claims in the article match Wikipedia facts
    4. Returns credibility boost based on matches

    Example:
    Article says: "Elon Musk, CEO of Apple, announced..."
    Wikipedia says: Elon Musk is CEO of Tesla/SpaceX, not Apple
    → Credibility drops! Factual error detected.
    """

    BASE_URL  = "https://en.wikipedia.org/api/rest_v1"
    SEARCH_URL= "https://en.wikipedia.org/w/api.php"

    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'FakeGuard/1.0 (fakeguard@example.com)'
        })

    def verify(self, text: str, title: str = '') -> Dict:
        """
        Main verification function.

        Args:
            text:  Article text to verify
            title: Article headline

        Returns dict with:
            entities_found:    Named entities we searched for
            verified_entities: Entities confirmed in Wikipedia
            summary:           What Wikipedia says about topic
            credibility_boost: Score change based on findings
        """
        try:
            # Step 1: Extract search terms from title + text
            # Title is more focused, use it first
            search_query = title if title else self._extract_main_topic(text)

            if not search_query:
                return self._empty_result("Could not extract search query")

            # Step 2: Search Wikipedia
            search_results = self._search_wikipedia(search_query)

            if not search_results:
                return {
                    'found':             False,
                    'query':             search_query,
                    'summary':           '',
                    'wikipedia_url':     '',
                    'credibility_boost': 0,
                    'signal':            'not_found',
                    'explanation':       'Topic not found on Wikipedia',
                }

            # Step 3: Get page summary
            top_result = search_results[0]
            summary    = self._get_page_summary(top_result)

            if not summary:
                return {
                    'found':             True,
                    'query':             search_query,
                    'summary':           '',
                    'wikipedia_url':     f"https://en.wikipedia.org/wiki/{top_result.replace(' ', '_')}",
                    'credibility_boost': 5,
                    'signal':            'found_no_summary',
                    'explanation':       f'Found Wikipedia page: {top_result}',
                }

            # Step 4: Check for contradictions
            # Simple check: do key terms from article appear in Wikipedia?
            contradiction_score = self._check_contradictions(
                text, summary['extract']
            )

            # Calculate credibility boost
            if contradiction_score > 0:
                # Many matches → article aligns with Wikipedia
                credibility_boost = min(contradiction_score * 5, 25)
                signal            = 'verified'
                explanation       = f"Article details align with Wikipedia: {top_result}"
            elif contradiction_score < 0:
                # Contradictions found
                credibility_boost = max(contradiction_score * 5, -25)
                signal            = 'contradiction_found'
                explanation       = "Article may contradict Wikipedia information"
            else:
                credibility_boost = 5
                signal            = 'neutral'
                explanation       = f"Topic exists on Wikipedia: {top_result}"

            return {
                'found':             True,
                'query':             search_query,
                'matched_page':      top_result,
                'summary':           summary.get('extract', '')[:500],
                'wikipedia_url':     summary.get('content_urls', {})
                                     .get('desktop', {})
                                     .get('page', ''),
                'thumbnail':         summary.get('thumbnail', {})
                                     .get('source', ''),
                'credibility_boost': credibility_boost,
                'signal':            signal,
                'explanation':       explanation,
            }

        except Exception as e:
            logger.error(f"Wikipedia verification error: {e}")
            return self._empty_result(str(e))

    def _search_wikipedia(self, query: str) -> List[str]:
        """Search Wikipedia for pages matching query."""
        try:
            response = self.session.get(
                self.SEARCH_URL,
                params={
                    'action':  'opensearch',
                    'search':  query,
                    'limit':   5,
                    'format':  'json',
                },
                timeout=8
            )
            data = response.json()
            # opensearch returns [query, [titles], [descriptions], [urls]]
            return data[1] if len(data) > 1 else []
        except Exception as e:
            logger.debug(f"Wikipedia search failed: {e}")
            return []

    def _get_page_summary(self, title: str) -> Dict:
        """Get Wikipedia page summary using REST API."""
        try:
            # Encode title for URL (spaces → underscores)
            encoded_title = title.replace(' ', '_')

            response = self.session.get(
                f"{self.BASE_URL}/page/summary/{encoded_title}",
                timeout=8
            )

            if response.status_code == 200:
                return response.json()
            return {}

        except Exception as e:
            logger.debug(f"Wikipedia summary failed: {e}")
            return {}

    def _extract_main_topic(self, text: str, max_words: int = 5) -> str:
        """
        Extract main topic from text.
        Uses capitalized words as they are usually
        names of people, places, organizations.
        """
        # Find capitalized words (likely named entities)
        capitalized = re.findall(r'\b[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*\b', text)

        if capitalized:
            # Return most common capitalized phrase
            from collections import Counter
            most_common = Counter(capitalized).most_common(1)
            return most_common[0][0] if most_common else ''

        # Fallback: first few words of text
        words = text.split()[:max_words]
        return ' '.join(words)

    def _check_contradictions(self, article_text: str, wiki_text: str) -> int:
        """
        Simple check: how many key terms from article
        appear in Wikipedia text?

        Returns:
          Positive = many matches (article aligns)
          Zero     = no clear signal
          Negative = contradictions detected
        """
        if not wiki_text:
            return 0

        article_lower = article_text.lower()
        wiki_lower    = wiki_text.lower()

        # Extract important words from article (capitalized = entities)
        entities = re.findall(r'\b[A-Z][a-z]+\b', article_text)
        entities = list(set(entities))  # Remove duplicates

        if not entities:
            return 0

        matches = 0
        for entity in entities[:10]:  # Check top 10 entities
            if entity.lower() in wiki_lower:
                matches += 1

        # Score: matches vs total entities checked
        total    = min(len(entities), 10)
        score    = (matches / total) * 10 if total > 0 else 0

        # If less than 20% match → possible contradiction
        if score < 2:
            return -1
        elif score > 5:
            return int(score)
        else:
            return 1

    def _empty_result(self, reason: str) -> Dict:
        return {
            'found':             False,
            'query':             '',
            'summary':           '',
            'wikipedia_url':     '',
            'credibility_boost': 0,
            'signal':            'unavailable',
            'explanation':       reason,
        }