import logging
import requests
from typing import Dict, List
from django.conf import settings

logger = logging.getLogger(__name__)


class GoogleFactCheckService:
    """
    Searches Google Fact Check Tools API.

    This searches databases of professional fact-checkers:
    - Snopes (snopes.com)
    - PolitiFact (politifact.com)
    - FactCheck.org
    - AFP Fact Check
    - Full Fact (UK)
    - Boom Live (India)
    - Alt News (India)
    - India Today Fact Check

    If a claim has already been fact-checked and found FALSE
    by professionals → very strong FAKE signal!
    """

    BASE_URL = "https://factchecktools.googleapis.com/v1alpha1"

    def __init__(self):
        self.api_key = settings.GOOGLE_FACT_CHECK_API_KEY

    def check(
        self,
        query:       str,
        language:    str = 'en',
        max_results: int = 5,
    ) -> Dict:
        """
        Search fact-check databases for this claim.

        Returns dict with:
            found:           True if fact-checks found
            fact_checks:     List of fact-check results
            verdict:         Overall verdict from fact-checkers
            credibility_boost: Score adjustment
        """

        if not self.api_key:
            logger.warning("Google Fact Check API key not configured")
            return self._empty_result("API key not configured")

        try:
            # Clean query
            clean_query = query[:200]  # API limit

            response = requests.get(
                f"{self.BASE_URL}/claims:search",
                params={
                    'query':            clean_query,
                    'languageCode':     language,
                    'pageSize':         max_results,
                    'key':              self.api_key,
                },
                timeout=10
            )

            if response.status_code == 400:
                return self._empty_result("Invalid API request")

            if response.status_code == 403:
                return self._empty_result("Invalid Fact Check API key")

            if response.status_code != 200:
                return self._empty_result(f"API error: {response.status_code}")

            data = response.json()
            claims = data.get('claims', [])

            if not claims:
                return {
                    'found':             False,
                    'fact_checks':       [],
                    'credibility_boost': 0,
                    'signal':            'not_fact_checked',
                    'explanation':       'No professional fact-checks found for this claim',
                }

            # Process fact-checks
            fact_checks       = []
            false_count       = 0
            true_count        = 0
            credibility_boost = 0

            for claim in claims:
                claim_text   = claim.get('text', '')
                claim_date   = claim.get('claimDate', '')
                claimant     = claim.get('claimant', '')

                # Each claim can have multiple reviews
                for review in claim.get('claimReview', []):
                    publisher = review.get('publisher', {})
                    rating    = review.get('textualRating', '').lower()

                    # Determine if rating indicates FALSE
                    is_false = any(word in rating for word in [
                        'false', 'fake', 'misleading', 'incorrect',
                        'wrong', 'pants on fire', 'mostly false',
                        'fabricated', 'hoax', 'debunked', 'misinformation'
                    ])

                    # Determine if rating indicates TRUE
                    is_true = any(word in rating for word in [
                        'true', 'correct', 'accurate', 'verified',
                        'mostly true', 'confirmed'
                    ])

                    if is_false:
                        false_count       += 1
                        credibility_boost -= 25  # Strong fake signal
                    elif is_true:
                        true_count        += 1
                        credibility_boost += 15  # Real signal

                    fact_checks.append({
                        'claim':         claim_text[:200],
                        'claimant':      claimant,
                        'claim_date':    claim_date,
                        'rating':        review.get('textualRating', ''),
                        'is_false':      is_false,
                        'is_true':       is_true,
                        'publisher':     publisher.get('name', ''),
                        'review_url':    review.get('url', ''),
                        'language':      review.get('languageCode', 'en'),
                    })

            # Determine overall signal
            if false_count > 0 and false_count >= true_count:
                signal      = 'fact_checked_false'
                explanation = (
                    f"Professional fact-checkers found {false_count} "
                    f"FALSE rating(s) for similar claims!"
                )
            elif true_count > 0:
                signal      = 'fact_checked_true'
                explanation = f"Fact-checkers confirmed {true_count} similar claim(s) as TRUE"
            else:
                signal      = 'found_inconclusive'
                explanation = "Fact-checks found but verdict is inconclusive"

            return {
                'found':             True,
                'fact_checks':       fact_checks[:5],
                'false_count':       false_count,
                'true_count':        true_count,
                'credibility_boost': max(-50, min(30, credibility_boost)),
                'signal':            signal,
                'explanation':       explanation,
            }

        except requests.Timeout:
            return self._empty_result("Fact Check API timed out")
        except Exception as e:
            logger.error(f"Fact Check API error: {e}")
            return self._empty_result(str(e))

    def _empty_result(self, reason: str) -> Dict:
        return {
            'found':             False,
            'fact_checks':       [],
            'credibility_boost': 0,
            'signal':            'unavailable',
            'explanation':       reason,
        }