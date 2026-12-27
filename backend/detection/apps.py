from django.apps import AppConfig
import logging

logger = logging.getLogger(__name__)


class DetectionConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'detection'

    def ready(self):
        """
        This runs when Django starts.
        Pre-loads the ML model so first API request is fast.
        """
        import os
        # Only load in main Django process
        # (not in Celery workers or management commands)
        if os.environ.get('RUN_MAIN') == 'true':
            try:
                logger.info("Pre-loading ML model on Django startup...")
                from ml_models.model_loader import model_loader
                model_loader.initialize()
            except Exception as e:
                logger.warning(f"Could not pre-load model: {e}")
                logger.warning("Model will load on first API request instead")