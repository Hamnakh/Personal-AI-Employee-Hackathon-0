/**
 * Email MCP Server
 * 
 * Provides email functionality via Gmail API:
 * - Read/list emails
 * - Send emails
 * - Search emails
 * - Manage labels
 * - Handle attachments
 * 
 * Supports dry-run mode for development.
 */

import { BaseMCPServer } from './base-server.js';
import { ToolResult, EmailMessage, EmailSendParams, EmailListParams, MCPServerConfig } from './types.js';

// Default configuration
const DEFAULT_CONFIG: MCPServerConfig = {
  name: 'email-mcp',
  version: '1.0.0',
  description: 'Email management via Gmail API',
  port: 3001,
  dryRunEnabled: true,
  logging: {
    level: 'info',
  },
  rateLimit: {
    requestsPerMinute: 100,
    burstSize: 20,
  },
};

export class EmailMCPServer extends BaseMCPServer {
  private gmailClient: unknown = null;
  private userId: string = 'me';

  constructor(config: Partial<MCPServerConfig> = {}) {
    super({ ...DEFAULT_CONFIG, ...config });
    this.initializeTools();
  }

  /**
   * Initialize all email tools
   */
  private initializeTools(): void {
    this.registerTool({
      name: 'email_list',
      description: 'List emails from Gmail with optional filtering',
      inputSchema: {
        type: 'object',
        properties: {
          query: {
            type: 'string',
            description: 'Gmail search query (e.g., "from:boss@company.com is:unread")',
          },
          labelIds: {
            type: 'array',
            items: { type: 'string' },
            description: 'Label IDs to filter by (e.g., ["INBOX", "UNREAD"])',
          },
          maxResults: {
            type: 'number',
            description: 'Maximum number of results (default: 10, max: 500)',
            default: 10,
          },
          pageToken: {
            type: 'string',
            description: 'Page token for pagination',
          },
          includeBody: {
            type: 'boolean',
            description: 'Include email body in results',
            default: false,
          },
        },
      },
      dryRunSupported: true,
    }, async (params) => await this.handleListEmails(params));

    this.registerTool({
      name: 'email_send',
      description: 'Send an email via Gmail',
      inputSchema: {
        type: 'object',
        properties: {
          to: {
            type: 'array',
            items: { type: 'string' },
            description: 'Recipient email addresses',
            required: true,
          },
          subject: {
            type: 'string',
            description: 'Email subject',
            required: true,
          },
          body: {
            type: 'string',
            description: 'Email body text',
            required: true,
          },
          html: {
            type: 'boolean',
            description: 'Whether body is HTML (default: false)',
            default: false,
          },
          cc: {
            type: 'array',
            items: { type: 'string' },
            description: 'CC recipients',
          },
          bcc: {
            type: 'array',
            items: { type: 'string' },
            description: 'BCC recipients',
          },
          attachments: {
            type: 'array',
            items: {
              type: 'object',
              properties: {
                filename: { type: 'string' },
                content: { type: 'string' },
              },
            },
            description: 'Attachments (filename and base64 content)',
          },
          dryRun: {
            type: 'boolean',
            description: 'If true, don\'t actually send (dry-run mode)',
          },
        },
        required: ['to', 'subject', 'body'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleSendEmail(params));

    this.registerTool({
      name: 'email_get',
      description: 'Get a specific email by ID',
      inputSchema: {
        type: 'object',
        properties: {
          messageId: {
            type: 'string',
            description: 'Gmail message ID',
            required: true,
          },
          format: {
            type: 'string',
            enum: ['full', 'minimal', 'metadata'],
            description: 'Response format',
            default: 'full',
          },
        },
        required: ['messageId'],
      },
    }, async (params) => await this.handleGetEmail(params));

    this.registerTool({
      name: 'email_reply',
      description: 'Reply to an email',
      inputSchema: {
        type: 'object',
        properties: {
          messageId: {
            type: 'string',
            description: 'Message ID to reply to',
            required: true,
          },
          body: {
            type: 'string',
            description: 'Reply body',
            required: true,
          },
          html: {
            type: 'boolean',
            description: 'Whether body is HTML',
            default: false,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['messageId', 'body'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleReplyEmail(params));

    this.registerTool({
      name: 'email_delete',
      description: 'Delete an email',
      inputSchema: {
        type: 'object',
        properties: {
          messageId: {
            type: 'string',
            description: 'Message ID to delete',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['messageId'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleDeleteEmail(params));

    this.registerTool({
      name: 'email_label',
      description: 'Add or remove labels from an email',
      inputSchema: {
        type: 'object',
        properties: {
          messageId: {
            type: 'string',
            description: 'Message ID',
            required: true,
          },
          addLabels: {
            type: 'array',
            items: { type: 'string' },
            description: 'Labels to add',
          },
          removeLabels: {
            type: 'array',
            items: { type: 'string' },
            description: 'Labels to remove',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['messageId'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleLabelEmail(params));

    this.registerTool({
      name: 'email_search',
      description: 'Search emails with advanced filters',
      inputSchema: {
        type: 'object',
        properties: {
          from: {
            type: 'string',
            description: 'Sender email or name',
          },
          to: {
            type: 'string',
            description: 'Recipient email',
          },
          subject: {
            type: 'string',
            description: 'Subject keywords',
          },
          hasAttachment: {
            type: 'boolean',
            description: 'Filter for emails with attachments',
          },
          after: {
            type: 'string',
            description: 'After date (YYYY/MM/DD)',
          },
          before: {
            type: 'string',
            description: 'Before date (YYYY/MM/DD)',
          },
          isUnread: {
            type: 'boolean',
            description: 'Filter for unread emails',
          },
          maxResults: {
            type: 'number',
            description: 'Maximum results',
            default: 20,
          },
        },
      },
    }, async (params) => await this.handleSearchEmails(params));

    this.registerTool({
      name: 'email_unread_count',
      description: 'Get count of unread emails',
      inputSchema: {
        type: 'object',
        properties: {
          label: {
            type: 'string',
            description: 'Specific label to count (default: INBOX)',
          },
        },
      },
    }, async (params) => await this.handleUnreadCount(params));
  }

  /**
   * Handle list emails
   */
  private async handleListEmails(params: Record<string, unknown>): Promise<ToolResult> {
    const listParams: EmailListParams = {
      query: params.query as string,
      labelIds: params.labelIds as string[],
      maxResults: Math.min((params.maxResults as number) || 10, 500),
      pageToken: params.pageToken as string,
    };

    if (this.isDryRun(params)) {
      return this.createDryRunResult('email_list', listParams);
    }

    try {
      const messages = await this.listEmails(listParams);
      const includeBody = params.includeBody === true;

      let resultMessages = messages;
      if (includeBody) {
        resultMessages = await Promise.all(
          messages.map(async (msg) => await this.getEmailDetails(msg.id))
        );
      }

      return {
        success: true,
        data: {
          messages: resultMessages,
          count: resultMessages.length,
          hasMore: messages.length === listParams.maxResults,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to list emails',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle send email
   */
  private async handleSendEmail(params: Record<string, unknown>): Promise<ToolResult> {
    const sendParams: EmailSendParams = {
      to: params.to as string[],
      subject: params.subject as string,
      body: params.body as string,
      html: params.html as boolean,
      cc: params.cc as string[],
      bcc: params.bcc as string[],
      attachments: params.attachments as Array<{ filename: string; content: string }>,
      dryRun: params.dryRun as boolean,
    };

    if (this.isDryRun(params)) {
      return this.createDryRunResult('email_send', sendParams);
    }

    try {
      const messageId = await this.sendEmail(sendParams);
      return {
        success: true,
        data: {
          messageId,
          status: 'sent',
          recipients: sendParams.to,
          subject: sendParams.subject,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to send email',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get email
   */
  private async handleGetEmail(params: Record<string, unknown>): Promise<ToolResult> {
    const messageId = params.messageId as string;
    const format = (params.format as string) || 'full';

    if (!messageId) {
      return {
        success: false,
        error: 'messageId is required',
        metadata: this.getMetadata(),
      };
    }

    try {
      const email = await this.getEmailDetails(messageId, format);
      return {
        success: true,
        data: email,
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get email',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle reply email
   */
  private async handleReplyEmail(params: Record<string, unknown>): Promise<ToolResult> {
    const messageId = params.messageId as string;
    const body = params.body as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('email_reply', { messageId, body });
    }

    try {
      const replyId = await this.replyToEmail(messageId, body);
      return {
        success: true,
        data: {
          messageId: replyId,
          inReplyTo: messageId,
          status: 'sent',
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to reply',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle delete email
   */
  private async handleDeleteEmail(params: Record<string, unknown>): Promise<ToolResult> {
    const messageId = params.messageId as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('email_delete', { messageId });
    }

    try {
      await this.deleteEmail(messageId);
      return {
        success: true,
        data: {
          messageId,
          status: 'deleted',
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to delete email',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle label email
   */
  private async handleLabelEmail(params: Record<string, unknown>): Promise<ToolResult> {
    const messageId = params.messageId as string;
    const addLabels = params.addLabels as string[];
    const removeLabels = params.removeLabels as string[];

    if (this.isDryRun(params)) {
      return this.createDryRunResult('email_label', { messageId, addLabels, removeLabels });
    }

    try {
      await this.modifyLabels(messageId, addLabels, removeLabels);
      return {
        success: true,
        data: {
          messageId,
          addedLabels: addLabels || [],
          removedLabels: removeLabels || [],
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to modify labels',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle search emails
   */
  private async handleSearchEmails(params: Record<string, unknown>): Promise<ToolResult> {
    const queryParts: string[] = [];

    if (params.from) queryParts.push(`from:${params.from}`);
    if (params.to) queryParts.push(`to:${params.to}`);
    if (params.subject) queryParts.push(`subject:${params.subject}`);
    if (params.hasAttachment) queryParts.push('has:attachment');
    if (params.after) queryParts.push(`after:${params.after}`);
    if (params.before) queryParts.push(`before:${params.before}`);
    if (params.isUnread) queryParts.push('is:unread');

    const query = queryParts.join(' ');
    const maxResults = Math.min((params.maxResults as number) || 20, 500);

    try {
      const messages = await this.listEmails({ query, maxResults });
      return {
        success: true,
        data: {
          query,
          messages,
          count: messages.length,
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
   * Handle unread count
   */
  private async handleUnreadCount(params: Record<string, unknown>): Promise<ToolResult> {
    const label = (params.label as string) || 'INBOX';

    try {
      const count = await this.getUnreadCount(label);
      return {
        success: true,
        data: {
          label,
          unreadCount: count,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get unread count',
        metadata: this.getMetadata(),
      };
    }
  }

  // ============================================
  // Gmail API Implementation Methods
  // ============================================

  private async listEmails(params: EmailListParams): Promise<Partial<EmailMessage>[]> {
    // TODO: Implement actual Gmail API call
    // This is a mock implementation for structure
    const { gmail } = await this.getGmailClient();
    
    const response = await gmail.users.messages.list({
      userId: this.userId,
      q: params.query,
      labelIds: params.labelIds,
      maxResults: params.maxResults,
      pageToken: params.pageToken,
    });

    return response.data.messages?.map((msg) => ({
      id: msg.id || '',
      threadId: msg.threadId,
    })) || [];
  }

  private async getEmailDetails(messageId: string, format: string = 'full'): Promise<EmailMessage> {
    const { gmail } = await this.getGmailClient();
    
    const response = await gmail.users.messages.get({
      userId: this.userId,
      id: messageId,
      format: format === 'metadata' ? 'metadata' : 'full',
    });

    const payload = response.data.payload || {};
    const headers = payload.headers || [];

    const getHeader = (name: string) => 
      headers.find((h: any) => h.name?.toLowerCase() === name.toLowerCase())?.value || '';

    return {
      id: response.data.id || '',
      threadId: response.data.threadId,
      from: { email: getHeader('from'), name: getHeader('from') },
      to: [{ email: getHeader('to') }],
      subject: getHeader('subject'),
      body: {
        text: this.extractBody(payload),
        html: undefined,
      },
      timestamp: new Date(parseInt(response.data.internalDate || '0')).toISOString(),
      labels: response.data.labelIds || [],
    };
  }

  private async sendEmail(params: EmailSendParams): Promise<string> {
    const { gmail } = await this.getGmailClient();
    
    const raw = this.createEmailRaw(params);
    
    const response = await gmail.users.messages.send({
      userId: this.userId,
      requestBody: { raw },
    });

    return response.data.id || '';
  }

  private async replyToEmail(messageId: string, body: string): Promise<string> {
    const originalEmail = await this.getEmailDetails(messageId);
    
    const replyParams: EmailSendParams = {
      to: [originalEmail.from.email],
      subject: `Re: ${originalEmail.subject}`,
      body,
      attachments: [],
    };

    return await this.sendEmail(replyParams);
  }

  private async deleteEmail(messageId: string): Promise<void> {
    const { gmail } = await this.getGmailClient();
    
    await gmail.users.messages.trash({
      userId: this.userId,
      id: messageId,
    });
  }

  private async modifyLabels(
    messageId: string,
    addLabels?: string[],
    removeLabels?: string[]
  ): Promise<void> {
    const { gmail } = await this.getGmailClient();
    
    await gmail.users.messages.modify({
      userId: this.userId,
      id: messageId,
      requestBody: {
        addLabelIds: addLabels,
        removeLabelIds: removeLabels,
      },
    });
  }

  private async getUnreadCount(label: string): Promise<number> {
    const { gmail } = await this.getGmailClient();
    
    const response = await gmail.users.messages.list({
      userId: this.userId,
      q: `is:unread label:${label}`,
      maxResults: 1,
    });

    // Gmail doesn't return total count, so we estimate
    // For accurate count, iterate through all pages
    return response.data.resultSizeEstimate || 0;
  }

  // ============================================
  // Helper Methods
  // ============================================

  private async getGmailClient(): Promise<{ gmail: any }> {
    if (!this.gmailClient) {
      const { google } = await import('googleapis');
      const auth = await google.auth.getClient({
        scopes: ['https://www.googleapis.com/auth/gmail.modify'],
      });
      this.gmailClient = google.gmail({ version: 'v1', auth });
    }
    return { gmail: this.gmailClient };
  }

  private createEmailRaw(params: EmailSendParams): string {
    const to = params.to.join(', ');
    const cc = params.cc?.join(', ');
    const bcc = params.bcc?.join(', ');

    let headers = [
      `From: ${process.env.GMAIL_FROM || 'me'}`,
      `To: ${to}`,
      `Subject: ${params.subject}`,
      `MIME-Version: 1.0`,
    ];

    if (cc) headers.push(`Cc: ${cc}`);
    if (bcc) headers.push(`Bcc: ${bcc}`);

    const contentType = params.html ? 'text/html; charset=utf-8' : 'text/plain; charset=utf-8';
    headers.push(`Content-Type: ${contentType}`);
    headers.push('');
    headers.push(params.body);

    return Buffer.from(headers.join('\n')).toString('base64').replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  }

  private extractBody(payload: any): string {
    if (payload.body?.data) {
      return Buffer.from(payload.body.data, 'base64').toString('utf-8');
    }
    
    if (payload.parts) {
      for (const part of payload.parts) {
        if (part.mimeType === 'text/plain' && part.body?.data) {
          return Buffer.from(part.body.data, 'base64').toString('utf-8');
        }
      }
      // Fallback to HTML
      for (const part of payload.parts) {
        if (part.mimeType === 'text/html' && part.body?.data) {
          return Buffer.from(part.body.data, 'base64').toString('utf-8');
        }
      }
    }
    
    return '';
  }
}

// Start server if run directly
if (process.argv[1]?.endsWith('email-server.ts')) {
  const server = new EmailMCPServer({
    dryRunEnabled: process.env.DRY_RUN !== 'false',
    logging: {
      level: process.env.LOG_LEVEL || 'info',
    },
  });
  
  server.start().catch(console.error);
}

export default EmailMCPServer;
