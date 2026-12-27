import requests

BASE = "http://localhost:8000/api/v1"

print("Testing Analytics API...")
print("=" * 40)

# Test 1 - Global Stats
r = requests.get(f"{BASE}/analytics/global/")
d = r.json()
print("Global Stats:")
print(f"  Total Checks : {d['total_checks']}")
print(f"  Fake         : {d['total_fake']}")
print(f"  Real         : {d['total_real']}")
print(f"  Fake Percent : {d['fake_percentage']}%")
print(f"  Avg Cred     : {d['avg_credibility']}/100")

# Test 2 - Distribution
print()
r = requests.get(f"{BASE}/analytics/distribution/")
d = r.json()
print("Verdict Distribution:")
print(f"  Counts : {d['counts']}")
print(f"  Total  : {d['total']}")

# Test 3 - Daily Trends
print()
r = requests.get(f"{BASE}/analytics/trends/daily/?days=7")
d = r.json()
print(f"Daily Trends: {len(d)} days of data")
for day in d[-3:]:
    print(f"  {day['date']} → total:{day['total']} fake:{day['fake']} real:{day['real']}")

# Test 4 - Trending Topics
print()
r = requests.get(f"{BASE}/analytics/trending/")
d = r.json()
print(f"Trending Topics: {len(d)} topics found")
for t in d[:3]:
    print(f"  {t['keyword']} → {t['fake_count']} fake articles")

# Test 5 - Sources
print()
r = requests.get(f"{BASE}/analytics/sources/")
d = r.json()
print(f"Source Stats: {len(d)} sources tracked")
for s in d[:3]:
    print(f"  {s['domain']} → {s['avg_credibility']}/100 credibility")

print()
print("=" * 40)
print("Analytics API working!")