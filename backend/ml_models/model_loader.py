"""
Singleton Model Loader

What is Singleton?
A design pattern that ensures only ONE instance of the model
is loaded in memory no matter how many API requests come in.

Without Singleton:
  Request 1 → load 250MB model → predict → done
  Request 2 → load 250MB model AGAIN → predict → done
  (loads model every time = very slow!)

With Singleton:
  Server starts → load 250MB model ONCE
  Request 1 → use loaded model → predict → done (fast!)
  Request 2 → use SAME loaded model → predict → done (fast!)
  (loads model only once!)
"""
import threading
import logging
from typing import Optional
from .predictor import FakeNewsPredictor, PredictionResult
from .config import ModelConfig

logger = logging.getLogger(__name__)


class ModelLoader:
    # Class-level variable: shared across ALL instances
    _instance: Optional['ModelLoader'] = None

    # Thread lock: prevents two requests loading model simultaneously
    _lock = threading.Lock()

    def __new__(cls):
        """
        __new__ is called before __init__.
        We override it to return same instance every time.

        First call:  ModelLoader() → creates new instance
        Second call: ModelLoader() → returns SAME instance
        Third call:  ModelLoader() → returns SAME instance
        """
        if cls._instance is None:
            with cls._lock:
                # Double check (another thread may have created it)
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance

    def initialize(self):
        """
        Loads the ML model into memory.
        Called once when Django starts.
        """
        if self._initialized:
            logger.info("Model already loaded, skipping...")
            return

        with self._lock:
            if not self._initialized:
                logger.info("Loading ML Model for first time...")
                self.predictor = FakeNewsPredictor()

                try:
                    self.predictor.load()
                    self._initialized = True
                    logger.info("ML Model ready to serve predictions!")
                except Exception as e:
                    logger.error(f"Model loading failed: {e}")
                    logger.error("API will return errors until model is trained")
                    # Don't raise - let Django start without model
                    # First API request will try loading again
                    self._initialized = False

    def predict(
        self,
        text: str,
        title: str = None,
        source: str = None
    ) -> PredictionResult:
        """
        Run a prediction.
        Called by Django views for every detection request.
        """
        if not self._initialized:
            self.initialize()

        return self.predictor.predict(
            text=text, title=title, source=source
        )

    @property
    def is_ready(self) -> bool:
        """Check if model is loaded and ready."""
        return self._initialized


# ── Create the single global instance ─────────────────────
# This runs once when Django imports this module
model_loader = ModelLoader()


def get_model_loader() -> ModelLoader:
    """
    Call this function in any Django view to get the loaded model.

    Usage in views.py:
        from ml_models.model_loader import get_model_loader

        loader = get_model_loader()
        result = loader.predict(text="Some news article")
    """
    if not model_loader.is_ready:
        model_loader.initialize()
    return model_loader