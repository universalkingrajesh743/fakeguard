import os
from celery import Celery

# Tell Celery where Django settings are
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'core.settings')

# Create the Celery app
app = Celery('fakenews')

# Load Celery config from Django settings
# All settings starting with 'CELERY_' in settings.py are read
app.config_from_object('django.conf:settings', namespace='CELERY')

# Auto-find tasks in all installed apps
# Any file named tasks.py in our apps is automatically found
app.autodiscover_tasks()

app.conf.broker_connection_retry_on_startup = True

@app.task(bind=True, ignore_result=True)
def debug_task(self):
    print(f'Request: {self.request!r}')