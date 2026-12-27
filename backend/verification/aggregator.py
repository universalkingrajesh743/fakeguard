import time
import logging
import concurrent.futures
from typing import Dict, Optional
from .services.newsapi_service   import NewsAPIService
from .services.gnews_service     import GNewsService
from .services.wikipedia_service import WikipediaService
from .services.factcheck_service import GoogleFactCheckService
from .services.gemini_service    import GeminiService

logger = logging.getLogger(__name__)


class VerificationAggregator:
    """
    Runs all verification services and combines results.

    Key feature: PARALLEL EXECUTION
    All 4 services run SIMULTANEOUSLY using threads.
    Total time = slowest single service (not sum of all)

    Without parallel: 10s + 8s + 6s + 5s = 29 seconds
    With parallel:    max(10s, 8s, 6s, 5s) = 10 seconds
    """

    def __init__(self):
        self.newsapi   = NewsAPIService()
        GNewsService()
        self.gnews     = GNewsService()
        self.wikipedia = WikipediaService()
        self.factcheck = GoogleFactCheckService()
        self.gemini    = GeminiService()

    def verify(
        self,
        text:  str,
        title: str  = '',
        url:   str  = '',
        ml_credibility_score: int = 50,
    ) -> Dict:
        """
        Runs all verification services in parallel.

        Args:
            text:                  Article text
            title:                 Article title
            url:                   Source URL
            ml_credibility_score:  Score from DistilBERT (0-100)

        Returns complete verification result with combined score.
        """
        start_time = time.time()

        # Build search query from title + first 200 chars of text
        search_query = title if title else text[:200]

        logger.info(f"Starting multi-source verification for: {search_query[:50]}...")

        # ── Run All Services in Parallel ──────────────────────
        # ThreadPoolExecutor runs all services simultaneously
        # max_workers=5 = up to 5 services at once
        results = {}

        with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:

            # Submit all tasks simultaneously
            futures = {
                'newsapi':   executor.submit(
                    self.newsapi.search, search_query
                ),
                'gnews':     executor.submit(
                    self.gnews.search, search_query
                ),
                'wikipedia': executor.submit(
                    self.wikipedia.verify, text, title
                ),
                'factcheck': executor.submit(
                    self.factcheck.check, ' '.join(search_query.split()[:10])
                ),
                'gemini':    executor.submit(
                    self.gemini.analyze, text, title
                ),
            }

            # Collect results (wait for all to finish, max 20 seconds)
            for service_name, future in futures.items():
                try:
                    results[service_name] = future.result(timeout=20)
                    logger.info(f"  ✓ {service_name} complete")
                except concurrent.futures.TimeoutError:
                    logger.warning(f"  ✗ {service_name} timed out")
                    results[service_name] = {'credibility_boost': 0, 'signal': 'timeout'}
                except Exception as e:
                    logger.warning(f"  ✗ {service_name} failed: {e}")
                    results[service_name] = {'credibility_boost': 0, 'signal': 'error'}

        # ── Combine Results ───────────────────────────────────
        combined = self._combine_results(
            results, ml_credibility_score
        )

        # ── Collect Related Articles ──────────────────────────
        related_articles = []

        newsapi_articles = results.get('newsapi', {}).get('articles', [])
        gnews_articles   = results.get('gnews',   {}).get('articles', [])

        # Combine and deduplicate articles
        seen_urls = set()
        for article in newsapi_articles + gnews_articles:
            url = article.get('url', '')
            if url and url not in seen_urls:
                related_articles.append(article)
                seen_urls.add(url)

        elapsed_ms = int((time.time() - start_time) * 1000)

        return {
            'overall_verdict':       combined['verdict'],
            'combined_score':        combined['score'],
            'sources_say_fake':      combined['sources_fake'],
            'sources_say_real':      combined['sources_real'],
            'total_sources':         combined['total_sources'],
            'source_summary':        combined['summary'],
            'newsapi_result':        results.get('newsapi'),
            'gnews_result':          results.get('gnews'),
            'wikipedia_result':      results.get('wikipedia'),
            'factcheck_result':      results.get('factcheck'),
            'gemini_result':         results.get('gemini'),
            'related_articles':      related_articles[:8],
            'verification_time_ms':  elapsed_ms,
            'explanation':           combined['explanation'],
        }

    def _combine_results(
        self,
        results: Dict,
        ml_score: int,
    ) -> Dict:
        """
        Combines all source results into final verdict.

        Scoring weights:
        - ML Model (DistilBERT):  30% weight
        - Gemini AI:              25% weight
        - Google Fact Check:      25% weight (most authoritative)
        - NewsAPI:                15% weight
        - Wikipedia:               5% weight
        """

        # Start with ML model score
        weighted_score = ml_score * 0.30
        total_weight   = 0.30

        sources_fake = 0
        sources_real = 0

        # ── Gemini Result (25% weight) ────────────────────────
        gemini = results.get('gemini', {})
        if gemini.get('found'):
            gemini_score    = gemini.get('credibility_score', 50)
            weighted_score += gemini_score * 0.25
            total_weight   += 0.25

            if gemini_score < 40:
                sources_fake += 1
            elif gemini_score > 60:
                sources_real += 1

        # ── Fact Check Result (25% weight) ────────────────────
        factcheck = results.get('factcheck', {})
        if factcheck.get('found'):
            # Fact-checkers saying false = very strong signal
            fc_false = factcheck.get('false_count', 0)
            fc_true  = factcheck.get('true_count', 0)

            if fc_false > 0:
                fc_score        = max(0, 50 - (fc_false * 20))
                sources_fake   += 1
            elif fc_true > 0:
                fc_score        = min(100, 50 + (fc_true * 20))
                sources_real   += 1
            else:
                fc_score        = 50

            weighted_score += fc_score * 0.25
            total_weight   += 0.25

        # ── NewsAPI Result (15% weight) ───────────────────────
        newsapi = results.get('newsapi', {})
        if newsapi.get('found'):
            trusted = newsapi.get('trusted_count', 0)
            total   = len(newsapi.get('articles', []))

            if trusted >= 2:
                na_score      = 80
                sources_real += 1
            elif trusted >= 1:
                na_score      = 65
            elif total > 0:
                na_score      = 55
            else:
                na_score      = 35
                sources_fake += 1

            weighted_score += na_score * 0.15
            total_weight   += 0.15

        # ── Wikipedia Result (5% weight) ──────────────────────
        wiki = results.get('wikipedia', {})
        if wiki.get('found'):
            wiki_boost     = wiki.get('credibility_boost', 0)
            wiki_score     = 50 + wiki_boost
            weighted_score += max(0, min(100, wiki_score)) * 0.05
            total_weight   += 0.05

        # ── Calculate Final Score ─────────────────────────────
                # ── NewsAPI: "no coverage" is a mild warning sign ────
        if not newsapi.get('found') and newsapi.get('signal') == 'no_coverage':
            weighted_score += 40 * 0.15
            total_weight   += 0.15

        # ── Calculate Final Score ─────────────────────────────
        if total_weight > 0:
            final_score = int(weighted_score / total_weight)
        else:
            final_score = ml_score

        # Count how many external sources actually returned evidence
        evidence_count = sum(
            1 for key in ('newsapi', 'gnews', 'wikipedia', 'factcheck', 'gemini')
            if results.get(key, {}).get('found')
        )

        # With fewer than 2 sources of evidence, never claim "Confirmed"
        if evidence_count < 2:
            final_score = min(final_score, 60)

        final_score = max(0, min(100, final_score))

        # ── Determine Verdict ─────────────────────────────────
        total_sources = sources_fake + sources_real

        if final_score <= 20:
            verdict     = 'CONFIRMED_FAKE'
            explanation = 'Multiple sources strongly indicate this is fake news'
        elif final_score <= 40:
            verdict     = 'LIKELY_FAKE'
            explanation = 'Several indicators suggest this may be fake news'
        elif final_score <= 60:
            verdict     = 'UNVERIFIED'
            explanation = 'Could not conclusively verify this content'
        elif final_score <= 80:
            verdict     = 'LIKELY_REAL'
            explanation = 'Multiple sources suggest this is likely real news'
        else:
            verdict     = 'CONFIRMED_REAL'
            explanation = 'Multiple trusted sources confirm this is real news'

        # Human readable summary
        if total_sources > 0:
            summary = (
                f"{sources_fake} out of {total_sources} "
                f"sources indicate this may be fake"
            )
        else:
            summary = "Could not reach enough sources for verification"

        return {
            'verdict':       verdict,
            'score':         final_score,
            'sources_fake':  sources_fake,
            'sources_real':  sources_real,
            'total_sources': total_sources,
            'summary':       summary,
            'explanation':   explanation,
        }