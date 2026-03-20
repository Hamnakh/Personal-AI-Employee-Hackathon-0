/**
 * Base MCP Server Class
 * 
 * Provides common functionality for all MCP servers:
 * - Stdio transport handling
 * - JSON-RPC protocol
 * - Tool registration and execution
 * - Dry-run mode support
 * - Logging
 * - Error handling
 */

import { EventEmitter } from 'events';
import { createInterface } from 'readline';
import {
  ToolDefinition,
  ToolResult,
  MCPServerConfig,
  MCPRequest,
  MCPResponse,
  MCPError,
} from './types.js';

export abstract class BaseMCPServer extends EventEmitter {
  protected config: MCPServerConfig;
  protected tools: Map<string, ToolDefinition> = new Map();
  protected handlers: Map<string, (params: Record<string, unknown>) => Promise<ToolResult>> = new Map();
  protected isRunning: boolean = false;
  protected logger: Logger;

  constructor(config: MCPServerConfig) {
    super();
    this.config = config;
    this.logger = new Logger(config.name, config.logging.level);
    
    // Register built-in tools
    this.registerBuiltInTools();
  }

  /**
   * Register a tool with its handler
   */
  protected registerTool(
    definition: ToolDefinition,
    handler: (params: Record<string, unknown>) => Promise<ToolResult>
  ): void {
    this.tools.set(definition.name, definition);
    this.handlers.set(definition.name, handler);
    this.logger.info(`Registered tool: ${definition.name}`);
  }

  /**
   * Register built-in introspection tools
   */
  private registerBuiltInTools(): void {
    this.registerTool({
      name: 'list_tools',
      description: 'List all available tools for this MCP server',
      inputSchema: {
        type: 'object',
        properties: {},
      },
    }, async () => {
      const tools = Array.from(this.tools.values());
      return {
        success: true,
        data: { tools },
        metadata: this.getMetadata(),
      };
    });

    this.registerTool({
      name: 'get_server_info',
      description: 'Get information about this MCP server',
      inputSchema: {
        type: 'object',
        properties: {},
      },
    }, async () => {
      return {
        success: true,
        data: {
          name: this.config.name,
          version: this.config.version,
          description: this.config.description,
          dryRunEnabled: this.config.dryRunEnabled,
          tools: Array.from(this.tools.keys()),
        },
        metadata: this.getMetadata(),
      };
    });
  }

  /**
   * Get metadata for responses
   */
  protected getMetadata(): { duration_ms?: number; source: string; timestamp: string } {
    return {
      source: this.config.name,
      timestamp: new Date().toISOString(),
    };
  }

  /**
   * Check if dry-run mode is enabled
   */
  protected isDryRun(params: Record<string, unknown>): boolean {
    if (!this.config.dryRunEnabled) return false;
    return params.dryRun === true;
  }

  /**
   * Create a dry-run result
   */
  protected createDryRunResult<T>(action: string, params: Record<string, unknown>): ToolResult<T> {
    return {
      success: true,
      data: {
        dryRun: true,
        action,
        wouldExecute: params,
        message: `Dry run: Would execute ${action} with provided parameters`,
      } as T,
      dryRun: true,
      metadata: this.getMetadata(),
    };
  }

  /**
   * Handle incoming JSON-RPC request
   */
  async handleRequest(request: MCPRequest): Promise<MCPResponse> {
    const startTime = Date.now();
    
    try {
      this.logger.debug(`Received request: ${request.method}`);

      // Handle tools/list
      if (request.method === 'tools/list') {
        return {
          result: {
            tools: Array.from(this.tools.values()),
          },
          id: request.id,
        };
      }

      // Handle tools/call
      if (request.method === 'tools/call') {
        const params = request.params as { name: string; arguments?: Record<string, unknown> };
        return await this.handleToolCall(params.name, params.arguments || {}, request.id);
      }

      // Handle initialize
      if (request.method === 'initialize') {
        return {
          result: {
            protocolVersion: '2024-11-05',
            capabilities: {
              tools: {},
            },
            serverInfo: {
              name: this.config.name,
              version: this.config.version,
            },
          },
          id: request.id,
        };
      }

      // Handle notifications
      if (request.method === 'notifications/initialized') {
        this.logger.info('Client initialized');
        return { id: request.id };
      }

      // Unknown method
      return {
        error: {
          code: -32601,
          message: `Method not found: ${request.method}`,
        },
        id: request.id,
      };

    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      this.logger.error(`Request error: ${errorMessage}`);
      
      return {
        error: {
          code: -32603,
          message: errorMessage,
        },
        id: request.id,
      };
    }
  }

