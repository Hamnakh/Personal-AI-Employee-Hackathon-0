"""
Social Media Watcher - Gold Tier

Monitors multiple social media platforms for mentions, engagement, and trends.
Creates action items for:
- Brand mentions requiring response
- Negative sentiment posts
- Influencer engagement opportunities
- Trending topics relevant to business

Gold Tier Features:
- Auto-posting to Twitter, Facebook, Instagram, LinkedIn
- Summary/Analytics generation
- Human-in-the-loop approval workflow
- Scheduled posts with draft/approval states
"""

import os
import re
import time
import json
import requests
from datetime import datetime, timezone, timedelta
from typing import Any, Dict, List, Optional, Set
from dataclasses import dataclass, field
from enum import Enum

from .base_watcher import BaseWatcher, ActionItem
from .config import WatcherConfig


class SocialPlatform(Enum):
    """Supported social media platforms."""
    TWITTER = "twitter"
    LINKEDIN = "linkedin"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    REDDIT = "reddit"


class PostStatus(Enum):
    """Status of a scheduled/draft post."""
    DRAFT = "draft"
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    SCHEDULED = "scheduled"
    PUBLISHED = "published"
    FAILED = "failed"
    REJECTED = "rejected"


@dataclass
class SocialPost:
    """Represents a social media post or mention."""
    id: str
    platform: SocialPlatform
    post_type: str  # mention, comment, post, reply, share
    author: str
    author_handle: str
    content: str
    url: str
    timestamp: Optional[str] = None
    engagement: Dict[str, int] = field(default_factory=dict)
    sentiment: str = 'neutral'  # positive, neutral, negative
    is_verified: bool = False
    follower_count: int = 0
    in_reply_to: Optional[str] = None
    media: List[str] = field(default_factory=list)
    hashtags: List[str] = field(default_factory=list)
    mentions: List[str] = field(default_factory=list)
    raw_data: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ScheduledPost:
    """Represents a post to be published (Gold Tier - Auto Posting)."""
    id: str
    platform: SocialPlatform
    content: str
    status: PostStatus = PostStatus.DRAFT
    scheduled_time: Optional[str] = None
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    published_at: Optional[str] = None
    media: List[str] = field(default_factory=list)
    hashtags: List[str] = field(default_factory=list)
    approval_required: bool = True
    approved_by: Optional[str] = None
    approved_at: Optional[str] = None
    error_message: Optional[str] = None
    metrics: Dict[str, Any] = field(default_factory=dict)


