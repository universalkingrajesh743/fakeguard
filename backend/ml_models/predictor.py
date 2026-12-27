import time
import logging
import torch
import numpy as np
from typing import Optional
from dataclasses import dataclass, asdict
from transformers import (
    DistilBertForSequenceClassification,
    DistilBertTokenizerFast,
)
from .config import ModelConfig
from .preprocessor import TextPreprocessor

logger = logging.getLogger(__name__)


@dataclass
class PredictionResult:
    """
    Structured result returned after every prediction.

    @dataclass automatically creates __init__ and other methods.
    Makes it easy to convert to JSON for API response.

    Example:
    result = PredictionResult(
        verdict="FAKE",
        confidence=0.92,
        ...
    )
    result.to_dict()  →  {"verdict": "FAKE", "confidence": 0.92, ...}
    """
    verdict:            str    # "FAKE", "REAL", or "UNCERTAIN"
    confidence:         float  # 0.0 to 1.0 (how sure the model is)
    fake_probability:   float  # probability it's fake (0.0 to 1.0)
    real_probability:   float  # probability it's real (0.0 to 1.0)
    credibility_score:  int    # 0 to 100 (higher = more credible)
    processing_time_ms: int    # How long prediction took

    def to_dict(self):
        """Convert to dictionary for JSON API response."""
        return asdict(self)

    @property
    def is_fake(self) -> bool:
        return self.verdict == "FAKE"

    @property
    def is_uncertain(self) -> bool:
        return self.verdict == "UNCERTAIN"

    @property
    def color_code(self) -> str:
        """Color for frontend UI display."""
        colors = {
            "FAKE":      "red",
            "REAL":      "green",
            "UNCERTAIN": "yellow"
        }
        return colors[self.verdict]

    @property
    def verdict_emoji(self) -> str:
        """Emoji for the verdict."""
        emojis = {
            "FAKE":      "🔴",
            "REAL":      "🟢",
            "UNCERTAIN": "🟡"
        }
        return emojis[self.verdict]


class FakeNewsPredictor:
    """
    Loads trained model and runs fake news predictions.

    Why load model separately from Django?
    DistilBERT is 250MB. We load it ONCE when server starts.
    Reuse the same loaded model for every request.
    This way: first request = 5 seconds, all other requests = 0.3 seconds
    """

    def __init__(self, model_path: Optional[str] = None):
        self.config       = ModelConfig
        self.preprocessor = TextPreprocessor()
        self.model_path   = model_path or self.config.FINE_TUNED_PATH
        self.model        = None
        self.tokenizer    = None
        self._is_loaded   = False

    def load(self):
        """
        Loads model and tokenizer into memory.
        Called once when Django server starts.
        """
        if self._is_loaded:
            return  # Already loaded, don't load again

        logger.info(f"Loading model from: {self.model_path}")

        try:
            self.tokenizer = DistilBertTokenizerFast.from_pretrained(
                self.model_path
            )
            self.model = DistilBertForSequenceClassification.from_pretrained(
                self.model_path
            )

            # Move to GPU if available
            self.model.to(self.config.DEVICE)

            # Set to evaluation mode
            # (disables dropout layers used only during training)
            self.model.eval()

            self._is_loaded = True
            logger.info(f"Model ready on {self.config.DEVICE}")

        except Exception as e:
            logger.error(f"Failed to load model: {e}")
            logger.error(f"Make sure model exists at: {self.model_path}")
            logger.error("Run trainer.py first to train the model!")
            raise

    @torch.no_grad()  # Don't calculate gradients (saves memory, faster)
    def predict(
        self,
        text: str,
        title: Optional[str] = None,
        source: Optional[str] = None,
    ) -> PredictionResult:
        """
        Predicts if text is fake or real news.

        Args:
            text:   Main article body / tweet / WhatsApp forward
            title:  Article headline (optional, improves accuracy)
            source: Website domain like "bbc.com" (optional)

        Returns:
            PredictionResult with verdict and all scores
        """
        if not self._is_loaded:
            self.load()

        start_time = time.time()

        # Step 1: Clean and prepare text
        clean_text = self.preprocessor.prepare_input(
            text=text, title=title, source=source
        )

        # Step 2: Check if text is long enough
        if self.preprocessor.is_too_short(clean_text):
            logger.warning("Text too short for reliable prediction")
            return PredictionResult(
                verdict="UNCERTAIN",
                confidence=0.0,
                fake_probability=0.5,
                real_probability=0.5,
                credibility_score=50,
                processing_time_ms=0,
            )

        # Step 3: Tokenize (convert text to numbers)
        inputs = self.tokenizer(
            clean_text,
            max_length=self.config.MAX_LENGTH,
            padding='max_length',
            truncation=True,
            return_tensors='pt',   # PyTorch tensors
        )

        # Move inputs to same device as model (GPU or CPU)
        inputs = {k: v.to(self.config.DEVICE) for k, v in inputs.items()}

        # Step 4: Run the model
        # outputs.logits = raw scores before softmax
        # Example: [2.3, -1.1] → REAL score, FAKE score
        outputs = self.model(**inputs)

        # Step 5: Convert logits to probabilities
        # softmax makes scores sum to 1.0
        # [2.3, -1.1] → [0.97, 0.03]
        probs = torch.softmax(outputs.logits, dim=-1).squeeze().cpu().numpy()

        real_prob  = float(probs[0])
        fake_prob  = float(probs[1])
        confidence = float(max(probs))

        # Step 6: Determine verdict
        if confidence < self.config.CONFIDENCE_THRESHOLD:
            # Model is not sure enough → say UNCERTAIN
            verdict = "UNCERTAIN"
        elif fake_prob > real_prob:
            verdict = "FAKE"
        else:
            verdict = "REAL"

        # Step 7: Calculate credibility score (0-100)
        # Higher real probability = higher credibility
        credibility_score = int(round(real_prob * 100))

        # Calculate how long prediction took
        elapsed_ms = int((time.time() - start_time) * 1000)

        return PredictionResult(
            verdict=verdict,
            confidence=round(confidence, 4),
            fake_probability=round(fake_prob, 4),
            real_probability=round(real_prob, 4),
            credibility_score=credibility_score,
            processing_time_ms=elapsed_ms,
        )

    @torch.no_grad()
    def predict_batch(self, texts: list) -> list:
        """
        Predict multiple texts at once.
        Used for bulk analysis feature.
        """
        return [self.predict(text) for text in texts]