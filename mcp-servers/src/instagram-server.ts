/**
 * Instagram MCP Server
 * 
 * Provides Instagram functionality via Instagram Graph API:
 * - Post media (images, videos, carousels)
 * - Post stories
 * - Get media insights
 * - Manage comments
 * - Get user media
 * 
 * Supports dry-run mode for development.
 */

import { BaseMCPServer } from './base-server.js';
import { ToolResult, InstagramMedia, InstagramComment, MCPServerConfig } from './types.js';

// Default configuration
const DEFAULT_CONFIG: MCPServerConfig = {
  name: 'instagram-mcp',
  version: '1.0.0',
  description: 'Instagram management via Instagram Graph API',
  port: 3005,
  dryRunEnabled: true,
  logging: {
    level: 'info',
  },
  rateLimit: {
    requestsPerMinute: 200,
    burstSize: 50,
  },
};

export class InstagramMCPServer extends BaseMCPServer {
  private accessToken: string = '';
  private instagramBusinessAccountId: string = '';
  private apiVersion: string = 'v18.0';
  private baseUrl: string = 'https://graph.facebook.com';

  constructor(config: Partial<MCPServerConfig> = {}) {
    super({ ...DEFAULT_CONFIG, ...config });
    this.accessToken = process.env.INSTAGRAM_ACCESS_TOKEN || '';
    this.instagramBusinessAccountId = process.env.INSTAGRAM_BUSINESS_ACCOUNT_ID || '';
    this.apiVersion = process.env.INSTAGRAM_API_VERSION || 'v18.0';
    this.initializeTools();
  }