class SocialMediaWatcher(BaseWatcher):
    """Watcher for social media platforms."""
    
    # Sentiment keywords
    SENTIMENT_KEYWORDS = {
        'positive': [
            'love', 'amazing', 'great', 'excellent', 'awesome', 'fantastic',
            'wonderful', 'best', 'happy', 'satisfied', 'recommend', 'perfect',
        ],
        'negative': [
            'hate', 'terrible', 'awful', 'worst', 'horrible', 'disappointed',
            'frustrated', 'angry', 'broken', 'failed', 'issue', 'problem',
            'complaint', 'refund', 'cancel', 'poor', 'bad',
        ],
    }
    
    # Priority indicators
    PRIORITY_INDICATORS = {
        'critical': ['urgent', 'emergency', 'legal', 'lawsuit', 'threat'],
        'high': ['complaint', 'angry', 'viral', 'influencer', 'press', 'media'],
        'medium': ['question', 'help', 'issue', 'problem', 'feedback'],
        'low': ['thanks', 'great', 'love', 'mention'],
    }
    
    def __init__(self, config: Optional[WatcherConfig] = None):
        if config is None:
            config = WatcherConfig(
                name='social',
                poll_interval=float(os.getenv('SOCIAL_POLL_INTERVAL', '300')),
                batch_size=int(os.getenv('SOCIAL_BATCH_SIZE', '50')),
                rate_limit_config={
                    'calls_per_minute': 30,
                    'calls_per_hour': 500,
                    'burst_size': 10,
                },
                custom_settings={
                    'platforms': os.getenv('SOCIAL_PLATFORMS', 'twitter,linkedin').split(','),
                    'monitor_mentions': os.getenv('SOCIAL_MONITOR_MENTIONS', 'true').lower() == 'true',
                    'monitor_keywords': os.getenv('SOCIAL_KEYWORDS', '').split(','),
                    'brand_name': os.getenv('SOCIAL_BRAND_NAME', ''),
                    'brand_handles': os.getenv('SOCIAL_BRAND_HANDLES', '').split(','),
                    'ignore_handles': os.getenv('SOCIAL_IGNORE_HANDLES', '').split(','),
                    'min_engagement_threshold': int(os.getenv('SOCIAL_MIN_ENGAGEMENT', '0')),
                }
            )
        
        super().__init__(config)
        
        # Platform configurations
        self.platforms: List[SocialPlatform] = []
        for platform_str in self.config.custom_settings.get('platforms', []):
            try:
                self.platforms.append(SocialPlatform(platform_str.strip().lower()))
            except ValueError:
                self.logger.warning(f"Unknown platform: {platform_str}")
        
        # Brand information
        self.brand_name = self.config.custom_settings.get('brand_name', '')
        self.brand_handles = self.config.custom_settings.get('brand_handles', [])
        self.monitor_keywords = self.config.custom_settings.get('monitor_keywords', [])
        self.ignore_handles = set(self.config.custom_settings.get('ignore_handles', []))
        
        # API clients (lazy initialization)
        self._twitter_client = None
        self._linkedin_client = None
        self._facebook_client = None
        self._instagram_client = None
        
        # Track processed posts
        self._processed_ids: Set[str] = set()
        state = self._load_state()
        self._processed_ids = set(state.get('processed_post_ids', []))
        
        if len(self._processed_ids) > 10000:
            self._processed_ids = set(list(self._processed_ids)[-10000:])
        
        # Scheduled posts queue (Gold Tier - Auto Posting)
        self._scheduled_posts: Dict[str, ScheduledPost] = {}
        self._load_scheduled_posts()
        
        # Analytics storage
        self._analytics_data: Dict[str, Any] = state.get('analytics_data', {})
    
    def _init_twitter_client(self):
        """Initialize Twitter API v2 client."""
        try:
            import tweepy
            
            bearer_token = os.getenv('TWITTER_BEARER_TOKEN', '')
            api_key = os.getenv('TWITTER_API_KEY', '')
            api_secret = os.getenv('TWITTER_API_SECRET', '')
            access_token = os.getenv('TWITTER_ACCESS_TOKEN', '')
            access_secret = os.getenv('TWITTER_ACCESS_SECRET', '')
            
            if bearer_token:
                self._twitter_client = tweepy.Client(
                    bearer_token=bearer_token,
                    consumer_key=api_key,
                    consumer_secret=api_secret,
                    access_token=access_token,
                    access_token_secret=access_secret,
                    wait_on_rate_limit=True
                )
                self.logger.info("Twitter client initialized")
            else:
                self.logger.warning("Twitter credentials not configured")
                
        except ImportError:
            self.logger.warning("tweepy not installed. Twitter monitoring disabled.")
        except Exception as e:
            self.logger.error(f"Failed to initialize Twitter client: {e}")
    
    def _init_linkedin_client(self):
        """Initialize LinkedIn API client."""
        try:
            import requests
            
            access_token = os.getenv('LINKEDIN_ACCESS_TOKEN', '')
            if access_token:
                self._linkedin_client = {
                    'access_token': access_token,
                    'base_url': 'https://api.linkedin.com/v2',
                }
                self.logger.info("LinkedIn client initialized")
            else:
                self.logger.warning("LinkedIn credentials not configured")
                
        except Exception as e:
            self.logger.error(f"Failed to initialize LinkedIn client: {e}")
    
    def _analyze_sentiment(self, text: str) -> str:
        """Analyze sentiment of text."""
        text_lower = text.lower()
        
        positive_count = sum(1 for word in self.SENTIMENT_KEYWORDS['positive'] if word in text_lower)
        negative_count = sum(1 for word in self.SENTIMENT_KEYWORDS['negative'] if word in text_lower)
        
        if negative_count > positive_count:
            return 'negative'
        elif positive_count > negative_count:
            return 'positive'
        
        # Check for negation patterns
        negation_patterns = [
            r"not\s+(good|great|happy|satisfied|working)",
            r"can't|cannot|won't|wouldn't|shouldn't",
            r"no\s+(thanks|interest|way)",
        ]
        for pattern in negation_patterns:
            if re.search(pattern, text_lower):
                return 'negative'
        
        return 'neutral'
    
    def _classify_priority(self, post: SocialPost) -> str:
        """Classify post priority."""
        text = f"{post.content}".lower()
        
        # Check for priority indicators
        for priority, indicators in self.PRIORITY_INDICATORS.items():
            if any(indicator in text for indicator in indicators):
                return priority
        
        # High engagement posts are higher priority
        total_engagement = sum(post.engagement.values())
        if total_engagement > 1000:
            return 'high'
        elif total_engagement > 100:
            return 'medium'
        
        # Verified accounts or influencers
        if post.is_verified or post.follower_count > 10000:
            return 'high'
        
        # Negative sentiment needs attention
        if post.sentiment == 'negative':
            return 'high'
        
        # Questions need response
        if '?' in post.content:
            return 'medium'
        
        return 'low'
    
    def _fetch_twitter_mentions(self) -> List[SocialPost]:
        """Fetch Twitter mentions."""
        posts = []
        
        if not self._twitter_client:
            self._init_twitter_client()
        
        if not self._twitter_client:
            return posts
        
        try:
            # Build search query
            query_parts = []
            
            # Brand mentions
            for handle in self.brand_handles:
                if handle:
                    query_parts.append(f"@{handle}")
            
            # Brand name mentions
            if self.brand_name:
                query_parts.append(f'"{self.brand_name}"')
            
            # Keywords
            for keyword in self.monitor_keywords:
                if keyword:
                    query_parts.append(keyword)
            
            if not query_parts:
                return posts
            
            query = " OR ".join(query_parts)
            query += " -is:retweet"  # Exclude retweets
            
            # Fetch tweets
            tweets = self._twitter_client.search_recent_tweets(
                query=query,
                max_results=min(self.config.batch_size, 100),
                tweet_fields=[
                    'created_at', 'author_id', 'text', 'public_metrics',
                    'conversation_id', 'in_reply_to_user_id', 'entities'
                ],
                user_fields=['username', 'name', 'verified', 'public_metrics'],
                expansions=['author_id']
            )
            
            if not tweets.data:
                return posts
            
            # Process tweets
            users = {u.id: u for u in tweets.includes.get('users', [])}
            
            for tweet in tweets.data:
                if tweet.id in self._processed_ids:
                    continue
                
                author = users.get(tweet.author_id)
                if not author:
                    continue
                
                # Skip own posts
                if author.username in self.brand_handles:
                    continue
                
                # Skip ignored handles
                if author.username in self.ignore_handles:
                    continue
                
                # Extract hashtags and mentions
                hashtags = []
                mentions = []
                if tweet.entities:
                    hashtags = [tag['tag'] for tag in tweet.entities.get('hashtags', [])]
                    mentions = [mention['username'] for mention in tweet.entities.get('mentions', [])]
                
                post = SocialPost(
                    id=tweet.id,
                    platform=SocialPlatform.TWITTER,
                    post_type='mention',
                    author=author.name,
                    author_handle=f"@{author.username}",
                    content=tweet.text,
                    url=f"https://twitter.com/{author.username}/status/{tweet.id}",
                    timestamp=tweet.created_at.isoformat() if tweet.created_at else None,
                    engagement={
                        'likes': tweet.public_metrics.get('like_count', 0),
                        'retweets': tweet.public_metrics.get('retweet_count', 0),
                        'replies': tweet.public_metrics.get('reply_count', 0),
                        'quotes': tweet.public_metrics.get('quote_count', 0),
                    },
                    sentiment=self._analyze_sentiment(tweet.text),
                    is_verified=author.verified,
                    follower_count=author.public_metrics.get('followers_count', 0),
                    hashtags=hashtags,
                    mentions=mentions,
                    raw_data={
                        'tweet': tweet.data,
                        'author': author.data,
                    }
                )
                
                posts.append(post)
            
        except Exception as e:
            self.logger.error(f"Failed to fetch Twitter mentions: {e}")
        
        return posts
    
    def _fetch_linkedin_mentions(self) -> List[SocialPost]:
        """Fetch LinkedIn mentions."""
        posts = []
        
        if not self._linkedin_client:
            self._init_linkedin_client()
        
        if not self._linkedin_client:
            return posts
        
        try:
            import requests
            
            access_token = self._linkedin_client['access_token']
            base_url = self._linkedin_client['base_url']
            
            # Search for company mentions
            headers = {
                'Authorization': f'Bearer {access_token}',
                'X-Restli-Protocol-Version': '2.0.0',
            }
            
            # Note: LinkedIn API requires specific permissions and setup
            # This is a simplified example
            params = {
                'q': 'search',
                'keywords': self.brand_name,
                'count': min(self.config.batch_size, 50),
            }
            
            response = requests.get(
                f"{base_url}/socialActions",
                headers=headers,
                params=params,
                timeout=30
            )
            
            if response.status_code == 200:
                data = response.json()
                for item in data.get('elements', []):
                    post = self._parse_linkedin_post(item)
                    if post and post.id not in self._processed_ids:
                        posts.append(post)
            
        except Exception as e:
            self.logger.error(f"Failed to fetch LinkedIn mentions: {e}")
        
        return posts
    
    def _parse_linkedin_post(self, data: Dict[str, Any]) -> Optional[SocialPost]:
        """Parse LinkedIn post data."""
        try:
            # Simplified parsing - actual implementation depends on API response
            return SocialPost(
                id=data.get('id', ''),
                platform=SocialPlatform.LINKEDIN,
                post_type='mention',
                author=data.get('actor', {}).get('name', 'Unknown'),
                author_handle=data.get('actor', {}).get('vanityName', ''),
                content=data.get('text', {}).get('text', ''),
                url=data.get('permalink', ''),
                timestamp=data.get('created', {}).get('time'),
                engagement=data.get('specificContent', {}).get('engagement', {}),
                raw_data=data,
            )
        except Exception as e:
            self.logger.debug(f"Failed to parse LinkedIn post: {e}")
            return None
    
    def _fetch_reddit_mentions(self) -> List[SocialPost]:
        """Fetch Reddit mentions."""
        posts = []
        
        try:
            import praw
            
            reddit = praw.Reddit(
                client_id=os.getenv('REDDIT_CLIENT_ID', ''),
                client_secret=os.getenv('REDDIT_CLIENT_SECRET', ''),
                user_agent=os.getenv('REDDIT_USER_AGENT', 'SocialWatcher/1.0'),
            )
            
            # Search for brand mentions
            search_terms = [self.brand_name] + self.brand_handles + self.monitor_keywords
            search_terms = [t for t in search_terms if t]
            
            if not search_terms:
                return posts
            
            for term in search_terms[:5]:  # Limit search terms
                try:
                    for submission in reddit.subreddit('all').search(term, limit=10):
                        if submission.id in self._processed_ids:
                            continue
                        
                        post = SocialPost(
                            id=submission.id,
                            platform=SocialPlatform.REDDIT,
                            post_type='post',
                            author=submission.author.name if submission.author else 'deleted',
                            author_handle=f"u/{submission.author.name}" if submission.author else '',
                            content=submission.selftext or submission.title,
                            url=submission.url,
                            timestamp=datetime.fromtimestamp(submission.created_utc, tz=timezone.utc).isoformat(),
                            engagement={
                                'upvotes': submission.score,
                                'comments': submission.num_comments,
                                'awards': submission.total_awards_received,
                            },
                            sentiment=self._analyze_sentiment(submission.selftext or submission.title),
                            raw_data={'submission': submission.__dict__},
                        )
                        posts.append(post)
                        
                except Exception as e:
                    self.logger.debug(f"Error searching Reddit for '{term}': {e}")
                    
        except ImportError:
            self.logger.debug("praw not installed. Reddit monitoring disabled.")
        except Exception as e:
            self.logger.error(f"Failed to fetch Reddit mentions: {e}")
        
        return posts
    
    def _needs_action(self, post: SocialPost) -> bool:
        """Determine if post requires action."""
        # Skip if already processed
        if post.id in self._processed_ids:
            return False
        
        # Skip posts from brand accounts
        if post.author_handle in self.brand_handles:
            return False
        
        # Skip ignored handles
        if post.author_handle in self.ignore_handles:
            return False
        
        # Check engagement threshold
        min_engagement = self.config.custom_settings.get('min_engagement_threshold', 0)
        total_engagement = sum(post.engagement.values())
        if total_engagement < min_engagement:
            # Still process direct mentions
            if post.post_type != 'mention' and self.brand_name not in post.content:
                return False
        
        # Negative sentiment needs attention
        if post.sentiment == 'negative':
            return True
        
        # Direct mentions need attention
        if post.post_type == 'mention':
            return True
        
        # Questions need response
        if '?' in post.content:
            return True
        
        # High engagement posts
        if total_engagement > 100:
            return True
        
        return False
    
    @BaseWatcher.with_retry
    @BaseWatcher.with_rate_limit
    def _poll(self) -> List[Dict[str, Any]]:
        """Poll social media platforms for mentions."""
        all_posts: List[SocialPost] = []
        
        if SocialPlatform.TWITTER in self.platforms:
            twitter_posts = self._fetch_twitter_mentions()
            all_posts.extend(twitter_posts)
            self.logger.debug(f"Found {len(twitter_posts)} Twitter posts")
        
        if SocialPlatform.LINKEDIN in self.platforms:
            linkedin_posts = self._fetch_linkedin_mentions()
            all_posts.extend(linkedin_posts)
            self.logger.debug(f"Found {len(linkedin_posts)} LinkedIn posts")
        
        if SocialPlatform.REDDIT in self.platforms:
            reddit_posts = self._fetch_reddit_mentions()
            all_posts.extend(reddit_posts)
            self.logger.debug(f"Found {len(reddit_posts)} Reddit posts")
        
        # Filter posts that need action
        return [
            {'post': post} for post in all_posts
            if self._needs_action(post)
        ]
    
    def _process_item(self, item: Dict[str, Any]) -> Optional[ActionItem]:
        """Process social post and create action if needed."""
        post: SocialPost = item.get('post')
        
        if not post:
            return None
        
        # Classify priority
        priority = self._classify_priority(post)
        
        # Generate action ID
        action_id = self._generate_action_id({'id': post.id, 'platform': post.platform.value})
        
        # Build title
        platform_emoji = {
            SocialPlatform.TWITTER: '🐦',
            SocialPlatform.LINKEDIN: '💼',
            SocialPlatform.FACEBOOK: '📘',
            SocialPlatform.INSTAGRAM: '📷',
            SocialPlatform.REDDIT: '🤖',
        }
        emoji = platform_emoji.get(post.platform, '📱')
        
        sentiment_emoji = {
            'positive': '😊',
            'neutral': '😐',
            'negative': '😠',
        }
        sentiment_icon = sentiment_emoji.get(post.sentiment, '')
        
        title = f"{emoji} {post.platform.value.title()}: {post.author_handle} {sentiment_icon}"
        
        # Build description
        description = f"**{post.post_type.title()}** from {post.author} ({post.author_handle})\n\n"
        description += f"{post.content[:500]}" if len(post.content) > 500 else f"{post.content}"
        
        if post.engagement:
            description += f"\n\n**Engagement:** "
            desc_parts = []
            if post.engagement.get('likes'):
                desc_parts.append(f"❤️ {post.engagement['likes']}")
            if post.engagement.get('retweets') or post.engagement.get('shares'):
                desc_parts.append(f"🔄 {post.engagement.get('retweets') or post.engagement.get('shares')}")
            if post.engagement.get('comments') or post.engagement.get('replies'):
                desc_parts.append(f"💬 {post.engagement.get('comments') or post.engagement.get('replies')}")
            description += " | ".join(desc_parts)
        
        # Build tags
        tags = [
            'social',
            post.platform.value,
            post.post_type,
            f"sentiment:{post.sentiment}",
        ]
        if post.is_verified:
            tags.append('verified')
        if post.hashtags:
            tags.extend([f"#{h}" for h in post.hashtags[:5]])
        
        # Create action item
        action = ActionItem(
            id=action_id,
            source='social_media',
            source_type='social_post',
            title=title,
            description=description,
            priority=priority,
            created_at=post.timestamp or datetime.now(timezone.utc).isoformat(),
            metadata={
                'post_id': post.id,
                'platform': post.platform.value,
                'post_type': post.post_type,
                'author': post.author,
                'author_handle': post.author_handle,
                'sentiment': post.sentiment,
                'is_verified': post.is_verified,
                'follower_count': post.follower_count,
                'engagement': post.engagement,
                'url': post.url,
                'hashtags': post.hashtags,
                'mentions': post.mentions,
            },
            tags=tags,
            raw_data=post.raw_data,
        )
        
        # Mark as processed
        self._processed_ids.add(post.id)
        
        return action
    
    def _cleanup(self):
        """Cleanup resources."""
        self._save_state({
            'processed_post_ids': list(self._processed_ids),
            'last_poll': self.metrics.last_poll_time,
            'items_processed': self.metrics.items_processed,
            'scheduled_posts': self._serialize_scheduled_posts(),
            'analytics_data': self._analytics_data,
        })
        self.logger.info(f"Cleanup complete. Tracked {len(self._processed_ids)} processed posts")

    def post_reply(self, platform: SocialPlatform, post_id: str, content: str) -> bool:
        """Post a reply to a social media post."""
        try:
            if platform == SocialPlatform.TWITTER and self._twitter_client:
                self._twitter_client.create_tweet(
                    text=content,
                    in_reply_to_tweet_id=post_id
                )
                self.logger.info(f"Replied to Twitter post {post_id}")
                return True

            # Add other platform implementations as needed
            self.logger.warning(f"Reply not implemented for platform: {platform}")
            return False

        except Exception as e:
            self.logger.error(f"Failed to post reply: {e}")
            return False

    # ========================================================================
    # GOLD TIER FEATURES - Auto Posting, Approval Workflow, Analytics
    # ========================================================================

    # -------------------------
    # Facebook/Instagram Client Initialization
    # -------------------------

    def _init_facebook_client(self):
        """Initialize Facebook Graph API client."""
        try:
            import requests

            access_token = os.getenv('FACEBOOK_ACCESS_TOKEN', '')
            page_id = os.getenv('FACEBOOK_PAGE_ID', '')

            if access_token and page_id:
                self._facebook_client = {
                    'access_token': access_token,
                    'page_id': page_id,
                    'base_url': 'https://graph.facebook.com/v18.0',
                }
                self.logger.info("Facebook client initialized")
            else:
                self.logger.warning("Facebook credentials not configured")

        except Exception as e:
            self.logger.error(f"Failed to initialize Facebook client: {e}")

    def _init_instagram_client(self):
        """Initialize Instagram Graph API client (Business/Creator accounts)."""
        try:
            import requests

            access_token = os.getenv('INSTAGRAM_ACCESS_TOKEN', '')
            instagram_business_account_id = os.getenv('INSTAGRAM_BUSINESS_ACCOUNT_ID', '')

            if access_token and instagram_business_account_id:
                self._instagram_client = {
                    'access_token': access_token,
                    'business_account_id': instagram_business_account_id,
                    'base_url': 'https://graph.facebook.com/v18.0',
                }
                self.logger.info("Instagram client initialized")
            else:
                self.logger.warning("Instagram credentials not configured")

        except Exception as e:
            self.logger.error(f"Failed to initialize Instagram client: {e}")

    # -------------------------
    # Scheduled Posts Management (Gold Tier - Auto Posting)
    # -------------------------

    def _load_scheduled_posts(self):
        """Load scheduled posts from state file."""
        state = self._load_state()
        saved_posts = state.get('scheduled_posts', [])
        for post_data in saved_posts:
            try:
                post = ScheduledPost(**post_data)
                self._scheduled_posts[post.id] = post
            except Exception as e:
                self.logger.error(f"Failed to load scheduled post: {e}")

    def _serialize_scheduled_posts(self) -> List[Dict]:
        """Serialize scheduled posts for storage."""
        return [
            {
                'id': post.id,
                'platform': post.platform.value,
                'content': post.content,
                'status': post.status.value,
                'scheduled_time': post.scheduled_time,
                'created_at': post.created_at,
                'published_at': post.published_at,
                'media': post.media,
                'hashtags': post.hashtags,
                'approval_required': post.approval_required,
                'approved_by': post.approved_by,
                'approved_at': post.approved_at,
                'error_message': post.error_message,
                'metrics': post.metrics,
            }
            for post in self._scheduled_posts.values()
        ]

    def create_scheduled_post(
        self,
        platform: SocialPlatform,
        content: str,
        scheduled_time: Optional[str] = None,
        media: Optional[List[str]] = None,
        hashtags: Optional[List[str]] = None,
        approval_required: bool = True,
    ) -> ScheduledPost:
        """
        Create a new scheduled post (Gold Tier - Auto Posting).

        Args:
            platform: Target social media platform
            content: Post content/text
            scheduled_time: ISO format datetime for scheduled publishing
            media: List of media URLs (images/videos)
            hashtags: List of hashtags
            approval_required: Whether human approval is needed before posting

        Returns:
            ScheduledPost object
        """
        import uuid

        post_id = str(uuid.uuid4())

        # Determine initial status
        if approval_required:
            status = PostStatus.PENDING_APPROVAL
        elif scheduled_time:
            status = PostStatus.SCHEDULED
        else:
            status = PostStatus.DRAFT

        post = ScheduledPost(
            id=post_id,
            platform=platform,
            content=content,
            status=status,
            scheduled_time=scheduled_time,
            media=media or [],
            hashtags=hashtags or [],
            approval_required=approval_required,
        )

        self._scheduled_posts[post_id] = post
        self.logger.info(f"Created scheduled post {post_id} for {platform.value}")

        return post

    def approve_post(self, post_id: str, approved_by: str = "human") -> bool:
        """
        Approve a pending post (Human-in-the-loop).

        Args:
            post_id: ID of the post to approve
            approved_by: Name/ID of the approver

        Returns:
            True if approval was successful
        """
        if post_id not in self._scheduled_posts:
            self.logger.error(f"Post {post_id} not found")
            return False

        post = self._scheduled_posts[post_id]

        if post.status != PostStatus.PENDING_APPROVAL:
            self.logger.warning(f"Post {post_id} is not pending approval (status: {post.status.value})")
            return False

        post.status = PostStatus.APPROVED
        post.approved_by = approved_by
        post.approved_at = datetime.now(timezone.utc).isoformat()

        # If scheduled time is in the past or not set, publish immediately
        if post.scheduled_time is None:
            try:
                scheduled_dt = datetime.fromisoformat(post.scheduled_time.replace('Z', '+00:00'))
                if scheduled_dt <= datetime.now(timezone.utc):
                    return self.publish_post(post_id)
            except:
                return self.publish_post(post_id)

        self.logger.info(f"Post {post_id} approved by {approved_by}")
        return True

    def reject_post(self, post_id: str, reason: str = "") -> bool:
        """
        Reject a pending post.

        Args:
            post_id: ID of the post to reject
            reason: Reason for rejection

        Returns:
            True if rejection was successful
        """
        if post_id not in self._scheduled_posts:
            self.logger.error(f"Post {post_id} not found")
            return False

        post = self._scheduled_posts[post_id]
        post.status = PostStatus.REJECTED
        post.error_message = reason

        self.logger.info(f"Post {post_id} rejected: {reason}")
        return True

    def publish_post(self, post_id: str) -> bool:
        """
        Publish a scheduled/approved post to the target platform.

        Args:
            post_id: ID of the post to publish

        Returns:
            True if publishing was successful
        """
        if post_id not in self._scheduled_posts:
            self.logger.error(f"Post {post_id} not found")
            return False

        post = self._scheduled_posts[post_id]

        # Validate post status
        if post.status not in [PostStatus.APPROVED, PostStatus.SCHEDULED, PostStatus.DRAFT]:
            self.logger.error(f"Post {post_id} cannot be published (status: {post.status.value})")
            return False

        try:
            # Initialize platform client if needed
            if post.platform == SocialPlatform.TWITTER:
                if not self._twitter_client:
                    self._init_twitter_client()
                success = self._publish_to_twitter(post)
            elif post.platform == SocialPlatform.LINKEDIN:
                if not self._linkedin_client:
                    self._init_linkedin_client()
                success = self._publish_to_linkedin(post)
            elif post.platform == SocialPlatform.FACEBOOK:
                if not self._facebook_client:
                    self._init_facebook_client()
                success = self._publish_to_facebook(post)
            elif post.platform == SocialPlatform.INSTAGRAM:
                if not self._instagram_client:
                    self._init_instagram_client()
                success = self._publish_to_instagram(post)
            else:
                self.logger.error(f"Publishing not supported for platform: {post.platform.value}")
                success = False

            if success:
                post.status = PostStatus.PUBLISHED
                post.published_at = datetime.now(timezone.utc).isoformat()
                self.logger.info(f"Post {post_id} published to {post.platform.value}")

                # Update analytics
                self._update_analytics(post.platform, 'post_published')
            else:
                post.status = PostStatus.FAILED
                post.error_message = "Publishing failed"

            return success

        except Exception as e:
            post.status = PostStatus.FAILED
            post.error_message = str(e)
            self.logger.error(f"Failed to publish post {post_id}: {e}")
            return False

    def _publish_to_twitter(self, post: ScheduledPost) -> bool:
        """Publish post to Twitter."""
        if not self._twitter_client:
            return False

        try:
            # Prepare tweet text with hashtags
            tweet_text = post.content
            if post.hashtags:
                hashtag_str = " ".join([f"#{h}" for h in post.hashtags])
                tweet_text = f"{post.content}\n\n{hashtag_str}"

            # Publish tweet
            if post.media:
                # Media upload would go here (requires additional Twitter API calls)
                self.logger.warning("Media upload not implemented for Twitter")
                self._twitter_client.create_tweet(text=tweet_text)
            else:
                self._twitter_client.create_tweet(text=tweet_text)

            return True

        except Exception as e:
            self.logger.error(f"Failed to publish to Twitter: {e}")
            return False

    def _publish_to_linkedin(self, post: ScheduledPost) -> bool:
        """Publish post to LinkedIn."""
        if not self._linkedin_client:
            return False

        try:
            import requests

            access_token = self._linkedin_client['access_token']
            base_url = self._linkedin_client['base_url']

            # Prepare post content
            post_text = post.content
            if post.hashtags:
                post_text = f"{post.content}\n\n{' '.join([f'#{h}' for h in post.hashtags])}"

            # LinkedIn post API endpoint
            url = f"{base_url}/ugcPosts"
            headers = {
                'Authorization': f'Bearer {access_token}',
                'X-Restli-Protocol-Version': '2.0.0',
                'Content-Type': 'application/json',
            }

            # Simplified text-only post
            data = {
                'author': f'urn:li:person:Me',  # Replace with actual person URN
                'lifecycleState': 'PUBLISHED',
                'specificContent': {
                    'com.linkedin.ugc.ShareContent': {
                        'shareCommentary': {
                            'text': post_text
                        },
                        'shareMediaCategory': 'NONE'
                    }
                },
                'visibility': {
                    'com.linkedin.ugc.MemberNetworkVisibility': 'PUBLIC'
                }
            }

            response = requests.post(url, headers=headers, json=data, timeout=30)

            if response.status_code in [200, 201]:
                return True
            else:
                self.logger.error(f"LinkedIn API error: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            self.logger.error(f"Failed to publish to LinkedIn: {e}")
            return False

    def _publish_to_facebook(self, post: ScheduledPost) -> bool:
        """Publish post to Facebook Page."""
        if not self._facebook_client:
            return False

        try:
            import requests

            access_token = self._facebook_client['access_token']
            page_id = self._facebook_client['page_id']
            base_url = self._facebook_client['base_url']

            # Prepare post content
            post_text = post.content
            if post.hashtags:
                post_text = f"{post.content}\n\n{' '.join([f'#{h}' for h in post.hashtags])}"

            # Facebook Page post API endpoint
            url = f"{base_url}/{page_id}/feed"
            params = {
                'message': post_text,
                'access_token': access_token,
            }

            # Add media if present (simplified - only first image)
            if post.media:
                params['attached_media'] = json.dumps([{'media_fbid': post.media[0]}])

            response = requests.post(url, params=params, timeout=30)

            if response.status_code in [200, 201]:
                return True
            else:
                self.logger.error(f"Facebook API error: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            self.logger.error(f"Failed to publish to Facebook: {e}")
            return False

    def _publish_to_instagram(self, post: ScheduledPost) -> bool:
        """Publish post to Instagram (Business/Creator accounts)."""
        if not self._instagram_client:
            return False

        try:
            import requests

            access_token = self._instagram_client['access_token']
            business_account_id = self._instagram_client['business_account_id']
            base_url = self._instagram_client['base_url']

            # Instagram requires image_url for media creation
            # This is a simplified implementation
            if not post.media:
                self.logger.error("Instagram posts require at least one image")
                return False

            image_url = post.media[0]

            # Step 1: Create media container
            create_url = f"{base_url}/{business_account_id}/media"
            create_params = {
                'image_url': image_url,
                'caption': post.content,
                'access_token': access_token,
            }

            if post.hashtags:
                create_params['caption'] += f"\n\n{' '.join([f'#{h}' for h in post.hashtags])}"

            create_response = requests.post(create_url, params=create_params, timeout=30)

            if create_response.status_code != 200:
                self.logger.error(f"Instagram media creation error: {create_response.status_code}")
                return False

            creation_id = create_response.json().get('id')

            # Step 2: Publish the media
            publish_url = f"{base_url}/{business_account_id}/media_publish"
            publish_params = {
                'creation_id': creation_id,
                'access_token': access_token,
            }

            publish_response = requests.post(publish_url, params=publish_params, timeout=30)

            if publish_response.status_code in [200, 201]:
                return True
            else:
                self.logger.error(f"Instagram publish error: {publish_response.status_code}")
                return False

        except Exception as e:
            self.logger.error(f"Failed to publish to Instagram: {e}")
            return False

    def check_and_publish_scheduled(self):
        """
        Check for posts that are due for publishing and publish them.
        Should be called periodically (e.g., every minute).
        """
        now = datetime.now(timezone.utc)

        for post_id, post in self._scheduled_posts.items():
            if post.status != PostStatus.SCHEDULED:
                continue

            if post.scheduled_time is None:
                continue

            try:
                scheduled_dt = datetime.fromisoformat(post.scheduled_time.replace('Z', '+00:00'))
                if scheduled_dt <= now:
                    self.logger.info(f"Post {post_id} is due for publishing")
                    self.publish_post(post_id)
            except Exception as e:
                self.logger.error(f"Error checking scheduled post {post_id}: {e}")

    # -------------------------
    # Analytics & Summary Generation (Gold Tier)
    # -------------------------

    def _update_analytics(self, platform: SocialPlatform, event_type: str, data: Optional[Dict] = None):
        """Update analytics data for tracking."""
        today = datetime.now(timezone.utc).strftime('%Y-%m-%d')
        platform_key = platform.value

        if platform_key not in self._analytics_data:
            self._analytics_data[platform_key] = {
                'posts_published': 0,
                'total_engagement': 0,
                'daily_stats': {},
            }

        if event_type == 'post_published':
            self._analytics_data[platform_key]['posts_published'] += 1

            if today not in self._analytics_data[platform_key]['daily_stats']:
                self._analytics_data[platform_key]['daily_stats'][today] = {
                    'posts': 0,
                    'engagement': 0,
                }
            self._analytics_data[platform_key]['daily_stats'][today]['posts'] += 1

    def generate_summary(
        self,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        platforms: Optional[List[SocialPlatform]] = None,
    ) -> Dict[str, Any]:
        """
        Generate analytics summary for social media activity.

        Args:
            start_date: Start date in ISO format (default: 30 days ago)
            end_date: End date in ISO format (default: today)
            platforms: List of platforms to include (default: all)

        Returns:
            Summary dictionary with analytics data
        """
        if end_date is None:
            end_dt = datetime.now(timezone.utc)
            end_date = end_dt.strftime('%Y-%m-%d')
        else:
            end_dt = datetime.fromisoformat(end_date)

        if start_date is None:
            start_dt = end_dt - timedelta(days=30)
            start_date = start_dt.strftime('%Y-%m-%d')

        target_platforms = platforms or self.platforms

        summary = {
            'period': {
                'start': start_date,
                'end': end_date,
            },
            'platforms': {},
            'totals': {
                'posts_published': 0,
                'scheduled': 0,
                'pending_approval': 0,
            },
            'generated_at': datetime.now(timezone.utc).isoformat(),
        }

        for platform in target_platforms:
            platform_key = platform.value
            platform_data = self._analytics_data.get(platform_key, {})

            # Filter daily stats within date range
            daily_stats = platform_data.get('daily_stats', {})
            filtered_stats = {
                date: stats for date, stats in daily_stats.items()
                if start_date <= date <= end_date
            }

            total_posts = sum(stats.get('posts', 0) for stats in filtered_stats.values())
            total_engagement = sum(stats.get('engagement', 0) for stats in filtered_stats.values())

            summary['platforms'][platform_key] = {
                'posts_published': total_posts,
                'total_engagement': total_engagement,
                'daily_breakdown': filtered_stats,
            }

            summary['totals']['posts_published'] += total_posts

        # Add scheduled posts stats
        for post in self._scheduled_posts.values():
            if post.status == PostStatus.SCHEDULED:
                summary['totals']['scheduled'] += 1
            elif post.status == PostStatus.PENDING_APPROVAL:
                summary['totals']['pending_approval'] += 1

        return summary

    def generate_ceo_briefing(self) -> str:
        """
        Generate a CEO briefing document with social media summary.
        Part of Gold Tier - Weekly Business Audit.

        Returns:
            Markdown formatted briefing text
        """
        summary = self.generate_summary()

        briefing = "# 📊 Social Media CEO Briefing\n\n"
        briefing += f"**Generated:** {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M')}\n"
        briefing += f"**Period:** {summary['period']['start']} to {summary['period']['end']}\n\n"

        briefing += "## Executive Summary\n\n"

        total_posts = summary['totals']['posts_published']
        pending = summary['totals']['pending_approval']
        scheduled = summary['totals']['scheduled']

        briefing += f"- **Total Posts Published:** {total_posts}\n"
        briefing += f"- **Pending Approval:** {pending}\n"
        briefing += f"- **Scheduled:** {scheduled}\n\n"

        briefing += "## Platform Breakdown\n\n"

        for platform_key, data in summary['platforms'].items():
            emoji = {
                'twitter': '🐦',
                'linkedin': '💼',
                'facebook': '📘',
                'instagram': '📷',
                'reddit': '🤖',
            }.get(platform_key, '📱')

            briefing += f"### {emoji} {platform_key.title()}\n"
            briefing += f"- Posts Published: {data['posts_published']}\n"
            briefing += f"- Total Engagement: {data['total_engagement']}\n\n"

        # Action items
        briefing += "## Action Items\n\n"

        if pending > 0:
            briefing += f"⚠️ **{pending} posts pending approval** - Review in /Pending_Approval folder\n\n"

        if scheduled > 0:
            briefing += f"📅 **{scheduled} posts scheduled** - Will auto-publish at scheduled times\n\n"

        # Recommendations
        briefing += "## Recommendations\n\n"

        # Simple recommendations based on data
        if total_posts == 0:
            briefing += "- ⚠️ No posts published this period. Consider increasing social media activity.\n"

        if pending > 5:
            briefing += "- ⚠️ High number of pending approvals. Review and approve/reject to maintain schedule.\n"

        briefing += "\n---\n*Generated by Social Media Watcher - Gold Tier*"

        return briefing

    def get_pending_approvals(self) -> List[ScheduledPost]:
        """Get all posts pending approval."""
        return [
            post for post in self._scheduled_posts.values()
            if post.status == PostStatus.PENDING_APPROVAL
        ]

    def get_scheduled_posts(self) -> List[ScheduledPost]:
        """Get all scheduled posts."""
        return [
            post for post in self._scheduled_posts.values()
            if post.status in [PostStatus.SCHEDULED, PostStatus.APPROVED]
        ]

    def delete_scheduled_post(self, post_id: str) -> bool:
        """Delete a scheduled post."""
        if post_id not in self._scheduled_posts:
            return False

        del self._scheduled_posts[post_id]
        self.logger.info(f"Deleted scheduled post {post_id}")
        return True


if __name__ == '__main__':
    # Test the watcher
    watcher = SocialMediaWatcher()
    watcher.start()
    
    try:
        items = watcher._poll()
        print(f"Found {len(items)} posts needing action")
        
        for item in items[:5]:
            action = watcher._process_item(item)
            if action:
                print(f"Created action: {action.title}")
                watcher._create_action_file(action)
    
    finally:
        watcher.stop()
