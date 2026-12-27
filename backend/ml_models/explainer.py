import logging
import torch
import numpy as np
from typing import List, Dict
from .predictor import FakeNewsPredictor
from .preprocessor import TextPreprocessor

logger = logging.getLogger(__name__)


class FakeNewsExplainer:
    """
    Explains WHY the model labeled something as FAKE or REAL.

    Uses a simple but effective approach:
    1. Get prediction for full text
    2. Remove each word one by one
    3. See how much the prediction changes
    4. Words that change it a lot = most important words

    This is called "Leave-One-Out" explanation
    (simpler than SHAP but faster and works on CPU)
    """

    def __init__(self, predictor: FakeNewsPredictor):
        self.predictor    = predictor
        self.preprocessor = TextPreprocessor()

    def explain(
        self,
        text:       str,
        title:      str = '',
        top_n:      int = 10,
        max_words:  int = 100,
    ) -> Dict:
        """
        Returns word importance scores.

        Args:
            text:     Article text
            title:    Article title
            top_n:    Number of top important words to return
            max_words:Maximum words to analyze
                     (analyzing all 500 words would be slow)

        Returns:
        {
            "fake_words":  ["conspiracy", "SHOCKING", "hidden"],
            "real_words":  ["according", "official", "reported"],
            "word_scores": [{"word": "conspiracy", "score": 0.15, "direction": "fake"}],
            "summary":     "Top fake indicators: conspiracy, SHOCKING..."
        }
        """

        if not self.predictor._is_loaded:
            self.predictor.load()

        # Get baseline prediction (full text)
        baseline = self.predictor.predict(text=text, title=title)
        baseline_fake_prob = baseline.fake_probability

        # Get words to analyze
        clean_text = self.preprocessor.clean(text)
        words = clean_text.split()

        # Limit to max_words for speed
        if len(words) > max_words:
            words = words[:max_words]

        # Remove duplicates but keep order
        seen      = set()
        uniq_words= []
        for w in words:
            w_lower = w.lower().strip('.,!?;:')
            if w_lower not in seen and len(w_lower) > 3:
                seen.add(w_lower)
                uniq_words.append(w_lower)

        # Score each word by removing it
        word_scores = []

        for word in uniq_words[:50]:  # Max 50 unique words
            # Create text with this word removed
            modified_text = ' '.join(
                w for w in clean_text.split()
                if w.lower().strip('.,!?') != word
            )

            if not modified_text.strip():
                continue

            # Get prediction without this word
            try:
                modified = self.predictor.predict(
                    text=modified_text, title=title
                )
                # How much did fake probability change?
                # Positive = removing word made it less fake
                # = word was contributing to FAKE prediction
                score = baseline_fake_prob - modified.fake_probability

                word_scores.append({
                    'word':      word,
                    'score':     round(abs(score), 4),
                    'direction': 'fake' if score > 0 else 'real',
                    'impact':    round(score, 4),
                })
            except Exception:
                continue

        # Sort by absolute score (importance)
        word_scores.sort(key=lambda x: x['score'], reverse=True)
        top_words = word_scores[:top_n]

        # Separate fake vs real indicators
        fake_words = [
            w['word'] for w in top_words
            if w['direction'] == 'fake'
        ]
        real_words = [
            w['word'] for w in top_words
            if w['direction'] == 'real'
        ]

        # Generate summary
        if fake_words:
            summary = f"Words suggesting FAKE: {', '.join(fake_words[:5])}"
        elif real_words:
            summary = f"Words suggesting REAL: {', '.join(real_words[:5])}"
        else:
            summary = "No strong indicators found"

        return {
            'baseline_verdict':      baseline.verdict,
            'baseline_fake_prob':    baseline_fake_prob,
            'fake_indicator_words':  fake_words[:5],
            'real_indicator_words':  real_words[:5],
            'word_scores':           top_words,
            'summary':               summary,
            'total_words_analyzed':  len(uniq_words[:50]),
        }