  /**
   * Initialize all Instagram tools
   */
  private initializeTools(): void {
    this.registerTool({
      name: 'instagram_post_media',
      description: 'Post media (image, video, or carousel) to Instagram',
      inputSchema: {
        type: 'object',
        properties: {
          caption: {
            type: 'string',
            description: 'Media caption',
            required: true,
          },
          mediaUrl: {
            type: 'string',
            description: 'Public URL of the media to post',
            required: true,
          },
          mediaType: {
            type: 'string',
            enum: ['IMAGE', 'VIDEO', 'CAROUSEL'],
            description: 'Type of media',
            default: 'IMAGE',
          },
          children: {
            type: 'array',
            items: { type: 'string' },
            description: 'Child media URLs for carousel posts',
          },
          locationId: {
            type: 'string',
            description: 'Facebook location ID',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['caption', 'mediaUrl'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handlePostMedia(params));

    this.registerTool({
      name: 'instagram_post_story',
      description: 'Post a story to Instagram',
      inputSchema: {
        type: 'object',
        properties: {
          mediaUrl: {
            type: 'string',
            description: 'Public URL of the story media',
            required: true,
          },
          mediaType: {
            type: 'string',
            enum: ['IMAGE', 'VIDEO'],
            description: 'Type of media',
            default: 'IMAGE',
          },
          stickerText: {
            type: 'string',
            description: 'Text for story sticker',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['mediaUrl'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handlePostStory(params));

    this.registerTool({
      name: 'instagram_get_media',
      description: 'Get media details by ID',
      inputSchema: {
        type: 'object',
        properties: {
          mediaId: {
            type: 'string',
            description: 'Instagram media ID',
            required: true,
          },
        },
        required: ['mediaId'],
      },
    }, async (params) => await this.handleGetMedia(params));

    this.registerTool({
      name: 'instagram_get_user_media',
      description: 'Get media from Instagram account',
      inputSchema: {
        type: 'object',
        properties: {
          limit: {
            type: 'number',
            description: 'Number of media to retrieve',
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
    }, async (params) => await this.handleGetUserMedia(params));

    this.registerTool({
      name: 'instagram_delete_media',
      description: 'Delete a media post',
      inputSchema: {
        type: 'object',
        properties: {
          mediaId: {
            type: 'string',
            description: 'Media ID to delete',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['mediaId'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleDeleteMedia(params));

    this.registerTool({
      name: 'instagram_get_comments',
      description: 'Get comments on a media post',
      inputSchema: {
        type: 'object',
        properties: {
          mediaId: {
            type: 'string',
            description: 'Media ID',
            required: true,
          },
          limit: {
            type: 'number',
            description: 'Number of comments',
            default: 20,
          },
        },
        required: ['mediaId'],
      },
    }, async (params) => await this.handleGetComments(params));

    this.registerTool({
      name: 'instagram_reply_comment',
      description: 'Reply to a comment on media',
      inputSchema: {
        type: 'object',
        properties: {
          commentId: {
            type: 'string',
            description: 'Comment ID to reply to',
            required: true,
          },
          message: {
            type: 'string',
            description: 'Reply text',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['commentId', 'message'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleReplyComment(params));

    this.registerTool({
      name: 'instagram_hide_comment',
      description: 'Hide a comment on your media',
      inputSchema: {
        type: 'object',
        properties: {
          commentId: {
            type: 'string',
            description: 'Comment ID to hide',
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
    }, async (params) => await this.handleHideComment(params));

    this.registerTool({
      name: 'instagram_get_insights',
      description: 'Get insights for media or account',
      inputSchema: {
        type: 'object',
        properties: {
          mediaId: {
            type: 'string',
            description: 'Media ID for post-specific insights',
          },
          metrics: {
            type: 'array',
            items: { type: 'string' },
            description: 'Metrics to retrieve',
            default: ['impressions', 'reach', 'engagement'],
          },
        },
      },
    }, async (params) => await this.handleGetInsights(params));

    this.registerTool({
      name: 'instagram_get_account_info',
      description: 'Get Instagram business account information',
      inputSchema: {
        type: 'object',
        properties: {},
      },
    }, async () => await this.handleGetAccountInfo());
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
   * Handle post media
   */
  private async handlePostMedia(params: Record<string, unknown>): Promise<ToolResult> {
    const caption = params.caption as string;
    const mediaUrl = params.mediaUrl as string;
    const mediaType = (params.mediaType as 'IMAGE' | 'VIDEO' | 'CAROUSEL') || 'IMAGE';
    const children = params.children as string[];
    const locationId = params.locationId as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('instagram_post_media', {
        caption, mediaUrl, mediaType, children, locationId,
      });
    }

    if (!this.instagramBusinessAccountId) {
      return {
        success: false,
        error: 'Instagram Business Account ID not configured',
        metadata: this.getMetadata(),
      };
    }

    try {
      // Step 1: Create media container
      const containerData: any = {
        image_url: mediaType === 'IMAGE' ? mediaUrl : undefined,
        video_url: mediaType === 'VIDEO' ? mediaUrl : undefined,
        media_type: mediaType,
        caption,
      };

      if (locationId) {
        containerData.location_id = locationId;
      }

      // For carousel, we need to create child containers first
      if (mediaType === 'CAROUSEL' && children && children.length > 0) {
        const childIds: string[] = [];
        
        for (const childUrl of children) {
          const childContainer = await this.apiRequest(
            `${this.instagramBusinessAccountId}/media`,
            'POST',
            {
              image_url: childUrl,
              media_type: 'IMAGE',
              is_carousel_item: true,
            }
          );
          childIds.push(childContainer.id);
        }

        containerData.children = childIds.join(',');
        containerData.media_type = 'CAROUSEL';
      }

      const containerResult = await this.apiRequest(
        `${this.instagramBusinessAccountId}/media`,
        'POST',
        containerData
      );

      // Step 2: Publish the media
      const publishResult = await this.apiRequest(
        `${this.instagramBusinessAccountId}/media_publish`,
        'POST',
        {
          creation_id: containerResult.id,
        }
      );

      return {
        success: true,
        data: {
          mediaId: publishResult.id,
          url: `https://instagram.com/p/${publishResult.id}`,
          caption,
          mediaType,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to post media',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle post story
   */
  private async handlePostStory(params: Record<string, unknown>): Promise<ToolResult> {
    const mediaUrl = params.mediaUrl as string;
    const mediaType = (params.mediaType as 'IMAGE' | 'VIDEO') || 'IMAGE';
    const stickerText = params.stickerText as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('instagram_post_story', { mediaUrl, mediaType, stickerText });
    }

    if (!this.instagramBusinessAccountId) {
      return {
        success: false,
        error: 'Instagram Business Account ID not configured',
        metadata: this.getMetadata(),
      };
    }

    try {
      // Create story media container
      const containerData: any = {
        image_url: mediaType === 'IMAGE' ? mediaUrl : undefined,
        video_url: mediaType === 'VIDEO' ? mediaUrl : undefined,
        media_type: mediaType === 'VIDEO' ? 'STORIES' : 'STORIES',
        share_to_feed: false,
      };

      const containerResult = await this.apiRequest(
        `${this.instagramBusinessAccountId}/media`,
        'POST',
        containerData
      );

      // Publish the story
      const publishResult = await this.apiRequest(
        `${this.instagramBusinessAccountId}/media_publish`,
        'POST',
        {
          creation_id: containerResult.id,
        }
      );

      return {
        success: true,
        data: {
          mediaId: publishResult.id,
          mediaType: 'story',
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to post story',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get media
   */
  private async handleGetMedia(params: Record<string, unknown>): Promise<ToolResult> {
    const mediaId = params.mediaId as string;

    try {
      const result = await this.apiRequest(mediaId, 'GET', {
        fields: 'id,caption,media_type,media_url,permalink,thumbnail_url,timestamp,like_count,comments_count',
      });

      const media: InstagramMedia = {
        id: result.id,
        mediaType: result.media_type as 'IMAGE' | 'VIDEO' | 'CAROUSEL',
        mediaUrl: result.media_url,
        thumbnailUrl: result.thumbnail_url,
        caption: result.caption,
        timestamp: result.timestamp,
        likeCount: result.like_count,
        commentsCount: result.comments_count,
      };

      return {
        success: true,
        data: media,
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get media',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get user media
   */
  private async handleGetUserMedia(params: Record<string, unknown>): Promise<ToolResult> {
    const limit = Math.min((params.limit as number) || 10, 100);
    const since = params.since as string;
    const until = params.until as string;

    if (!this.instagramBusinessAccountId) {
      return {
        success: false,
        error: 'Instagram Business Account ID not configured',
        metadata: this.getMetadata(),
      };
    }

    try {
      const requestData: any = {
        fields: 'id,caption,media_type,media_url,permalink,thumbnail_url,timestamp,like_count,comments_count',
        limit,
      };

      if (since) requestData.since = since;
      if (until) requestData.until = until;

      const result = await this.apiRequest(`${this.instagramBusinessAccountId}/media`, 'GET', requestData);

      const media: InstagramMedia[] = result.data?.map((item: any) => ({
        id: item.id,
        mediaType: item.media_type,
        mediaUrl: item.media_url,
        thumbnailUrl: item.thumbnail_url,
        caption: item.caption,
        timestamp: item.timestamp,
        likeCount: item.like_count,
        commentsCount: item.comments_count,
      })) || [];

      return {
        success: true,
        data: {
          media,
          count: media.length,
          paging: result.paging,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get user media',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle delete media
   */
  private async handleDeleteMedia(params: Record<string, unknown>): Promise<ToolResult> {
    const mediaId = params.mediaId as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('instagram_delete_media', { mediaId });
    }

    try {
      await this.apiRequest(mediaId, 'DELETE');

      return {
        success: true,
        data: {
          mediaId,
          deleted: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to delete media',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get comments
   */
  private async handleGetComments(params: Record<string, unknown>): Promise<ToolResult> {
    const mediaId = params.mediaId as string;
    const limit = Math.min((params.limit as number) || 20, 100);

    try {
      const result = await this.apiRequest(`${mediaId}/comments`, 'GET', {
        fields: 'id,from,hidden,like_count,message,timestamp,username',
        limit,
      });

      const comments: InstagramComment[] = result.data?.map((comment: any) => ({
        id: comment.id,
        username: comment.username || comment.from?.username,
        text: comment.message,
        timestamp: comment.timestamp,
        likeCount: comment.like_count,
      })) || [];

      return {
        success: true,
        data: {
          comments,
          count: comments.length,
          mediaId,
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
   * Handle reply comment
   */
  private async handleReplyComment(params: Record<string, unknown>): Promise<ToolResult> {
    const commentId = params.commentId as string;
    const message = params.message as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('instagram_reply_comment', { commentId, message });
    }

    try {
      const result = await this.apiRequest(`${commentId}/replies`, 'POST', {
        message,
      });

      return {
        success: true,
        data: {
          replyId: result.id,
          commentId,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to reply to comment',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle hide comment
   */
  private async handleHideComment(params: Record<string, unknown>): Promise<ToolResult> {
    const commentId = params.commentId as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('instagram_hide_comment', { commentId });
    }

    try {
      await this.apiRequest(commentId, 'POST', {
        hidden: true,
      });

      return {
        success: true,
        data: {
          commentId,
          hidden: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to hide comment',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get insights
   */
  private async handleGetInsights(params: Record<string, unknown>): Promise<ToolResult> {
    const mediaId = params.mediaId as string;
    const metrics = (params.metrics as string[]) || ['impressions', 'reach', 'engagement'];

    if (!this.instagramBusinessAccountId) {
      return {
        success: false,
        error: 'Instagram Business Account ID not configured',
        metadata: this.getMetadata(),
      };
    }

    try {
      let endpoint: string;
      if (mediaId) {
        endpoint = `${mediaId}/insights`;
      } else {
        endpoint = `${this.instagramBusinessAccountId}/insights`;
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
   * Handle get account info
   */
  private async handleGetAccountInfo(): Promise<ToolResult> {
    if (!this.instagramBusinessAccountId) {
      return {
        success: false,
        error: 'Instagram Business Account ID not configured',
        metadata: this.getMetadata(),
      };
    }

    try {
      const result = await this.apiRequest(this.instagramBusinessAccountId, 'GET', {
        fields: 'id,username,name,biography,profile_picture_url,website,followers_count,follows_count,media_count',
      });

      return {
        success: true,
        data: {
          id: result.id,
          username: result.username,
          name: result.name,
          biography: result.biography,
          profilePictureUrl: result.profile_picture_url,
          website: result.website,
          followersCount: result.followers_count,
          followsCount: result.follows_count,
          mediaCount: result.media_count,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get account info',
        metadata: this.getMetadata(),
      };
    }
  }
}

// Start server if run directly
if (process.argv[1]?.endsWith('instagram-server.ts')) {
  const server = new InstagramMCPServer({
    dryRunEnabled: process.env.DRY_RUN !== 'false',
    logging: {
      level: process.env.LOG_LEVEL || 'info',
    },
  });
  
  server.start().catch(console.error);
}

export default InstagramMCPServer;
