"""
Social Media Watcher - Test Script

Test Twitter, Facebook, Instagram connectivity and posting

Usage:
    python -m watchers.test_social_watcher
"""

import os
import sys
from pathlib import Path
from datetime import datetime, timezone, timedelta

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from watchers.social_watcher import SocialMediaWatcher, SocialPlatform, PostStatus
from watchers.config import WatcherConfig


def load_env():
    """Load environment variables from .env file."""
    from dotenv import load_dotenv
    env_path = Path(__file__).parent.parent / '.env'
    load_dotenv(env_path)
    print(f"✓ Loaded .env from: {env_path}")


def test_twitter_connection(watcher: SocialMediaWatcher) -> bool:
    """Test Twitter API connection."""
    print("\n" + "="*60)
    print("🐦 TESTING TWITTER CONNECTION")
    print("="*60)
    
    # Check credentials
    bearer_token = os.getenv('TWITTER_BEARER_TOKEN', '')
    if not bearer_token:
        print("❌ TWITTER_BEARER_TOKEN not configured")
        return False
    
    print("✓ Twitter credentials found")
    
    # Initialize client
    watcher._init_twitter_client()
    
    if not watcher._twitter_client:
        print("❌ Failed to initialize Twitter client")
        return False
    
    print("✓ Twitter client initialized")
    
    # Test by fetching recent mentions
    try:
        watcher.brand_name = "test"
        posts = watcher._fetch_twitter_mentions()
        print(f"✓ Successfully fetched {len(posts)} tweets")
        return True
    except Exception as e:
        print(f"❌ Error fetching tweets: {e}")
        return False


def test_facebook_connection(watcher: SocialMediaWatcher) -> bool:
    """Test Facebook API connection."""
    print("\n" + "="*60)
    print("📘 TESTING FACEBOOK CONNECTION")
    print("="*60)
    
    # Check credentials
    access_token = os.getenv('FACEBOOK_ACCESS_TOKEN', '')
    page_id = os.getenv('FACEBOOK_PAGE_ID', '')
    
    if not access_token:
        print("❌ FACEBOOK_ACCESS_TOKEN not configured")
        return False
    
    if not page_id:
        print("❌ FACEBOOK_PAGE_ID not configured")
        return False
    
    print("✓ Facebook credentials found")
    
    # Initialize client
    watcher._init_facebook_client()
    
    if not watcher._facebook_client:
        print("❌ Failed to initialize Facebook client")
        return False
    
    print("✓ Facebook client initialized")
    
    # Test by getting page info
    try:
        import requests
        base_url = watcher._facebook_client['base_url']
        url = f"{base_url}/{page_id}"
        params = {
            'access_token': access_token,
            'fields': 'name,username,followers_count'
        }
        
        response = requests.get(url, params=params, timeout=30)
        
        if response.status_code == 200:
            page_data = response.json()
            print(f"✓ Connected to Facebook Page: {page_data.get('name', 'Unknown')}")
            print(f"   - Username: @{page_data.get('username', 'N/A')}")
            print(f"   - Followers: {page_data.get('followers_count', 'N/A')}")
            return True
        else:
            print(f"❌ Facebook API error: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing Facebook: {e}")
        return False


def test_instagram_connection(watcher: SocialMediaWatcher) -> bool:
    """Test Instagram API connection."""
    print("\n" + "="*60)
    print("📷 TESTING INSTAGRAM CONNECTION")
    print("="*60)
    
    # Check credentials
    access_token = os.getenv('INSTAGRAM_ACCESS_TOKEN', '')
    business_account_id = os.getenv('INSTAGRAM_BUSINESS_ACCOUNT_ID', '')
    
    if not access_token:
        print("❌ INSTAGRAM_ACCESS_TOKEN not configured")
        return False
    
    if not business_account_id:
        print("❌ INSTAGRAM_BUSINESS_ACCOUNT_ID not configured")
        return False
    
    print("✓ Instagram credentials found")
    
    # Initialize client
    watcher._init_instagram_client()
    
    if not watcher._instagram_client:
        print("❌ Failed to initialize Instagram client")
        return False
    
    print("✓ Instagram client initialized")
    
    # Test by getting account info
    try:
        import requests
        base_url = watcher._instagram_client['base_url']
        url = f"{base_url}/{business_account_id}"
        params = {
            'access_token': access_token,
            'fields': 'username,biography,followers_count,media_count'
        }
        
        response = requests.get(url, params=params, timeout=30)
        
        if response.status_code == 200:
            account_data = response.json()
            print(f"✓ Connected to Instagram Account: @{account_data.get('username', 'Unknown')}")
            print(f"   - Followers: {account_data.get('followers_count', 'N/A')}")
            print(f"   - Posts: {account_data.get('media_count', 'N/A')}")
            return True
        else:
            print(f"❌ Instagram API error: {response.status_code}")
            print(f"   Response: {response.text}")
            return False
            
    except Exception as e:
        print(f"❌ Error testing Instagram: {e}")
        return False


