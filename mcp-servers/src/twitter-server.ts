/**
 * Twitter MCP Server
 * 
 * Provides Twitter/X functionality via Twitter API v2:
 * - Post tweets
 * - Search tweets
 * - Get user info
 * - Like/retweet
 * - Get timeline
 * 
 * Supports dry-run mode for development.
 */

import { BaseMCPServer } from './base-server.js';
import { ToolResult, TwitterTweet, TwitterUser, MCPServerConfig } from './types.js';

// Default configuration
const DEFAULT_CONFIG: MCPServerConfig = {
  name: 'twitter-mcp',
  version: '1.0.0',
  description: 'Twitter/X management via Twitter API v2',
  port: 3003,
  dryRunEnabled: true,
  logging: {
    level: 'info',
  },
  rateLimit: {
    requestsPerMinute: 100,
    burstSize: 30,
  },
};

export class TwitterMCPServer extends BaseMCPServer {
  private client: any = null;
  private bearerToken: string = '';

  constructor(config: Partial<MCPServerConfig> = {}) {
    super({ ...DEFAULT_CONFIG, ...config });
    this.bearerToken = process.env.TWITTER_BEARER_TOKEN || '';
    this.initializeTools();
  }

  /**
   * Initialize all Twitter tools
   */
  private initializeTools(): void {
    this.registerTool({
      name: 'twitter_post',
      description: 'Post a new tweet',
      inputSchema: {
        type: 'object',
        properties: {
          text: {
            type: 'string',
            description: 'Tweet text (max 280 characters)',
            required: true,
          },
          media: {
            type: 'array',
            items: { type: 'string' },
            description: 'Media URLs to attach',
          },
          replyTo: {
            type: 'string',
            description: 'Tweet ID to reply to',
          },
          quoteTweetId: {
            type: 'string',
            description: 'Tweet ID to quote',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['text'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handlePostTweet(params));

    this.registerTool({
      name: 'twitter_search',
      description: 'Search for tweets',
      inputSchema: {
        type: 'object',
        properties: {
          query: {
            type: 'string',
            description: 'Search query (Twitter search syntax)',
            required: true,
          },
          maxResults: {
            type: 'number',
            description: 'Maximum results (default: 10, max: 100)',
            default: 10,
          },
          since: {
            type: 'string',
            description: 'Start date (YYYY-MM-DD)',
          },
          until: {
            type: 'string',
            description: 'End date (YYYY-MM-DD)',
          },
          lang: {
            type: 'string',
            description: 'Language filter',
            default: 'en',
          },
          excludeRetweets: {
            type: 'boolean',
            description: 'Exclude retweets',
            default: true,
          },
        },
        required: ['query'],
      },
    }, async (params) => await this.handleSearchTweets(params));

    this.registerTool({
      name: 'twitter_get_user',
      description: 'Get Twitter user information',
      inputSchema: {
        type: 'object',
        properties: {
          username: {
            type: 'string',
            description: 'Twitter username (without @)',
          },
          userId: {
            type: 'string',
            description: 'Twitter user ID',
          },
        },
      },
    }, async (params) => await this.handleGetUser(params));

    this.registerTool({
      name: 'twitter_get_tweet',
      description: 'Get a specific tweet by ID',
      inputSchema: {
        type: 'object',
        properties: {
          tweetId: {
            type: 'string',
            description: 'Tweet ID',
            required: true,
          },
        },
        required: ['tweetId'],
      },
    }, async (params) => await this.handleGetTweet(params));

    this.registerTool({
      name: 'twitter_like',
      description: 'Like a tweet',
      inputSchema: {
        type: 'object',
        properties: {
          tweetId: {
            type: 'string',
            description: 'Tweet ID to like',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['tweetId'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleLikeTweet(params));

    this.registerTool({
      name: 'twitter_retweet',
      description: 'Retweet a tweet',
      inputSchema: {
        type: 'object',
        properties: {
          tweetId: {
            type: 'string',
            description: 'Tweet ID to retweet',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['tweetId'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleRetweet(params));

    this.registerTool({
      name: 'twitter_get_timeline',
      description: 'Get home timeline or user tweets',
      inputSchema: {
        type: 'object',
        properties: {
          username: {
            type: 'string',
            description: 'Username to get tweets from (default: home timeline)',
          },
          maxResults: {
            type: 'number',
            description: 'Maximum results',
            default: 10,
          },
          excludeReplies: {
            type: 'boolean',
            description: 'Exclude replies',
            default: true,
          },
          excludeRetweets: {
            type: 'boolean',
            description: 'Exclude retweets',
            default: true,
          },
        },
      },
    }, async (params) => await this.handleGetTimeline(params));

    this.registerTool({
      name: 'twitter_get_mentions',
      description: 'Get tweets mentioning your account',
      inputSchema: {
        type: 'object',
        properties: {
          maxResults: {
            type: 'number',
            description: 'Maximum results',
            default: 10,
          },
          since: {
            type: 'string',
            description: 'Start date (YYYY-MM-DD)',
          },
        },
      },
    }, async (params) => await this.handleGetMentions(params));

    this.registerTool({
      name: 'twitter_delete',
      description: 'Delete a tweet',
      inputSchema: {
        type: 'object',
        properties: {
          tweetId: {
            type: 'string',
            description: 'Tweet ID to delete',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['tweetId'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleDeleteTweet(params));

    this.registerTool({
      name: 'twitter_follow',
      description: 'Follow a user',
      inputSchema: {
        type: 'object',
        properties: {
          username: {
            type: 'string',
            description: 'Username to follow',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['username'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleFollow(params));

    this.registerTool({
      name: 'twitter_unfollow',
      description: 'Unfollow a user',
      inputSchema: {
        type: 'object',
        properties: {
          username: {
            type: 'string',
            description: 'Username to unfollow',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['username'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleUnfollow(params));
  }

  /**
   * Handle post tweet
   */
  private async handlePostTweet(params: Record<string, unknown>): Promise<ToolResult> {
    const text = params.text as string;
    const media = params.media as string[];
    const replyTo = params.replyTo as string;
    const quoteTweetId = params.quoteTweetId as string;

    if (text.length > 280) {
      return {
        success: false,
        error: 'Tweet text exceeds 280 character limit',
        metadata: this.getMetadata(),
      };
    }

    if (this.isDryRun(params)) {
      return this.createDryRunResult('twitter_post', { text, media, replyTo, quoteTweetId });
    }

    try {
      const client = await this.getClient();
      
      const tweetData: any = { text };
      
      if (replyTo) {
        tweetData.reply = { in_reply_to_tweet_id: replyTo };
      }

      // Note: Media upload requires separate API call
      // Simplified for this implementation

      const response = await client.v2.tweet(tweetData);
      
      return {
        success: true,
        data: {
          tweetId: response.data.id,
          text: response.data.text,
          url: `https://twitter.com/i/web/status/${response.data.id}`,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to post tweet',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle search tweets
   */
  private async handleSearchTweets(params: Record<string, unknown>): Promise<ToolResult> {
    const query = params.query as string;
    const maxResults = Math.min((params.maxResults as number) || 10, 100);
    const since = params.since as string;
    const until = params.until as string;
    const lang = (params.lang as string) || 'en';
    const excludeRetweets = params.excludeRetweets !== false;

    try {
      const client = await this.getClient();
      
      let searchQuery = query;
      
      // Add filters
      if (excludeRetweets) searchQuery += ' -is:retweet';
      if (lang) searchQuery += ` lang:${lang}`;
      if (since) searchQuery += ` since:${since}`;
      if (until) searchQuery += ` until:${until}`;

      const response = await client.v2.search(searchQuery, {
        'max_results': maxResults,
        'tweet.fields': ['created_at', 'author_id', 'public_metrics', 'text'],
        'user.fields': ['name', 'username', 'verified', 'public_metrics'],
        'expansions': ['author_id'],
      });

      const tweets = this.formatTweets(response.data, response.includes?.users || []);

      return {
        success: true,
        data: {
          query: searchQuery,
          tweets,
          count: tweets.length,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Search failed',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get user
   */
  private async handleGetUser(params: Record<string, unknown>): Promise<ToolResult> {
    const username = params.username as string;
    const userId = params.userId as string;

    if (!username && !userId) {
      return {
        success: false,
        error: 'username or userId is required',
        metadata: this.getMetadata(),
      };
    }

    try {
      const client = await this.getClient();
      
      let user;
      if (username) {
        user = await client.v2.userByUsername(username, {
          'user.fields': ['name', 'username', 'verified', 'public_metrics', 'description', 'profile_image_url'],
        });
      } else {
        user = await client.v2.user(userId, {
          'user.fields': ['name', 'username', 'verified', 'public_metrics', 'description', 'profile_image_url'],
        });
      }

      const userData: TwitterUser = {
        id: user.data.id,
        username: user.data.username,
        name: user.data.name,
        verified: user.data.verified || false,
        followersCount: user.data.public_metrics?.followers_count || 0,
        followingCount: user.data.public_metrics?.following_count || 0,
        description: user.data.description,
        profileImageUrl: user.data.profile_image_url,
      };

      return {
        success: true,
        data: userData,
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get user',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get tweet
   */
  private async handleGetTweet(params: Record<string, unknown>): Promise<ToolResult> {
    const tweetId = params.tweetId as string;

    if (!tweetId) {
      return {
        success: false,
        error: 'tweetId is required',
        metadata: this.getMetadata(),
      };
    }

    try {
      const client = await this.getClient();
      
      const response = await client.v2.singleTweet(tweetId, {
        'tweet.fields': ['created_at', 'author_id', 'public_metrics', 'text', 'conversation_id'],
        'user.fields': ['name', 'username', 'verified'],
        'expansions': ['author_id'],
      });

      const tweet = this.formatTweets([response.data], response.includes?.users || [])[0];

      return {
        success: true,
        data: tweet,
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get tweet',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle like tweet
   */
  private async handleLikeTweet(params: Record<string, unknown>): Promise<ToolResult> {
    const tweetId = params.tweetId as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('twitter_like', { tweetId });
    }

    try {
      const client = await this.getClient();
      const me = await client.v2.me();
      
      await client.v2.like(me.data.id, tweetId);

      return {
        success: true,
        data: {
          tweetId,
          liked: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to like tweet',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle retweet
   */
  private async handleRetweet(params: Record<string, unknown>): Promise<ToolResult> {
    const tweetId = params.tweetId as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('twitter_retweet', { tweetId });
    }

    try {
      const client = await this.getClient();
      const me = await client.v2.me();
      
      const response = await client.v2.retweet(me.data.id, tweetId);

      return {
        success: true,
        data: {
          tweetId,
          retweeted: true,
          retweetId: response.data.id,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to retweet',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get timeline
   */
  private async handleGetTimeline(params: Record<string, unknown>): Promise<ToolResult> {
    const username = params.username as string;
    const maxResults = Math.min((params.maxResults as number) || 10, 100);
    const excludeReplies = params.excludeReplies !== false;
    const excludeRetweets = params.excludeRetweets !== false;

    try {
      const client = await this.getClient();
      
      let tweets;
      
      if (username) {
        // Get user tweets
        const user = await client.v2.userByUsername(username);
        tweets = await client.v2.userTweets(user.data.id, {
          'max_results': maxResults,
          'tweet.fields': ['created_at', 'author_id', 'public_metrics', 'text'],
          'user.fields': ['name', 'username', 'verified'],
          'expansions': ['author_id'],
          exclude: [
            excludeReplies ? 'replies' : '',
            excludeRetweets ? 'retweets' : '',
          ].filter(Boolean).join(','),
        });
      } else {
        // Home timeline
        tweets = await client.v2.homeTimeline({
          'max_results': maxResults,
          'tweet.fields': ['created_at', 'author_id', 'public_metrics', 'text'],
          'user.fields': ['name', 'username', 'verified'],
          'expansions': ['author_id'],
          exclude: [
            excludeReplies ? 'replies' : '',
            excludeRetweets ? 'retweets' : '',
          ].filter(Boolean).join(','),
        });
      }

      const formattedTweets = this.formatTweets(tweets.data, tweets.includes?.users || []);

      return {
        success: true,
        data: {
          tweets: formattedTweets,
          count: formattedTweets.length,
          timeline: username ? `@${username}` : 'home',
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get timeline',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get mentions
   */
  private async handleGetMentions(params: Record<string, unknown>): Promise<ToolResult> {
    const maxResults = Math.min((params.maxResults as number) || 10, 100);
    const since = params.since as string;

    try {
      const client = await this.getClient();
      const me = await client.v2.me();

      let query = `@${me.data.username}`;
      if (since) query += ` since:${since}`;

      const response = await client.v2.search(query, {
        'max_results': maxResults,
        'tweet.fields': ['created_at', 'author_id', 'public_metrics', 'text'],
        'user.fields': ['name', 'username', 'verified'],
        'expansions': ['author_id'],
      });

      const tweets = this.formatTweets(response.data, response.includes?.users || []);

      return {
        success: true,
        data: {
          tweets,
          count: tweets.length,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get mentions',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle delete tweet
   */
  private async handleDeleteTweet(params: Record<string, unknown>): Promise<ToolResult> {
    const tweetId = params.tweetId as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('twitter_delete', { tweetId });
    }

    try {
      const client = await this.getClient();
      await client.v2.deleteTweet(tweetId);

      return {
        success: true,
        data: {
          tweetId,
          deleted: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to delete tweet',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle follow
   */
  private async handleFollow(params: Record<string, unknown>): Promise<ToolResult> {
    const username = params.username as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('twitter_follow', { username });
    }

    try {
      const client = await this.getClient();
      const targetUser = await client.v2.userByUsername(username);
      const me = await client.v2.me();

      await client.v2.follow(me.data.id, targetUser.data.id);

      return {
        success: true,
        data: {
          username,
          following: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to follow',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle unfollow
   */
  private async handleUnfollow(params: Record<string, unknown>): Promise<ToolResult> {
    const username = params.username as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('twitter_unfollow', { username });
    }

    try {
      const client = await this.getClient();
      const targetUser = await client.v2.userByUsername(username);
      const me = await client.v2.me();

      await client.v2.unfollow(me.data.id, targetUser.data.id);

      return {
        success: true,
        data: {
          username,
          following: false,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to unfollow',
        metadata: this.getMetadata(),
      };
    }
  }

  // ============================================
  // Helper Methods
  // ============================================

  private async getClient(): Promise<any> {
    if (!this.client) {
      const { TwitterApi } = await import('twitter-api-v2');
      
      const apiKey = process.env.TWITTER_API_KEY || '';
      const apiSecret = process.env.TWITTER_API_SECRET || '';
      const accessToken = process.env.TWITTER_ACCESS_TOKEN || '';
      const accessSecret = process.env.TWITTER_ACCESS_SECRET || '';

      if (this.bearerToken) {
        this.client = new TwitterApi(this.bearerToken);
      } else if (apiKey && apiSecret && accessToken && accessSecret) {
        this.client = new TwitterApi({
          appKey: apiKey,
          appSecret: apiSecret,
          accessToken,
          accessSecret,
        });
      } else {
        throw new Error('Twitter credentials not configured');
      }
    }
    return this.client;
  }

  private formatTweets(tweets: any[], users: any[]): TwitterTweet[] {
    const userMap = new Map(users.map((u) => [u.id, u]));

    return tweets.map((tweet) => {
      const author = userMap.get(tweet.author_id) || {};
      return {
        id: tweet.id,
        text: tweet.text,
        author: {
          id: author.id || '',
          username: author.username || '',
          name: author.name || '',
          verified: author.verified || false,
          followersCount: author.public_metrics?.followers_count || 0,
          followingCount: author.public_metrics?.following_count || 0,
        },
        createdAt: tweet.created_at,
        metrics: {
          retweets: tweet.public_metrics?.retweet_count || 0,
          likes: tweet.public_metrics?.like_count || 0,
          replies: tweet.public_metrics?.reply_count || 0,
          quotes: tweet.public_metrics?.quote_count || 0,
        },
      };
    });
  }
}

// Start server if run directly
if (process.argv[1]?.endsWith('twitter-server.ts')) {
  const server = new TwitterMCPServer({
    dryRunEnabled: process.env.DRY_RUN !== 'false',
    logging: {
      level: process.env.LOG_LEVEL || 'info',
    },
  });
  
  server.start().catch(console.error);
}

export default TwitterMCPServer;
