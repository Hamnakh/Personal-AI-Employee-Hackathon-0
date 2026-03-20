"""
Quick Social Media API Test

Test individual platform connections
"""

import os
import requests
from pathlib import Path
from dotenv import load_dotenv

# Load environment
load_dotenv(Path(__file__).parent.parent / '.env')


def test_twitter():
    """Test Twitter API."""
    print("\n🐦 TWITTER API TEST")
    print("-" * 50)
    
    bearer_token = os.getenv('TWITTER_BEARER_TOKEN', '')
    
    if not bearer_token:
        print("❌ TWITTER_BEARER_TOKEN not set")
        return False
    
    # Test with users/me endpoint
    headers = {'Authorization': f'Bearer {bearer_token}'}
    response = requests.get(
        'https://api.twitter.com/2/users/me',
        headers=headers,
        timeout=10
    )
    
    if response.status_code == 200:
        user = response.json().get('data', {})
        print(f"✅ Connected to Twitter")
        print(f"   Username: @{user.get('username', 'N/A')}")
        print(f"   Name: {user.get('name', 'N/A')}")
        return True
    else:
        print(f"❌ Twitter API Error: {response.status_code}")
        print(f"   Response: {response.text}")
        return False


def test_facebook():
    """Test Facebook API."""
    print("\n📘 FACEBOOK API TEST")
    print("-" * 50)
    
    access_token = os.getenv('FACEBOOK_ACCESS_TOKEN', '')
    page_id = os.getenv('FACEBOOK_PAGE_ID', '')
    
    if not access_token:
        print("❌ FACEBOOK_ACCESS_TOKEN not set")
        return False
    
    if not page_id:
        print("❌ FACEBOOK_PAGE_ID not set")
        return False
    
    # Test page info
    url = f'https://graph.facebook.com/v18.0/{page_id}'
    params = {
        'access_token': access_token,
        'fields': 'name,username,followers_count'
    }
    
    response = requests.get(url, params=params, timeout=10)
    
    if response.status_code == 200:
        page = response.json()
        print(f"✅ Connected to Facebook Page")
        print(f"   Name: {page.get('name', 'N/A')}")
        print(f"   Username: @{page.get('username', 'N/A')}")
        print(f"   Followers: {page.get('followers_count', 'N/A')}")
        return True
    else:
        print(f"❌ Facebook API Error: {response.status_code}")
        print(f"   Response: {response.text}")
        return False


def test_instagram():
    """Test Instagram API."""
    print("\n📷 INSTAGRAM API TEST")
    print("-" * 50)
    
    access_token = os.getenv('INSTAGRAM_ACCESS_TOKEN', '')
    business_account_id = os.getenv('INSTAGRAM_BUSINESS_ACCOUNT_ID', '')
    
    if not access_token:
        print("❌ INSTAGRAM_ACCESS_TOKEN not set")
        return False
    
    if not business_account_id:
        print("❌ INSTAGRAM_BUSINESS_ACCOUNT_ID not set")
        return False
    
    # Test account info
    url = f'https://graph.facebook.com/v18.0/{business_account_id}'
    params = {
        'access_token': access_token,
        'fields': 'username,biography,followers_count,media_count'
    }
    
    response = requests.get(url, params=params, timeout=10)
    
    if response.status_code == 200:
        account = response.json()
        print(f"✅ Connected to Instagram Business Account")
        print(f"   Username: @{account.get('username', 'N/A')}")
        print(f"   Followers: {account.get('followers_count', 'N/A')}")
        print(f"   Posts: {account.get('media_count', 'N/A')}")
        return True
    else:
        print(f"❌ Instagram API Error: {response.status_code}")
        print(f"   Response: {response.text}")
        return False


def test_linkedin():
    """Test LinkedIn API."""
    print("\n💼 LINKEDIN API TEST")
    print("-" * 50)
    
    access_token = os.getenv('LINKEDIN_ACCESS_TOKEN', '')
    
    if not access_token:
        print("❌ LINKEDIN_ACCESS_TOKEN not set")
        return False
    
    # Test person info
    url = 'https://api.linkedin.com/v2/me'
    headers = {'Authorization': f'Bearer {access_token}'}
    
    response = requests.get(url, headers=headers, timeout=10)
    
    if response.status_code == 200:
        person = response.json()
        print(f"✅ Connected to LinkedIn")
        print(f"   Name: {person.get('localizedFirstName', '')} {person.get('localizedLastName', '')}")
        print(f"   ID: {person.get('id', 'N/A')}")
        return True
    else:
        print(f"❌ LinkedIn API Error: {response.status_code}")
        print(f"   Response: {response.text}")
        return False


def main():
    """Run all tests."""
    print("=" * 60)
    print("🧪 SOCIAL MEDIA API CONNECTION TEST")
    print("=" * 60)
    
    results = {
        'Twitter': test_twitter(),
        'Facebook': test_facebook(),
        'Instagram': test_instagram(),
        'LinkedIn': test_linkedin(),
    }
    
    print("\n" + "=" * 60)
    print("📊 TEST SUMMARY")
    print("=" * 60)
    
    for platform, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {platform}")
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    print(f"\nResults: {passed}/{total} platforms connected")
    
    return passed == total


if __name__ == '__main__':
    main()
