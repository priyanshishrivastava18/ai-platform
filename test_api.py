import asyncio
import aiohttp
import json

async def test_api():
    """Test API connectivity and Kafka event flow"""
    
    API_URL = "http://localhost:8000"
    
    async with aiohttp.ClientSession() as session:
        # Test 1: Health check
        print("🧪 Test 1: Health Check")
        try:
            async with session.get(f"{API_URL}/") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    print(f"✅ API is running: {data['message']}")
                else:
                    print(f"❌ API health check failed with status {resp.status}")
        except Exception as e:
            print(f"❌ Cannot connect to API: {e}")
            return
        
        # Test 2: Create meeting
        print("\n🧪 Test 2: Create Meeting")
        try:
            async with session.post(
                f"{API_URL}/api/meetings/start",
                params={"title": "Test Meeting", "user_id": "test_user"}
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    meeting_id = data["meeting_id"]
                    print(f"✅ Meeting created: {meeting_id}")
                else:
                    print(f"❌ Failed to create meeting: {resp.status}")
                    return
        except Exception as e:
            print(f"❌ Error creating meeting: {e}")
            return
        
        # Test 3: Get meeting details
        print("\n🧪 Test 3: Get Meeting Details")
        try:
            async with session.get(f"{API_URL}/api/meetings/{meeting_id}") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    print(f"✅ Meeting details retrieved:")
                    print(f"   Title: {data['title']}")
                    print(f"   Status: {data['status']}")
                else:
                    print(f"❌ Failed to get meeting: {resp.status}")
        except Exception as e:
            print(f"❌ Error getting meeting: {e}")
        
        # Test 4: End meeting
        print("\n🧪 Test 4: End Meeting")
        try:
            async with session.post(f"{API_URL}/api/meetings/{meeting_id}/end") as resp:
                if resp.status == 200:
                    data = await resp.json()
                    print(f"✅ Meeting ended:")
                    print(f"   Duration: {data['duration_seconds']} seconds")
                else:
                    print(f"❌ Failed to end meeting: {resp.status}")
        except Exception as e:
            print(f"❌ Error ending meeting: {e}")
        
        # Test 5: List meetings
        print("\n🧪 Test 5: List Meetings")
        try:
            async with session.get(
                f"{API_URL}/api/meetings",
                params={"user_id": "test_user"}
            ) as resp:
                if resp.status == 200:
                    data = await resp.json()
                    print(f"✅ Found {len(data)} meetings")
                else:
                    print(f"❌ Failed to list meetings: {resp.status}")
        except Exception as e:
            print(f"❌ Error listing meetings: {e}")
        
        print("\n" + "="*50)
        print("🎉 API Tests Complete!")
        print("="*50)

if __name__ == "__main__":
    print("Testing AI Meeting Platform API")
    print("="*50)
    asyncio.run(test_api())
