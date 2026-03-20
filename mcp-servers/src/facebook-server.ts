/**
 * Facebook MCP Server
 * 
 * Provides Facebook functionality via Graph API:
 * - Post to profile/pages
 * - Get posts
 * - Manage comments
 * - Get insights
 * - Page management
 * 
 * Supports dry-run mode for development.
 */

import { BaseMCPServer } from './base-server.js';
import { ToolResult, FacebookPost, FacebookPage, FacebookComment, MCPServerConfig } from './types.js';

// Default configuration
const DEFAULT_CONFIG: MCPServerConfig = {
  name: 'facebook-mcp',
  version: '1.0.0',
  description: 'Facebook management via Graph API',
  port: 3004,
  dryRunEnabled: true,
  logging: {
    level: 'info',
  },
  rateLimit: {
    requestsPerMinute: 200,
    burstSize: 50,
  },
};

export class FacebookMCPServer extends BaseMCPServer {
  private accessToken: string = '';
  private apiVersion: string = 'v18.0';
  private baseUrl: string = 'https://graph.facebook.com';

  constructor(config: Partial<MCPServerConfig> = {}) {
    super({ ...DEFAULT_CONFIG, ...config });
    this.accessToken = process.env.FACEBOOK_ACCESS_TOKEN || '';
    this.apiVersion = process.env.FACEBOOK_API_VERSION || 'v18.0';
    this.initializeTools();
  }

