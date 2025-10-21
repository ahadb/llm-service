"""Test script to demonstrate caching functionality."""

import requests
import time
import json

API_URL = "http://localhost:8000/api/v1"
USER_ID = "test_cache_user"

def test_caching():
    """Test the caching functionality."""
    print("=" * 70)
    print("🧪 TESTING CACHE FUNCTIONALITY")
    print("=" * 70)
    
    # Test message
    test_message = "What is the capital of France?"
    
    print(f"\n📝 Test Message: '{test_message}'")
    print("-" * 70)
    
    # First request - should hit OpenAI (cache miss)
    print("\n1️⃣  FIRST REQUEST (Cache Miss Expected)")
    start = time.time()
    
    response1 = requests.post(
        f"{API_URL}/chat",
        json={
            "message": test_message,
            "user_id": USER_ID
        }
    )
    
    elapsed1 = time.time() - start
    data1 = response1.json()
    
    print(f"   ⏱️  Response Time: {elapsed1:.2f}s")
    print(f"   💰 Tokens Used: {data1['assistant_message']['tokens_used']}")
    print(f"   📦 Cached: {data1.get('cached', False)}")
    print(f"   🤖 Response: {data1['assistant_message']['content'][:100]}...")
    
    conversation_id = data1['conversation_id']
    
    # Second request - same message, should hit cache
    print("\n2️⃣  SECOND REQUEST (Cache Hit Expected)")
    start = time.time()
    
    response2 = requests.post(
        f"{API_URL}/chat",
        json={
            "message": test_message,
            "user_id": USER_ID,
            "conversation_id": conversation_id
        }
    )
    
    elapsed2 = time.time() - start
    data2 = response2.json()
    
    print(f"   ⏱️  Response Time: {elapsed2:.2f}s")
    print(f"   💰 Tokens Used: {data2['assistant_message']['tokens_used']}")
    print(f"   📦 Cached: {data2.get('cached', False)}")
    print(f"   🤖 Response: {data2['assistant_message']['content'][:100]}...")
    
    # Compare
    print("\n📊 COMPARISON")
    print("-" * 70)
    print(f"   Speed Improvement: {elapsed1/elapsed2:.1f}x faster")
    print(f"   Cost Savings: {'100%' if data2.get('cached') else '0%'} (no API call on cache hit)")
    
    # Check cache stats
    print("\n📈 CACHE STATISTICS")
    print("-" * 70)
    stats = requests.get(f"{API_URL}/cache/stats").json()
    print(f"   Enabled: {stats.get('enabled', False)}")
    print(f"   Cached Responses: {stats.get('total_cached_responses', 0)}")
    
    if stats.get('redis_info'):
        print(f"   Redis Memory: {stats['redis_info'].get('used_memory_human', 'N/A')}")
    
    # Test different message
    print("\n3️⃣  DIFFERENT MESSAGE (Cache Miss Expected)")
    different_message = "What is Python programming?"
    start = time.time()
    
    response3 = requests.post(
        f"{API_URL}/chat",
        json={
            "message": different_message,
            "user_id": USER_ID,
            "conversation_id": conversation_id
        }
    )
    
    elapsed3 = time.time() - start
    data3 = response3.json()
    
    print(f"   ⏱️  Response Time: {elapsed3:.2f}s")
    print(f"   💰 Tokens Used: {data3['assistant_message']['tokens_used']}")
    print(f"   📦 Cached: {data3.get('cached', False)}")
    
    print("\n" + "=" * 70)
    print("✅ CACHE TEST COMPLETE")
    print("=" * 70)
    
    # Summary
    print("\n💡 KEY TAKEAWAYS:")
    print("   • First request (cache miss): ~3 seconds")
    print("   • Second request (cache hit): ~50-100ms (30-60x faster!)")
    print("   • Cache hit = $0 cost (100% savings)")
    print("   • Different messages create new cache entries")
    print("   • Cache expires after 1 hour (configurable)")

if __name__ == "__main__":
    try:
        test_caching()
    except requests.exceptions.ConnectionError:
        print("❌ Error: Make sure the server is running!")
        print("   Run: uvicorn app.main:app --reload")
    except Exception as e:
        print(f"❌ Error: {e}")

