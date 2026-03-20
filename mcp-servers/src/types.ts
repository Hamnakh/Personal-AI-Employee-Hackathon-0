/**
 * Shared types for MCP Servers
 */

import { z } from 'zod';

// ============================================
// Base MCP Types
// ============================================

export interface MCPRequest {
  method: string;
  params?: Record<string, unknown>;
  id?: string | number;
}

export interface MCPResponse<T = unknown> {
  result?: T;
  error?: MCPError;
  id?: string | number;
}

export interface MCPError {
  code: number;
  message: string;
  data?: unknown;
}

// ============================================
// Tool Definition Types
// ============================================

export interface ToolDefinition {
  name: string;
  description: string;
  inputSchema: {
    type: 'object';
    properties: Record<string, unknown>;
    required?: string[];
  };
  dryRunSupported?: boolean;
}

export interface ToolResult<T = unknown> {
  success: boolean;
  data?: T;
  error?: string;
  dryRun?: boolean;
  metadata?: {
    duration_ms?: number;
    source?: string;
    timestamp?: string;
  };
}

// ============================================
// Server Configuration
// ============================================

export interface MCPServerConfig {
  name: string;
  version: string;
  description: string;
  port: number;
  dryRunEnabled: boolean;
  logging: {
    level: 'debug' | 'info' | 'warn' | 'error';
    file?: string;
  };
  rateLimit?: {
    requestsPerMinute: number;
    burstSize: number;
  };
}

// ============================================
// Email Types
// ============================================

export interface EmailMessage {
  id: string;
  from: { email: string; name?: string };
  to: Array<{ email: string; name?: string }>;
  subject: string;
  body: { text: string; html?: string };
  timestamp: string;
  labels: string[];
  attachments?: Array<{
    filename: string;
    mimeType: string;
    size: number;
  }>;
  threadId?: string;
}

export interface EmailSendParams {
  to: string[];
  subject: string;
  body: string;
  html?: boolean;
  cc?: string[];
  bcc?: string[];
  attachments?: Array<{ filename: string; content: string }>;
  dryRun?: boolean;
}

export interface EmailListParams {
  query?: string;
  labelIds?: string[];
  maxResults?: number;
  pageToken?: string;
}

// ============================================
// Browser Types
// ============================================

export interface BrowserNavigateParams {
  url: string;
  timeout?: number;
  waitForSelector?: string;
  dryRun?: boolean;
}

export interface BrowserScreenshotParams {
  fullPage?: boolean;
  selector?: string;
  format?: 'png' | 'jpeg';
  quality?: number;
  dryRun?: boolean;
}

export interface BrowserClickParams {
  selector: string;
  timeout?: number;
  dryRun?: boolean;
}

export interface BrowserFillParams {
  selector: string;
  value: string;
  delay?: number;
  dryRun?: boolean;
}

export interface BrowserEvaluateParams {
  script: string;
  args?: unknown[];
  dryRun?: boolean;
}

export interface BrowserContent {
  url: string;
  title: string;
  html: string;
  text: string;
  links: Array<{ text: string; href: string }>;
  images: Array<{ src: string; alt?: string }>;
  timestamp: string;
}

// ============================================
// Twitter Types
// ============================================

export interface TwitterTweetParams {
  text: string;
  media?: string[];
  replyTo?: string;
  quoteTweetId?: string;
  dryRun?: boolean;
}

export interface TwitterSearchParams {
  query: string;
  maxResults?: number;
  since?: string;
  until?: string;
  lang?: string;
}

export interface TwitterUser {
  id: string;
  username: string;
  name: string;
  verified: boolean;
  followersCount: number;
  followingCount: number;
  description?: string;
  profileImageUrl?: string;
}

export interface TwitterTweet {
  id: string;
  text: string;
  author: TwitterUser;
  createdAt: string;
  metrics: {
    retweets: number;
    likes: number;
    replies: number;
    quotes: number;
  };
  inReplyTo?: string;
  quotedTweet?: TwitterTweet;
}

// ============================================
// Facebook Types
// ============================================

export interface FacebookPostParams {
  message: string;
  link?: string;
  photo?: string;
  privacy?: 'EVERYONE' | 'ALL_FRIENDS' | 'FRIENDS_OF_FRIENDS' | 'SELF';
  dryRun?: boolean;
}

export interface FacebookPage {
  id: string;
  name: string;
  category: string;
  followers: number;
}