  /**
   * Initialize all Facebook tools
   */
  private initializeTools(): void {
    this.registerTool({
      name: 'facebook_post',
      description: 'Create a post on Facebook profile or page',
      inputSchema: {
        type: 'object',
        properties: {
          message: {
            type: 'string',
            description: 'Post message',
            required: true,
          },
          link: {
            type: 'string',
            description: 'URL to share',
          },
          photo: {
            type: 'string',
            description: 'Photo URL to upload',
          },
          privacy: {
            type: 'string',
            enum: ['EVERYONE', 'ALL_FRIENDS', 'FRIENDS_OF_FRIENDS', 'SELF'],
            description: 'Privacy setting',
            default: 'ALL_FRIENDS',
          },
          pageId: {
            type: 'string',
            description: 'Page ID to post to (default: personal profile)',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['message'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handlePost(params));

    this.registerTool({
      name: 'facebook_get_posts',
      description: 'Get posts from profile or page',
      inputSchema: {
        type: 'object',
        properties: {
          pageId: {
            type: 'string',
            description: 'Page ID (default: personal profile)',
          },
          limit: {
            type: 'number',
            description: 'Number of posts to retrieve',
            default: 10,
          },
          since: {
            type: 'string',
            description: 'Start date (ISO 8601)',
          },
          until: {
            type: 'string',
            description: 'End date (ISO 8601)',
          },
        },
      },
    }, async (params) => await this.handleGetPosts(params));

    this.registerTool({
      name: 'facebook_get_post',
      description: 'Get a specific post by ID',
      inputSchema: {
        type: 'object',
        properties: {
          postId: {
            type: 'string',
            description: 'Post ID',
            required: true,
          },
        },
        required: ['postId'],
      },
    }, async (params) => await this.handleGetPost(params));

    this.registerTool({
      name: 'facebook_delete_post',
      description: 'Delete a post',
      inputSchema: {
        type: 'object',
        properties: {
          postId: {
            type: 'string',
            description: 'Post ID to delete',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['postId'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleDeletePost(params));

    this.registerTool({
      name: 'facebook_comment',
      description: 'Add a comment to a post',
      inputSchema: {
        type: 'object',
        properties: {
          postId: {
            type: 'string',
            description: 'Post ID to comment on',
            required: true,
          },
          message: {
            type: 'string',
            description: 'Comment text',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['postId', 'message'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleComment(params));

    this.registerTool({
      name: 'facebook_get_comments',
      description: 'Get comments on a post',
      inputSchema: {
        type: 'object',
        properties: {
          postId: {
            type: 'string',
            description: 'Post ID',
            required: true,
          },
          limit: {
            type: 'number',
            description: 'Number of comments',
            default: 20,
          },
        },
        required: ['postId'],
      },
    }, async (params) => await this.handleGetComments(params));

    this.registerTool({
      name: 'facebook_delete_comment',
      description: 'Delete a comment',
      inputSchema: {
        type: 'object',
        properties: {
          commentId: {
            type: 'string',
            description: 'Comment ID to delete',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['commentId'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleDeleteComment(params));

    this.registerTool({
      name: 'facebook_get_pages',
      description: 'Get pages managed by the user',
      inputSchema: {
        type: 'object',
        properties: {},
      },
    }, async () => await this.handleGetPages());

    this.registerTool({
      name: 'facebook_get_insights',
      description: 'Get insights/metrics for a page or post',
      inputSchema: {
        type: 'object',
        properties: {
          pageId: {
            type: 'string',
            description: 'Page ID',
          },
          postId: {
            type: 'string',
            description: 'Post ID for post-specific insights',
          },
          metrics: {
            type: 'array',
            items: { type: 'string' },
            description: 'Metrics to retrieve',
            default: ['page_impressions', 'page_engagements'],
          },
        },
      },
    }, async (params) => await this.handleGetInsights(params));

    this.registerTool({
      name: 'facebook_like_page',
      description: 'Like a page',
      inputSchema: {
        type: 'object',
        properties: {
          pageId: {
            type: 'string',
            description: 'Page ID to like',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['pageId'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleLikePage(params));

    this.registerTool({
      name: 'facebook_share',
      description: 'Share a post or link',
      inputSchema: {
        type: 'object',
        properties: {
          link: {
            type: 'string',
            description: 'URL to share',
            required: true,
          },
          message: {
            type: 'string',
            description: 'Share message',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['link'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleShare(params));
  }

  /**
   * Make API request
   */
  private async apiRequest(
    endpoint: string,
    method: string = 'GET',
    data?: Record<string, unknown>
  ): Promise<any> {
    const url = `${this.baseUrl}/${this.apiVersion}/${endpoint}`;
    const params = new URLSearchParams({ access_token: this.accessToken });

    const fetch = (await import('node-fetch')).default;

    const options: any = {
      method,
      headers: {
        'Content-Type': 'application/json',
      },
    };

    if (method === 'GET') {
      options.body = undefined;
    } else if (data) {
      options.body = JSON.stringify(data);
    }

    const separator = endpoint.includes('?') ? '&' : '?';
    const fullUrl = `${url}${separator}${params.toString()}`;

    const response = await fetch(fullUrl, options);
    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.error?.message || `API error: ${response.status}`);
    }

    return result;
  }

  /**
   * Handle post
   */
  private async handlePost(params: Record<string, unknown>): Promise<ToolResult> {
    const message = params.message as string;
    const link = params.link as string;
    const photo = params.photo as string;
    const privacy = params.privacy as string;
    const pageId = params.pageId as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('facebook_post', { message, link, photo, privacy, pageId });
    }

    try {
      const endpoint = pageId ? `${pageId}/feed` : 'me/feed';
      
      const postData: any = { message };
      
      if (link) postData.link = link;
      if (photo) postData.photo = photo;
      if (privacy && !pageId) {
        postData.privacy = JSON.stringify({ value: privacy });
      }

      const result = await this.apiRequest(endpoint, 'POST', postData);

      return {
        success: true,
        data: {
          postId: result.id,
          url: `https://facebook.com/${result.id}`,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to create post',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get posts
   */
  private async handleGetPosts(params: Record<string, unknown>): Promise<ToolResult> {
    const pageId = params.pageId as string;
    const limit = Math.min((params.limit as number) || 10, 100);
    const since = params.since as string;
    const until = params.until as string;

    try {
      const endpoint = pageId ? `${pageId}/feed` : 'me/feed';
      
      const result = await this.apiRequest(endpoint, 'GET', {
        limit,
        since,
        until,
        fields: 'id,message,story,created_time,type,permalink_url,likes.summary(true),comments.summary(true),shares',
      });

      const posts: FacebookPost[] = result.data?.map((post: any) => ({
        id: post.id,
        message: post.message,
        story: post.story,
        createdTime: post.created_time,
        type: post.type,
        likes: post.likes?.summary?.total_count || 0,
        comments: post.comments?.summary?.total_count || 0,
        shares: post.shares?.count || 0,
      })) || [];

      return {
        success: true,
        data: {
          posts,
          count: posts.length,
          paging: result.paging,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get posts',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get post
   */
  private async handleGetPost(params: Record<string, unknown>): Promise<ToolResult> {
    const postId = params.postId as string;

    try {
      const result = await this.apiRequest(postId, 'GET', {
        fields: 'id,message,story,created_time,type,permalink_url,from,likes.summary(true),comments.summary(true),shares',
      });

      const post: FacebookPost = {
        id: result.id,
        message: result.message,
        story: result.story,
        createdTime: result.created_time,
        type: result.type,
        likes: result.likes?.summary?.total_count || 0,
        comments: result.comments?.summary?.total_count || 0,
        shares: result.shares?.count || 0,
      };

      return {
        success: true,
        data: post,
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get post',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle delete post
   */
  private async handleDeletePost(params: Record<string, unknown>): Promise<ToolResult> {
    const postId = params.postId as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('facebook_delete_post', { postId });
    }

    try {
      await this.apiRequest(postId, 'DELETE');

      return {
        success: true,
        data: {
          postId,
          deleted: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to delete post',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle comment
   */
  private async handleComment(params: Record<string, unknown>): Promise<ToolResult> {
    const postId = params.postId as string;
    const message = params.message as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('facebook_comment', { postId, message });
    }

    try {
      const result = await this.apiRequest(`${postId}/comments`, 'POST', { message });

      return {
        success: true,
        data: {
          commentId: result.id,
          postId,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to add comment',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get comments
   */
  private async handleGetComments(params: Record<string, unknown>): Promise<ToolResult> {
    const postId = params.postId as string;
    const limit = Math.min((params.limit as number) || 20, 100);

    try {
      const result = await this.apiRequest(`${postId}/comments`, 'GET', {
        limit,
        fields: 'id,from,message,created_time,like_count,comment_count',
      });

      const comments: FacebookComment[] = result.data?.map((comment: any) => ({
        id: comment.id,
        from: { id: comment.from?.id, name: comment.from?.name },
        message: comment.message,
        createdTime: comment.created_time,
        likeCount: comment.like_count || 0,
      })) || [];

      return {
        success: true,
        data: {
          comments,
          count: comments.length,
          postId,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get comments',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle delete comment
   */
  private async handleDeleteComment(params: Record<string, unknown>): Promise<ToolResult> {
    const commentId = params.commentId as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('facebook_delete_comment', { commentId });
    }

    try {
      await this.apiRequest(commentId, 'DELETE');

      return {
        success: true,
        data: {
          commentId,
          deleted: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to delete comment',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get pages
   */
  private async handleGetPages(): Promise<ToolResult> {
    try {
      const result = await this.apiRequest('me/accounts', 'GET', {
        fields: 'id,name,category,fan_count,access_token',
      });

      const pages: FacebookPage[] = result.data?.map((page: any) => ({
        id: page.id,
        name: page.name,
        category: page.category,
        followers: page.fan_count || 0,
      })) || [];

      return {
        success: true,
        data: {
          pages,
          count: pages.length,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get pages',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get insights
   */
  private async handleGetInsights(params: Record<string, unknown>): Promise<ToolResult> {
    const pageId = params.pageId as string;
    const postId = params.postId as string;
    const metrics = (params.metrics as string[]) || ['page_impressions', 'page_engagements'];

    try {
      let endpoint: string;
      if (postId) {
        endpoint = `${postId}/insights`;
      } else if (pageId) {
        endpoint = `${pageId}/insights`;
      } else {
        return {
          success: false,
          error: 'pageId or postId is required',
          metadata: this.getMetadata(),
        };
      }

      const result = await this.apiRequest(endpoint, 'GET', {
        metric: metrics.join(','),
      });

      return {
        success: true,
        data: {
          insights: result.data,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get insights',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle like page
   */
  private async handleLikePage(params: Record<string, unknown>): Promise<ToolResult> {
    const pageId = params.pageId as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('facebook_like_page', { pageId });
    }

    try {
      await this.apiRequest(`me/likes`, 'POST', { page_id: pageId });

      return {
        success: true,
        data: {
          pageId,
          liked: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to like page',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle share
   */
  private async handleShare(params: Record<string, unknown>): Promise<ToolResult> {
    const link = params.link as string;
    const message = params.message as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('facebook_share', { link, message });
    }

    try {
      const result = await this.apiRequest('me/feed', 'POST', {
        link,
        message,
      });

      return {
        success: true,
        data: {
          shareId: result.id,
          url: `https://facebook.com/${result.id}`,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to share',
        metadata: this.getMetadata(),
      };
    }
  }
}

// Start server if run directly
if (process.argv[1]?.endsWith('facebook-server.ts')) {
  const server = new FacebookMCPServer({
    dryRunEnabled: process.env.DRY_RUN !== 'false',
    logging: {
      level: process.env.LOG_LEVEL || 'info',
    },
  });
  
  server.start().catch(console.error);
}

export default FacebookMCPServer;