def test_create_scheduled_post(watcher: SocialMediaWatcher):
    """Test creating a scheduled post."""
    print("\n" + "="*60)
    print("📝 TESTING SCHEDULED POST CREATION")
    print("="*60)
    
    # Create a test post for each platform
    platforms = [
        (SocialPlatform.TWITTER, "🐦"),
        (SocialPlatform.FACEBOOK, "📘"),
        (SocialPlatform.INSTAGRAM, "📷"),
        (SocialPlatform.LINKEDIN, "💼"),
    ]
    
    for platform, emoji in platforms:
        post = watcher.create_scheduled_post(
            platform=platform,
            content=f"🚀 Test post from AI Employee - Gold Tier! {emoji}",
            hashtags=["TestPost", "AIEmployee", "GoldTier"],
            approval_required=True,
            scheduled_time=None
        )
        
        print(f"✓ Created {platform.value} post: {post.id}")
        print(f"   Status: {post.status.value}")
        print(f"   Content: {post.content[:50]}...")
    
    # Show pending approvals
    pending = watcher.get_pending_approvals()
    print(f"\n📋 Pending Approvals: {len(pending)}")
    for p in pending:
        print(f"   - {p.platform.value}: {p.id}")


def test_approve_and_publish(watcher: SocialMediaWatcher, platform_filter: str = None):
    """Test approving and publishing posts."""
    print("\n" + "="*60)
    print("✅ TESTING POST APPROVAL & PUBLISHING")
    print("="*60)
    
    pending = watcher.get_pending_approvals()
    
    if not pending:
        print("⚠️ No pending posts to approve")
        return
    
    for post in pending:
        if platform_filter and post.platform.value != platform_filter:
            continue
        
        print(f"\nApproving {post.platform.value} post: {post.id}")
        
        # Approve
        success = watcher.approve_post(post.id, approved_by="test_script")
        if not success:
            print(f"❌ Failed to approve post {post.id}")
            continue
        
        print(f"✓ Approved post {post.id}")
        
        # Publish (only if credentials are configured)
        print(f"⏳ Publishing to {post.platform.value}...")
        
        # For actual publishing, credentials must be configured
        # This will fail if credentials are not set up
        published = watcher.publish_post(post.id)
        
        if published:
            print(f"✓ Successfully published to {post.platform.value}")
        else:
            print(f"⚠️ Publishing failed (expected if credentials not configured)")
            print(f"   Post saved as DRAFT for later publishing")


def test_generate_summary(watcher: SocialMediaWatcher):
    """Test analytics summary generation."""
    print("\n" + "="*60)
    print("📊 TESTING ANALYTICS SUMMARY")
    print("="*60)
    
    summary = watcher.generate_summary()
    
    print(f"\n📈 Analytics Summary")
    print(f"   Period: {summary['period']['start']} to {summary['period']['end']}")
    print(f"   Total Posts Published: {summary['totals']['posts_published']}")
    print(f"   Scheduled: {summary['totals']['scheduled']}")
    print(f"   Pending Approval: {summary['totals']['pending_approval']}")
    
    for platform_key, data in summary['platforms'].items():
        print(f"\n   {platform_key.title()}:")
        print(f"      - Posts: {data['posts_published']}")
        print(f"      - Engagement: {data['total_engagement']}")


def test_generate_ceo_briefing(watcher: SocialMediaWatcher):
    """Test CEO briefing generation."""
    print("\n" + "="*60)
    print("👔 TESTING CEO BRIEFING GENERATION")
    print("="*60)
    
    briefing = watcher.generate_ceo_briefing()
    
    # Save to file
    briefing_path = Path(__file__).parent.parent / "Briefings" / "test_ceo_briefing.md"
    briefing_path.parent.mkdir(exist_ok=True)
    
    with open(briefing_path, 'w', encoding='utf-8') as f:
        f.write(briefing)
    
    print(f"✓ CEO Briefing generated")
    print(f"   Saved to: {briefing_path}")
    print(f"\n📄 Briefing Preview (first 500 chars):")
    print("-" * 60)
    print(briefing[:500])
    print("-" * 60)


def main():
    """Main test function."""
    print("\n" + "="*60)
    print("🧪 SOCIAL MEDIA WATCHER - GOLD TIER TEST")
    print("="*60)
    
    # Load environment
    load_env()
    
    # Create watcher
    config = WatcherConfig(
        name='social_test',
        poll_interval=60,
        batch_size=10,
        custom_settings={
            'platforms': ['twitter', 'facebook', 'instagram', 'linkedin'],
            'brand_name': 'Test Brand',
            'brand_handles': ['@testbrand'],
        }
    )
    
    watcher = SocialMediaWatcher(config)
    
    # Run tests
    tests = [
        ("Twitter Connection", lambda: test_twitter_connection(watcher)),
        ("Facebook Connection", lambda: test_facebook_connection(watcher)),
        ("Instagram Connection", lambda: test_instagram_connection(watcher)),
        ("Scheduled Post Creation", lambda: test_create_scheduled_post(watcher)),
        ("Analytics Summary", lambda: test_generate_summary(watcher)),
        ("CEO Briefing", lambda: test_generate_ceo_briefing(watcher)),
    ]
    
    results = {}
    
    for test_name, test_func in tests:
        try:
            print(f"\n▶️ Running: {test_name}")
            result = test_func()
            results[test_name] = result if isinstance(result, bool) else True
        except Exception as e:
            print(f"❌ Test failed: {e}")
            results[test_name] = False
    
    # Print summary
    print("\n" + "="*60)
    print("📋 TEST SUMMARY")
    print("="*60)
    
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    for test_name, result in results.items():
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{status} - {test_name}")
    
    print(f"\n📊 Results: {passed}/{total} tests passed ({passed/total*100:.1f}%)")
    
    # Cleanup
    watcher._cleanup()
    
    return passed == total


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
