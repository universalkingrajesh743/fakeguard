# FakeGuard: AI Fake News Detection & Source Credibility System

A full-stack web application that detects fake news with a fine-tuned **DistilBERT** transformer, then cross-checks the claim against external news databases and fact-checkers, and explains *why* it reached its verdict.

![Python](https://img.shields.io/badge/Python-3.11-blue)
![Django](https://img.shields.io/badge/Django-5.0-green)
![Next.js](https://img.shields.io/badge/Next.js-14-black)
![PyTorch](https://img.shields.io/badge/PyTorch-Transformers-orange)
![License](https://img.shields.io/badge/License-MIT-yellow)

<!-- Add screenshots here after you take them:
![Home page](docs/screenshots/home.png)
![Result page](docs/screenshots/result.png)
![Analytics](docs/screenshots/analytics.png)
-->

---

## Why this project

Misinformation spreads faster than corrections, especially through WhatsApp forwards and social media. A classifier alone is not enough: it can only judge *writing style*, and it cannot know whether a breaking story actually happened. FakeGuard therefore combines two signals:

1. **A trained model** that recognises the language patterns of fake news (sensational wording, emotional manipulation, unsupported claims).
2. **Live evidence** from news APIs, Wikipedia, professional fact-checkers and an LLM, so that recent stories the model has never seen can still be checked.

---

## Features

**Detection**
- Analyse pasted text, a news article URL, or a WhatsApp forward
- FAKE / REAL / UNCERTAIN verdict with confidence and a 0-100 credibility score
- Article scraping from URLs (newspaper4k, with trafilatura and BeautifulSoup fallbacks)

**Multi-source verification** (runs in parallel)
- NewsAPI and GNews: is the story covered by trusted outlets?
- Wikipedia: do the named entities line up with known facts?
- Google Fact Check Tools: has a professional fact-checker already rated this claim?
- Google Gemini: LLM reasoning for recent or complex claims
- Weighted aggregation into a combined score; with fewer than two sources of evidence the result is never labelled "Confirmed"

**Explainable AI**
- Word-level importance using a leave-one-out method: which words pushed the verdict toward FAKE or REAL

**NLP analysis**
- Named Entity Recognition and claim extraction (spaCy)
- Sensationalism score and list of fake-news writing indicators
- Script detection for Hindi, Odia and Bengali, with translation to English before analysis

**Platform**
- JWT authentication, personal history dashboard, user credibility score
- Analytics dashboard: daily trends, verdict distribution, trending topics, source ratings
- Dedicated WhatsApp forward checker page
- Chrome extension that analyses the page you are reading

---

## Model performance

Fine-tuned `distilbert-base-uncased` on the combined **LIAR** and **WELFake** datasets (about 82,700 labelled samples, split 75 / 10 / 15 into train / validation / test).

| Metric (held-out test set, 12,403 samples) | Score |
|---|---|
| Accuracy | 99.66% |
| F1 (weighted) | 99.66% |
| ROC-AUC | ~1.00 |

> **Read this honestly.** These numbers come from a random split of the same datasets the model was trained on. WELFake is known to contain near-duplicate articles and source-specific patterns, which inflates test scores. Accuracy on brand-new articles from other outlets will be lower. That gap is exactly why the verification layer exists, and why short, vague, or very recent text often returns UNCERTAIN.

---

## Architecture

```
 Browser / Chrome extension
          |
          v
   Next.js frontend  ----->  Django REST API  ----->  PostgreSQL
                                   |
                  +----------------+-----------------+
                  |                                  |
          DistilBERT model                  Verification engine (parallel)
          (PyTorch, CPU/GPU)           NewsAPI | GNews | Wikipedia |
                                       Fact Check | Gemini
                                   |
                                 Redis (cache)
```

---

## Tech stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 14 (App Router), TypeScript, Tailwind CSS, Recharts, Axios |
| Backend | Django 5, Django REST Framework, SimpleJWT |
| ML / NLP | PyTorch, HuggingFace Transformers (DistilBERT), spaCy, scikit-learn |
| Data | PostgreSQL, Redis |
| External APIs | NewsAPI, GNews, Wikipedia, Google Fact Check Tools, Google Gemini |
| Extension | Chrome Manifest V3 |

---

## Project structure

```
fakeguard/
├── backend/
│   ├── core/              # Django settings, urls, wsgi
│   ├── accounts/          # Custom user model, auth endpoints
│   ├── detection/         # Detection API, scraper, NLP analyser, multilingual
│   ├── verification/      # Multi-source verification (services/ + aggregator)
│   ├── analytics/         # Trends and statistics endpoints
│   ├── ml_models/         # Preprocessor, trainer, predictor, explainer
│   ├── requirements.txt
│   └── .env.example
├── frontend/
│   ├── src/app/           # Pages: home, result, dashboard, analytics, whatsapp, auth
│   ├── src/components/    # VerdictCard, VerificationPanel, ExplainerPanel, ...
│   ├── src/lib/           # API client, types, helpers
│   └── .env.local.example
├── chrome-extension/      # Manifest V3 extension
└── README.md
```

---

## Getting started

### Prerequisites

- Python 3.11
- Node.js 20+
- PostgreSQL 14+
- Redis (the easiest way is Docker)
- Git

### 1. Clone

```bash
git clone https://github.com/YOUR_USERNAME/fakeguard.git
cd fakeguard
```

### 2. Backend

```powershell
cd backend
python -m venv venv
venv\Scripts\activate            # macOS/Linux: source venv/bin/activate
pip install -r requirements.txt
python -m spacy download en_core_web_sm
```

Create the database in PostgreSQL:

```sql
CREATE DATABASE fakenews_db;
```

Start Redis:

```bash
docker run -d --name fakeguard-redis -p 6379:6379 redis:7-alpine
```

Configure environment variables:

```powershell
copy .env.example .env           # macOS/Linux: cp .env.example .env
# then open .env and fill in your values
```

Add the trained model (see [Model files](#model-files)), then:

```powershell
python manage.py makemigrations accounts detection verification analytics
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

The API is now at `http://localhost:8000/api/v1/`.

### 3. Frontend

```powershell
cd frontend
npm install
copy .env.local.example .env.local
npm run dev
```

Open `http://localhost:3000`.

### 4. Chrome extension

1. Open `chrome://extensions/`
2. Turn on **Developer mode**
3. Click **Load unpacked** and select the `chrome-extension/` folder
4. Keep the backend running, then click the extension icon on any article

---

## Model files

The trained weights (about 250 MB) are **not stored in this repository** because of GitHub's file size limit. To get a working model:

**Option A: train it yourself (recommended, about 1.5 hours on a free Colab T4 GPU)**

1. Download the WELFake dataset from Kaggle
2. In Google Colab, enable a T4 GPU and upload the dataset
3. Fine-tune `distilbert-base-uncased` for 4 epochs, batch size 32, learning rate 2e-5, max length 512, with the LIAR dataset added (labels binarised: `false`, `pants-fire`, `barely-true` = FAKE)
4. Download the saved model folder and place it at:

```
backend/ml_models/saved/fakenews_distilbert/
```

**Option B: publish and download from the HuggingFace Hub**

Upload your trained folder to a HuggingFace model repo, then download it into the path above with `huggingface_hub.snapshot_download`.

Until a trained model is in place, the app still runs, but predictions come from an untrained classifier head and will hover around 50% (UNCERTAIN).

---

## Environment variables

Copy `backend/.env.example` to `backend/.env` and `frontend/.env.local.example` to `frontend/.env.local`. Never commit the real files.

| Variable | Where | Purpose |
|---|---|---|
| `SECRET_KEY` | backend | Django secret key |
| `DEBUG` | backend | `True` for development |
| `ALLOWED_HOSTS` | backend | Hosts Django will serve |
| `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` | backend | PostgreSQL connection |
| `REDIS_URL` | backend | Cache |
| `CORS_ALLOWED_ORIGINS` | backend | Allowed frontend origins (comma-separated) |
| `NEWSAPI_KEY` | backend | newsapi.org (free tier) |
| `GNEWS_API_KEY` | backend | gnews.io (free tier) |
| `GOOGLE_FACT_CHECK_API_KEY` | backend | Google Fact Check Tools API |
| `GEMINI_API_KEY` | backend | Google AI Studio |
| `NEXT_PUBLIC_API_URL` | frontend | Backend base URL |

All four API keys are optional. A missing key disables that one source and the rest still work.

---

## API reference

Base URL: `/api/v1`

**Detection**

| Method | Endpoint | Description |
|---|---|---|
| POST | `/detect/analyze/` | Analyse `text` or `url` (optional `title`) |
| GET | `/detect/result/<id>/` | Fetch a saved result |
| GET | `/detect/history/` | Current user's history (auth required) |
| GET | `/detect/recent/` | Recent public checks |
| POST | `/detect/explain/` | Word-level explanation for a `detection_id` |
| GET | `/detect/status/` | Model status |

**Verification**

| Method | Endpoint | Description |
|---|---|---|
| POST | `/verify/check/` | Run multi-source verification (`detection_id` or `text`) |
| GET | `/verify/result/<detection_id>/` | Fetch a saved verification |

**Auth**

| Method | Endpoint | Description |
|---|---|---|
| POST | `/auth/register/` | Create account |
| POST | `/auth/login/` | Log in, returns JWT tokens |
| POST | `/auth/logout/` | Blacklist refresh token |
| POST | `/auth/token/refresh/` | New access token |
| GET / PUT | `/auth/profile/` | View or update profile |
| POST | `/auth/change-password/` | Change password |
| GET | `/auth/stats/` | Personal statistics |

**Analytics**

| Method | Endpoint | Description |
|---|---|---|
| GET | `/analytics/global/` | Platform-wide totals |
| GET | `/analytics/trends/daily/?days=30` | Daily counts |
| GET | `/analytics/trending/` | Trending topics in flagged articles |
| GET | `/analytics/sources/` | Source credibility ratings |
| GET | `/analytics/distribution/` | Verdict distribution |
| GET | `/analytics/user/` | Personal analytics (auth required) |

Example:

```bash
curl -X POST http://localhost:8000/api/v1/detect/analyze/ \
  -H "Content-Type: application/json" \
  -d '{"text": "Government hiding the cure, share before they delete this!!!", "title": "Shocking truth"}'
```

---

## Deployment

- **Frontend:** deploy the `frontend/` folder to Vercel (set the root directory to `frontend` and add `NEXT_PUBLIC_API_URL`).
- **Backend:** the model needs roughly 1 GB or more of RAM with PyTorch, so very small free tiers (512 MB) will not run it. Options are a small paid instance, or running the backend locally behind a tunnel such as Cloudflare Tunnel for demos. When exposing the API, add the frontend's URL to `CORS_ALLOWED_ORIGINS`.

---

## Limitations

- The classifier judges writing style. It cannot independently know whether a recent event is true.
- Test accuracy is measured on the same data distribution as training (see the note above).
- The multilingual path detects Hindi, Odia and Bengali by script and translates to English before analysis, so quality depends on the translation.
- Word-importance explanations use leave-one-out occlusion, not SHAP, and run slowly on CPU.
- Free API tiers are rate-limited (for example, Gemini allows only a few requests per minute on the free plan).
- Not a replacement for professional fact-checking. Treat results as decision support.

---

## Roadmap

- Claim-level verification (verify each extracted claim separately)
- A fine-tuned multilingual model for Hindi, Odia and Bengali
- Image reverse search for recycled or manipulated photos
- Public API keys for third-party developers
- Alerts for saved topics

---

## Author

**P Rajesh Rao Dora**
[LinkedIn](https://www.linkedin.com/in/p-rajesh-rao-dora/) | [GitHub](https://github.com/universalkingrajesh743/) | universalkingrajesh743@gmail.com

## License

MIT
