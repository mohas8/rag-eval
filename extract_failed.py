import json

# Load the test report
with open('banglarag_test_report_20251127_013238.json', encoding='utf-8') as f:
    data = json.load(f)

# Extract failed tests
failed_tests = [t for t in data['detailed_results'] if not t['equivalent']]

print(f"Total Failed Tests: {len(failed_tests)}\n")
print("="*80)

for i, test in enumerate(failed_tests, 1):
    print(f"\n{i}. TEST ID: {test['test_id']} ({test['language'].upper()})")
    print(f"   Question: {test['question']}")
    print(f"   Expected: {test['expected_answer']}")
    print(f"   Actual: {test['actual_answer'][:200]}...")
    print(f"   Reason: {test['explanation'][:200]}...")
    print(f"   Confidence: {test['confidence']}")
    print("-"*80)
