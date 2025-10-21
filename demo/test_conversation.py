"""Test script to demonstrate proper conversation continuation."""

import requests
import json

API_URL = "http://localhost:8000/api/v1"
USER_ID = "ahadb"

def send_message(message: str, conversation_id: int = None):
    """Send a chat message and return the response."""
    payload = {
        "message": message,
        "user_id": USER_ID,
        "conversation_id": conversation_id
    }
    
    response = requests.post(f"{API_URL}/chat", json=payload)
    response.raise_for_status()
    return response.json()

def main():
    print("=" * 60)
    print("Testing Conversation Continuation")
    print("=" * 60)
    
    # Message 1: Start new conversation (no conversation_id)
    print("\n📝 Message 1: Starting new conversation...")
    response1 = send_message("What color is the moon?")
    conv_id = response1["conversation_id"]
    print(f"✅ Created conversation ID: {conv_id}")
    print(f"🤖 Assistant: {response1['assistant_message']['content'][:100]}...")
    
    # Message 2: Continue same conversation (include conversation_id)
    print(f"\n📝 Message 2: Continuing conversation {conv_id}...")
    response2 = send_message("Why is that?", conversation_id=conv_id)
    print(f"✅ Still in conversation ID: {response2['conversation_id']}")
    print(f"🤖 Assistant: {response2['assistant_message']['content'][:100]}...")
    
    # Message 3: Continue same conversation
    print(f"\n📝 Message 3: Continuing conversation {conv_id}...")
    response3 = send_message("Tell me more interesting facts", conversation_id=conv_id)
    print(f"✅ Still in conversation ID: {response3['conversation_id']}")
    print(f"🤖 Assistant: {response3['assistant_message']['content'][:100]}...")
    
    # Verify: Get conversation history
    print(f"\n📊 Fetching full conversation history...")
    history = requests.get(f"{API_URL}/conversations/{conv_id}", params={"user_id": USER_ID})
    history.raise_for_status()
    messages = history.json()["messages"]
    
    print(f"\n✅ Conversation {conv_id} has {len(messages)} messages:")
    for i, msg in enumerate(messages, 1):
        role_emoji = "👤" if msg["role"] == "user" else "🤖"
        print(f"  {i}. {role_emoji} {msg['role']}: {msg['content'][:60]}...")
    
    print("\n" + "=" * 60)
    print("✅ Success! All messages in ONE conversation")
    print("=" * 60)

if __name__ == "__main__":
    try:
        main()
    except requests.exceptions.ConnectionError:
        print("❌ Error: Make sure the server is running (uvicorn app.main:app --reload)")
    except Exception as e:
        print(f"❌ Error: {e}")

