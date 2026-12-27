import requests
import json

BASE_URL = "http://localhost:8000/api/v1"

print("=" * 50)
print("Testing Detection API")
print("=" * 50)

# Test 1 - Check model status
print("\n1. Checking model status...")
r = requests.get(f"{BASE_URL}/detect/status/")
print(f"   Status: {r.json()}")

# Test 2 - Fake news text
print("\n2. Testing fake news text...")
r = requests.post(
    f"{BASE_URL}/detect/analyze/",
    json={
        "text": "SHOCKING: Scientists PROVE earth is flat! NASA hiding truth from everyone with massive government conspiracy!!!",
        "title": "NASA Flat Earth Conspiracy Exposed",
        "is_public": True
    }
)
data = r.json()
print(f"   Verdict    : {data.get('verdict')}")
print(f"   Confidence : {data.get('confidence')}")
print(f"   Credibility: {data.get('credibility_score')}/100")
print(f"   Result ID  : {data.get('id')}")

# Test 3 - Real news text
print("\n3. Testing real news text...")
r = requests.post(
    f"{BASE_URL}/detect/analyze/",
    json={
        "text": "The Reserve Bank of India kept interest rates unchanged at 6.5% on Friday, as policymakers monitored inflation trends across major sectors of the economy.",
        "title": "RBI holds rates steady",
        "is_public": True
    }
)
data = r.json()
print(f"   Verdict    : {data.get('verdict')}")
print(f"   Confidence : {data.get('confidence')}")
print(f"   Credibility: {data.get('credibility_score')}/100")

# Test 4 - URL scraping
print("\n4. Testing URL scraping...")
r = requests.post(
    f"{BASE_URL}/detect/analyze/",
    json={
        "url": "https://timesofindia.indiatimes.com/india",
        "is_public": False
    }
)
if r.status_code == 201:
    data = r.json()
    print(f"   Scraped Title: {data.get('input_title', 'N/A')[:50]}")
    print(f"   Verdict      : {data.get('verdict')}")
else:
    print(f"   URL scraping returned: {r.status_code}")
    print(f"   Message: {r.json().get('error', 'Unknown')}")

# Test 5 - Recent public results
print("\n5. Fetching recent public results...")
r = requests.get(f"{BASE_URL}/detect/recent/")
results = r.json()
print(f"   Found {len(results)} public results")

print("\n" + "=" * 50)
print("All API tests complete!")
print("=" * 50)


print("\n" + "="*50)
print("Testing Verification API")
print("="*50)

# Step 1: First detect an article
print("\n1. Detecting article...")
r = requests.post(
    f"{BASE_URL}/detect/analyze/",
    json={
        "text": "SHOCKING: Bill Gates admits microchips are in COVID vaccines to control the population!!!",
        "title": "Bill Gates Microchip Vaccine Conspiracy",
        "is_public": True
    }
)
detection_id = r.json().get('id')
print(f"   Detection ID: {detection_id}")
print(f"   ML Verdict: {r.json().get('verdict')}")

# Step 2: Now verify with all sources
print("\n2. Running multi-source verification...")
print("   (This takes 5-15 seconds as we check 4+ sources in parallel)")
r = requests.post(
    f"{BASE_URL}/verify/check/",
    json={"detection_id": detection_id}
)
data = r.json()
print(f"   Overall Verdict : {data.get('overall_verdict')}")
print(f"   Combined Score  : {data.get('combined_score')}/100")
print(f"   Sources Say Fake: {data.get('sources_say_fake')}")
print(f"   Sources Say Real: {data.get('sources_say_real')}")
print(f"   Summary: {data.get('source_summary')}")

# Related articles found
articles = data.get('related_articles', [])
if articles:
    print(f"\n   Related articles found: {len(articles)}")
    for a in articles[:3]:
        print(f"   - {a.get('title', 'N/A')[:60]}")
        print(f"     Source: {a.get('source', 'Unknown')}")



print("\n" + "="*50)
print("Testing Auth API")
print("="*50)

# Test Register
print("\n1. Testing Register...")
r = requests.post(f"{BASE_URL}/auth/register/", json={
    "email":     "testuser@fakeguard.com",
    "username":  "testuser",
    "password":  "testpass123",
    "password2": "testpass123",
    "full_name": "Test User"
})
if r.status_code == 201:
    data = r.json()
    token = data['tokens']['access']
    print(f"   Registered: {data['user']['username']}")
    print(f"   Token received: {token[:20]}...")
else:
    print(f"   Error: {r.json()}")
    token = None

# Test Login
print("\n2. Testing Login...")
r = requests.post(f"{BASE_URL}/auth/login/", json={
    "email":    "admin@test.com",
    "password": "admin1234"
})
if r.status_code == 200:
    data = r.json()
    admin_token = data['tokens']['access']
    print(f"   Logged in as: {data['user']['username']}")
    print(f"   Credibility Level: {data['user']['credibility_level']}")
else:
    print(f"   Login error: {r.json()}")
    admin_token = None

# Test Profile (requires auth)
if admin_token:
    print("\n3. Testing Profile...")
    r = requests.get(f"{BASE_URL}/auth/profile/",
        headers={"Authorization": f"Bearer {admin_token}"})
    data = r.json()
    print(f"   Profile: {data.get('username')} | Score: {data.get('credibility_score')}")

print("\nAuth API tests complete!")