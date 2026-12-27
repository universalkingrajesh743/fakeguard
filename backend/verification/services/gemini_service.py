import json
import re
import hashlib
import logging
from typing import Dict
from django.conf import settings

logger = logging.getLogger(__name__)

# Put the model name that worked for you here
MODEL_NAME = "gemini-flash-lite-latest"

# Remembers results so the same text is never sent twice
_CACHE: Dict[str, Dict] = {}


class GeminiService:
    """Uses Google Gemini for AI analysis of an article."""

    def __init__(self):
        self.api_key = settings.GEMINI_API_KEY
        self.model   = None

    def _get_model(self):
        if self.model is None:
            try:
                import google.generativeai as genai
                genai.configure(api_key=self.api_key)
                self.model = genai.GenerativeModel(MODEL_NAME)
            except Exception as e:
                logger.error(f"Could not initialize Gemini: {e}")
                return None
        return self.model

    def analyze(self, text: str, title: str = '') -> Dict:
        if not self.api_key:
            return self._empty_result("Gemini API key not configured")

        model = self._get_model()
        if not model:
            return self._empty_result("Could not initialize Gemini model")

        truncated = text[:3000]
        content   = f"Title: {title}\n\nText: {truncated}" if title else truncated

        # Return the saved answer if we already analyzed this exact text
        cache_key = hashlib.md5(content.encode('utf-8')).hexdigest()
        if cache_key in _CACHE:
            logger.info("Gemini: returning cached result")
            return _CACHE[cache_key]

        prompt = f"""
You are an expert fact-checker and misinformation analyst.
Analyze this news article/text and respond in this EXACT JSON format (no other text):
{{
    "credibility_score": <number 0-100, where 100 = fully credible>,
    "verdict": "<one of: LIKELY_FAKE, POSSIBLY_FAKE, UNCERTAIN, POSSIBLY_REAL, LIKELY_REAL>",
    "fake_indicators": [<list of strings>],
    "credibility_indicators": [<list of strings>],
    "emotional_manipulation": <true or false>,
    "sensationalism_level": "<LOW, MEDIUM, or HIGH>",
    "reasoning": "<2-3 sentence explanation>",
    "confidence": <number 0-100>
}}

ARTICLE:
{content}
"""

        try:
            response      = model.generate_content(prompt)
            response_text = re.sub(r'```(?:json)?|```', '', response.text.strip()).strip()
            result        = json.loads(response_text)

            verdict_boosts = {
                'LIKELY_FAKE': -30, 'POSSIBLY_FAKE': -15, 'UNCERTAIN': 0,
                'POSSIBLY_REAL': 15, 'LIKELY_REAL': 25,
            }
            verdict = result.get('verdict', 'UNCERTAIN')

            final = {
                'found':                  True,
                'verdict':                verdict,
                'credibility_score':      result.get('credibility_score', 50),
                'fake_indicators':        result.get('fake_indicators', []),
                'credibility_indicators': result.get('credibility_indicators', []),
                'emotional_manipulation': result.get('emotional_manipulation', False),
                'sensationalism_level':   result.get('sensationalism_level', 'MEDIUM'),
                'reasoning':              result.get('reasoning', ''),
                'confidence':             result.get('confidence', 50),
                'credibility_boost':      verdict_boosts.get(verdict, 0),
                'signal':                 verdict.lower(),
                'explanation':            result.get('reasoning', ''),
            }
            _CACHE[cache_key] = final
            return final

        except json.JSONDecodeError:
            return self._empty_result("Gemini returned an unreadable response")
        except Exception as e:
            msg = str(e)
            if '429' in msg or 'quota' in msg.lower():
                logger.warning("Gemini free-tier rate limit reached")
                return self._empty_result(
                    "Gemini free-tier limit reached (5 requests per minute). "
                    "Wait about a minute and verify again."
                )
            logger.error(f"Gemini analysis error: {e}")
            return self._empty_result("Gemini is temporarily unavailable")

    def _empty_result(self, reason: str) -> Dict:
        return {
            'found': False, 'verdict': 'UNCERTAIN', 'credibility_score': 50,
            'fake_indicators': [], 'credibility_indicators': [],
            'emotional_manipulation': False, 'sensationalism_level': 'MEDIUM',
            'reasoning': '', 'confidence': 0, 'credibility_boost': 0,
            'signal': 'unavailable', 'explanation': reason,
        }