  /**
   * Handle tool call
   */
  private async handleToolCall(
    toolName: string,
    args: Record<string, unknown>,
    requestId?: string | number
  ): Promise<MCPResponse> {
    const handler = this.handlers.get(toolName);
    
    if (!handler) {
      return {
        error: {
          code: -32602,
          message: `Tool not found: ${toolName}`,
        },
        id: requestId,
      };
    }

    try {
      const result = await handler(args);
      
      return {
        result: {
          content: [
            {
              type: 'text',
              text: JSON.stringify(result, null, 2),
            },
          ],
        },
        id: requestId,
      };
    } catch (error) {
      const errorMessage = error instanceof Error ? error.message : 'Tool execution failed';
      return {
        error: {
          code: -32000,
          message: errorMessage,
        },
        id: requestId,
      };
    }
  }

  /**
   * Start the server (stdio transport)
   */
  async start(): Promise<void> {
    if (this.isRunning) {
      this.logger.warn('Server is already running');
      return;
    }

    this.isRunning = true;
    this.logger.info(`Starting ${this.config.name} MCP server...`);

    const rl = createInterface({
      input: process.stdin,
      output: process.stdout,
      terminal: false,
    });

    rl.on('line', async (line) => {
      try {
        const request: MCPRequest = JSON.parse(line.trim());
        const response = await this.handleRequest(request);
        
        if (response.result !== undefined || response.error !== undefined) {
          console.log(JSON.stringify(response));
        }
      } catch (error) {
        const errorMessage = error instanceof Error ? error.message : 'Parse error';
        console.log(JSON.stringify({
          jsonrpc: '2.0',
          error: {
            code: -32700,
            message: errorMessage,
          },
          id: null,
        }));
      }
    });

    rl.on('close', () => {
      this.logger.info('Stdin closed, shutting down...');
      this.stop();
    });

    this.logger.info(`${this.config.name} MCP server started (stdio)`);
    this.emit('started');
  }

  /**
   * Stop the server
   */
  async stop(): Promise<void> {
    if (!this.isRunning) return;
    
    this.isRunning = false;
    this.logger.info(`${this.config.name} MCP server stopped`);
    this.emit('stopped');
  }

  /**
   * Get server status
   */
  getStatus(): {
    running: boolean;
    name: string;
    version: string;
    toolCount: number;
  } {
    return {
      running: this.isRunning,
      name: this.config.name,
      version: this.config.version,
      toolCount: this.tools.size,
    };
  }
}

/**
 * Simple logger utility
 */
class Logger {
  private name: string;
  private level: string;

  constructor(name: string, level: string = 'info') {
    this.name = name;
    this.level = level;
  }

  private shouldLog(level: string): boolean {
    const levels = { debug: 0, info: 1, warn: 2, error: 3 };
    return (levels[level as keyof typeof levels] ?? 1) >= (levels[this.level as keyof typeof levels] ?? 1);
  }

  debug(message: string): void {
    if (this.shouldLog('debug')) {
      console.error(JSON.stringify({
        timestamp: new Date().toISOString(),
        level: 'DEBUG',
        server: this.name,
        message,
      }));
    }
  }

  info(message: string): void {
    if (this.shouldLog('info')) {
      console.error(JSON.stringify({
        timestamp: new Date().toISOString(),
        level: 'INFO',
        server: this.name,
        message,
      }));
    }
  }

  warn(message: string): void {
    if (this.shouldLog('warn')) {
      console.error(JSON.stringify({
        timestamp: new Date().toISOString(),
        level: 'WARN',
        server: this.name,
        message,
      }));
    }
  }

  error(message: string): void {
    if (this.shouldLog('error')) {
      console.error(JSON.stringify({
        timestamp: new Date().toISOString(),
        level: 'ERROR',
        server: this.name,
        message,
      }));
    }
  }
}
