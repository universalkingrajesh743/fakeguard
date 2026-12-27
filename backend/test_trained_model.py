from ml_models.predictor import FakeNewsPredictor

print("Loading trained model...")
p = FakeNewsPredictor()
p.load()
print("Model loaded!\n")

# Test cases
tests = [
    {
        "text":  "SHOCKING: Scientists PROVE vaccines cause autism! Government hiding the TRUTH from you!!!",
        "title": "Vaccine Conspiracy EXPOSED",
        "expected": "FAKE"
    },
    {
        "text":  "The Reserve Bank of India kept interest rates unchanged at 6.5% citing inflation concerns.",
        "title": "RBI holds repo rate steady at 6.5%",
        "expected": "REAL"
    },
    {
        "text":  "NASA faked the moon landing in 1969. Stanley Kubrick filmed it in a studio. DEEP STATE!",
        "title": "Moon Landing Was Fake",
        "expected": "FAKE"
    },
    {
        "text":  "India's GDP grew by 7.2% in the third quarter according to the Ministry of Statistics.",
        "title": "India GDP grows 7.2% in Q3",
        "expected": "REAL"
    },
    {
        "text":  "Bill Gates is using COVID vaccines to implant microchips to track and control the population worldwide",
        "title": "Bill Gates Microchip Vaccine",
        "expected": "FAKE"
    },
]

print("="*60)
print("TESTING TRAINED MODEL ACCURACY")
print("="*60)

correct = 0
for i, test in enumerate(tests, 1):
    result = p.predict(
        text=test["text"],
        title=test["title"]
    )
    is_correct = result.verdict == test["expected"]
    if is_correct:
        correct += 1

    status = "✅ CORRECT" if is_correct else "❌ WRONG"
    print(f"\nTest {i}: {status}")
    print(f"  Expected   : {test['expected']}")
    print(f"  Got        : {result.verdict}")
    print(f"  Confidence : {result.confidence:.0%}")
    print(f"  Credibility: {result.credibility_score}/100")

print("\n" + "="*60)
print(f"Score: {correct}/{len(tests)} correct ({correct/len(tests)*100:.0f}%)")
print("="*60)

if correct >= 4:
    print("Model is working well!")
else:
    print("Model needs more training - try more epochs")