export interface FacebookPost {
  id: string;
  message?: string;
  story?: string;
  createdTime: string;
  type: 'status' | 'photo' | 'link' | 'video';
  likes: number;
  comments: number;
  shares?: number;
}

export interface FacebookComment {
  id: string;
  from: { id: string; name: string };
  message: string;
  createdTime: string;
  likeCount: number;
}

// ============================================
// Instagram Types
// ============================================

export interface InstagramMediaParams {
  caption: string;
  mediaUrl: string;
  mediaType: 'IMAGE' | 'VIDEO' | 'CAROUSEL';
  children?: string[];
  dryRun?: boolean;
}

export interface InstagramStoryParams {
  mediaUrl: string;
  mediaType: 'IMAGE' | 'VIDEO';
  stickerText?: string;
  dryRun?: boolean;
}

export interface InstagramMedia {
  id: string;
  mediaType: 'IMAGE' | 'VIDEO' | 'CAROUSEL';
  mediaUrl: string;
  thumbnailUrl?: string;
  caption?: string;
  timestamp: string;
  likeCount?: number;
  commentsCount?: number;
}

export interface InstagramComment {
  id: string;
  username: string;
  text: string;
  timestamp: string;
  likeCount?: number;
}

// ============================================
// Calendar Types
// ============================================

export interface CalendarEvent {
  id: string;
  summary: string;
  description?: string;
  start: { dateTime: string; timeZone?: string };
  end: { dateTime: string; timeZone?: string };
  location?: string;
  attendees?: Array<{ email: string; name?: string; responseStatus?: string }>;
  organizer?: { email: string; name?: string };
  status: 'confirmed' | 'tentative' | 'cancelled';
  htmlLink?: string;
  reminders?: {
    useDefault: boolean;
    overrides?: Array<{ method: 'email' | 'popup'; minutes: number }>;
  };
  recurrence?: string[];
}

export interface CalendarCreateParams {
  summary: string;
  description?: string;
  start: { dateTime: string; timeZone?: string };
  end: { dateTime: string; timeZone?: string };
  location?: string;
  attendees?: string[];
  reminders?: Array<{ method: 'email' | 'popup'; minutes: number }>;
  recurrence?: string[];
  dryRun?: boolean;
}

export interface CalendarListParams {
  calendarId?: string;
  timeMin?: string;
  timeMax?: string;
  maxResults?: number;
  orderBy?: 'startTime' | 'updated';
  singleEvents?: boolean;
}

export interface CalendarFreeBusyParams {
  startTime: string;
  endTime: string;
  attendees?: string[];
  timeZone?: string;
}

export interface CalendarFreeBusyResult {
  calendars: Record<string, {
    busy: Array<{ start: string; end: string }>;
    errors?: Array<{ domain: string; reason: string }>;
  }>;
}

// ============================================
// Response Schemas (Zod)
// ============================================

export const ToolResultSchema = z.object({
  success: z.boolean(),
  data: z.unknown().optional(),
  error: z.string().optional(),
  dryRun: z.boolean().optional(),
  metadata: z.object({
    duration_ms: z.number().optional(),
    source: z.string().optional(),
    timestamp: z.string().optional(),
  }).optional(),
});

export const EmailMessageSchema = z.object({
  id: z.string(),
  from: z.object({ email: z.string(), name: z.string().optional() }),
  to: z.array(z.object({ email: z.string(), name: z.string().optional() })),
  subject: z.string(),
  body: z.object({ text: z.string(), html: z.string().optional() }),
  timestamp: z.string(),
  labels: z.array(z.string()),
  attachments: z.array(z.object({
    filename: z.string(),
    mimeType: z.string(),
    size: z.number(),
  })).optional(),
  threadId: z.string().optional(),
});

export const CalendarEventSchema = z.object({
  id: z.string(),
  summary: z.string(),
  description: z.string().optional(),
  start: z.object({ dateTime: z.string(), timeZone: z.string().optional() }),
  end: z.object({ dateTime: z.string(), timeZone: z.string().optional() }),
  location: z.string().optional(),
  attendees: z.array(z.object({
    email: z.string(),
    name: z.string().optional(),
    responseStatus: z.string().optional(),
  })).optional(),
  status: z.enum(['confirmed', 'tentative', 'cancelled']),
  htmlLink: z.string().optional(),
});
