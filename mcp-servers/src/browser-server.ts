/**
 * Browser MCP Server
 * 
 * Provides browser automation via Puppeteer:
 * - Navigate to URLs
 * - Take screenshots
 * - Click elements
 * - Fill forms
 * - Execute JavaScript
 * - Extract content
 * 
 * Supports dry-run mode for development.
 */

import { BaseMCPServer } from './base-server.js';
import { ToolResult, BrowserContent, MCPServerConfig } from './types.js';
import type { Browser, Page } from 'puppeteer';

// Default configuration
const DEFAULT_CONFIG: MCPServerConfig = {
  name: 'browser-mcp',
  version: '1.0.0',
  description: 'Browser automation via Puppeteer',
  port: 3002,
  dryRunEnabled: true,
  logging: {
    level: 'info',
  },
  rateLimit: {
    requestsPerMinute: 30,
    burstSize: 5,
  },
};

export class BrowserMCPServer extends BaseMCPServer {
  private browser: Browser | null = null;
  private page: Page | null = null;
  private currentUrl: string = '';

  constructor(config: Partial<MCPServerConfig> = {}) {
    super({ ...DEFAULT_CONFIG, ...config });
    this.initializeTools();
  }

  /**
   * Initialize all browser tools
   */
  private initializeTools(): void {
    this.registerTool({
      name: 'browser_navigate',
      description: 'Navigate to a URL and wait for page to load',
      inputSchema: {
        type: 'object',
        properties: {
          url: {
            type: 'string',
            description: 'URL to navigate to',
            required: true,
          },
          timeout: {
            type: 'number',
            description: 'Navigation timeout in ms (default: 30000)',
            default: 30000,
          },
          waitForSelector: {
            type: 'string',
            description: 'CSS selector to wait for before returning',
          },
          waitForNetworkIdle: {
            type: 'boolean',
            description: 'Wait for network to be idle',
            default: false,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['url'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleNavigate(params));

    this.registerTool({
      name: 'browser_screenshot',
      description: 'Take a screenshot of the current page',
      inputSchema: {
        type: 'object',
        properties: {
          fullPage: {
            type: 'boolean',
            description: 'Capture full page scroll',
            default: false,
          },
          selector: {
            type: 'string',
            description: 'CSS selector to screenshot specific element',
          },
          format: {
            type: 'string',
            enum: ['png', 'jpeg'],
            description: 'Image format',
            default: 'png',
          },
          quality: {
            type: 'number',
            description: 'JPEG quality (0-100)',
            default: 80,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
      },
      dryRunSupported: true,
    }, async (params) => await this.handleScreenshot(params));

    this.registerTool({
      name: 'browser_click',
      description: 'Click an element on the page',
      inputSchema: {
        type: 'object',
        properties: {
          selector: {
            type: 'string',
            description: 'CSS selector of element to click',
            required: true,
          },
          timeout: {
            type: 'number',
            description: 'Timeout in ms (default: 5000)',
            default: 5000,
          },
          clickCount: {
            type: 'number',
            description: 'Number of clicks',
            default: 1,
          },
          button: {
            type: 'string',
            enum: ['left', 'right', 'middle'],
            description: 'Mouse button',
            default: 'left',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['selector'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleClick(params));

    this.registerTool({
      name: 'browser_fill',
      description: 'Fill a form field with text',
      inputSchema: {
        type: 'object',
        properties: {
          selector: {
            type: 'string',
            description: 'CSS selector of input field',
            required: true,
          },
          value: {
            type: 'string',
            description: 'Text to fill',
            required: true,
          },
          delay: {
            type: 'number',
            description: 'Delay between keystrokes in ms',
            default: 0,
          },
          clear: {
            type: 'boolean',
            description: 'Clear field before filling',
            default: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['selector', 'value'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleFill(params));

    this.registerTool({
      name: 'browser_evaluate',
      description: 'Execute JavaScript in the browser context',
      inputSchema: {
        type: 'object',
        properties: {
          script: {
            type: 'string',
            description: 'JavaScript code to execute',
            required: true,
          },
          args: {
            type: 'array',
            description: 'Arguments to pass to the script',
            items: {},
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['script'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleEvaluate(params));

    this.registerTool({
      name: 'browser_get_content',
      description: 'Extract content from the current page',
      inputSchema: {
        type: 'object',
        properties: {
          selector: {
            type: 'string',
            description: 'CSS selector to extract from (default: body)',
          },
          includeLinks: {
            type: 'boolean',
            description: 'Include links in output',
            default: true,
          },
          includeImages: {
            type: 'boolean',
            description: 'Include images in output',
            default: true,
          },
          textOnly: {
            type: 'boolean',
            description: 'Return only text content',
            default: false,
          },
        },
      },
    }, async (params) => await this.handleGetContent(params));

    this.registerTool({
      name: 'browser_select',
      description: 'Select an option in a dropdown',
      inputSchema: {
        type: 'object',
        properties: {
          selector: {
            type: 'string',
            description: 'CSS selector for select element',
            required: true,
          },
          value: {
            type: 'string',
            description: 'Option value to select',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['selector', 'value'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleSelect(params));

    this.registerTool({
      name: 'browser_hover',
      description: 'Hover over an element',
      inputSchema: {
        type: 'object',
        properties: {
          selector: {
            type: 'string',
            description: 'CSS selector of element to hover',
            required: true,
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['selector'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleHover(params));

    this.registerTool({
      name: 'browser_wait',
      description: 'Wait for a condition or time duration',
      inputSchema: {
        type: 'object',
        properties: {
          milliseconds: {
            type: 'number',
            description: 'Time to wait in ms',
          },
          selector: {
            type: 'string',
            description: 'CSS selector to wait for',
          },
          selectorHidden: {
            type: 'string',
            description: 'Wait for selector to be hidden',
          },
          navigation: {
            type: 'boolean',
            description: 'Wait for navigation to complete',
          },
          timeout: {
            type: 'number',
            description: 'Timeout in ms (default: 30000)',
            default: 30000,
          },
        },
      },
    }, async (params) => await this.handleWait(params));

    this.registerTool({
      name: 'browser_scroll',
      description: 'Scroll the page',
      inputSchema: {
        type: 'object',
        properties: {
          x: {
            type: 'number',
            description: 'Horizontal scroll position',
            default: 0,
          },
          y: {
            type: 'number',
            description: 'Vertical scroll position',
            default: 0,
          },
          selector: {
            type: 'string',
            description: 'Scroll element into view',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
      },
      dryRunSupported: true,
    }, async (params) => await this.handleScroll(params));

    this.registerTool({
      name: 'browser_download',
      description: 'Download a file from the current page',
      inputSchema: {
        type: 'object',
        properties: {
          url: {
            type: 'string',
            description: 'URL to download from',
            required: true,
          },
          filename: {
            type: 'string',
            description: 'Save filename',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['url'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleDownload(params));

    this.registerTool({
      name: 'browser_close',
      description: 'Close the browser',
      inputSchema: {
        type: 'object',
        properties: {},
      },
    }, async () => await this handleClose());
  }

  /**
   * Handle navigate
   */
  private async handleNavigate(params: Record<string, unknown>): Promise<ToolResult> {
    const url = params.url as string;
    const timeout = (params.timeout as number) || 30000;
    const waitForSelector = params.waitForSelector as string;
    const waitForNetworkIdle = params.waitForNetworkIdle === true;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('browser_navigate', { url, timeout, waitForSelector });
    }

    try {
      await this.ensureBrowser();
      
      if (!this.page) {
        throw new Error('Page not initialized');
      }

      await this.page.goto(url, { 
        waitUntil: 'networkidle2', 
        timeout 
      });

      if (waitForSelector) {
        await this.page.waitForSelector(waitForSelector, { timeout });
      }

      if (waitForNetworkIdle) {
        await this.page.waitForNetworkIdle({ timeout });
      }

      this.currentUrl = url;

      const title = await this.page.title();
      
      return {
        success: true,
        data: {
          url,
          title,
          status: 'loaded',
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Navigation failed',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle screenshot
   */
  private async handleScreenshot(params: Record<string, unknown>): Promise<ToolResult> {
    const fullPage = params.fullPage === true;
    const selector = params.selector as string;
    const format = (params.format as 'png' | 'jpeg') || 'png';
    const quality = (params.quality as number) || 80;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('browser_screenshot', { fullPage, selector, format });
    }

    try {
      await this.ensureBrowser();
      
      if (!this.page) {
        throw new Error('Page not initialized');
      }

      let screenshot: Buffer;

      if (selector) {
        const element = await this.page.$(selector);
        if (!element) {
          throw new Error(`Element not found: ${selector}`);
        }
        screenshot = await element.screenshot({ type: format, quality });
      } else {
        screenshot = await this.page.screenshot({ 
          fullPage, 
          type: format, 
          quality 
        });
      }

      const base64 = screenshot.toString('base64');

      return {
        success: true,
        data: {
          format,
          size: screenshot.length,
          base64: `data:image/${format};base64,${base64}`,
          fullPage,
          selector,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Screenshot failed',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle click
   */
  private async handleClick(params: Record<string, unknown>): Promise<ToolResult> {
    const selector = params.selector as string;
    const timeout = (params.timeout as number) || 5000;
    const clickCount = (params.clickCount as number) || 1;
    const button = (params.button as string) || 'left';

    if (this.isDryRun(params)) {
      return this.createDryRunResult('browser_click', { selector, clickCount, button });
    }

    try {
      await this.ensureBrowser();
      
      if (!this.page) {
        throw new Error('Page not initialized');
      }

      await this.page.waitForSelector(selector, { timeout });
      await this.page.click(selector, { clickCount, button });

      return {
        success: true,
        data: {
          selector,
          clicked: true,
          clickCount,
          button,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Click failed',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle fill
   */
  private async handleFill(params: Record<string, unknown>): Promise<ToolResult> {
    const selector = params.selector as string;
    const value = params.value as string;
    const delay = params.delay as number;
    const clear = params.clear !== false;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('browser_fill', { selector, value, delay });
    }

    try {
      await this.ensureBrowser();
      
      if (!this.page) {
        throw new Error('Page not initialized');
      }

      if (clear) {
        await this.page.click(selector, { clickCount: 3 });
        await this.page.keyboard.press('Backspace');
      }

      await this.page.type(selector, value, { delay });

      return {
        success: true,
        data: {
          selector,
          value,
          filled: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Fill failed',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle evaluate
   */
  private async handleEvaluate(params: Record<string, unknown>): Promise<ToolResult> {
    const script = params.script as string;
    const args = params.args as unknown[];

    if (this.isDryRun(params)) {
      return this.createDryRunResult('browser_evaluate', { script, args });
    }

    try {
      await this.ensureBrowser();
      
      if (!this.page) {
        throw new Error('Page not initialized');
      }

      const result = await this.page.evaluate(script, ...(args || []));

      return {
        success: true,
        data: {
          result,
          executed: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Evaluate failed',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get content
   */
  private async handleGetContent(params: Record<string, unknown>): Promise<ToolResult> {
    const selector = (params.selector as string) || 'body';
    const includeLinks = params.includeLinks !== false;
    const includeImages = params.includeImages !== false;
    const textOnly = params.textOnly === true;

    try {
      await this.ensureBrowser();
      
      if (!this.page) {
        throw new Error('Page not initialized');
      }

      const content: BrowserContent = await this.page.evaluate((sel, links, images, text) => {
        const element = document.querySelector(sel) || document.body;
        
        const extractLinks = () => {
          const linkElements = element.querySelectorAll('a[href]');
          return Array.from(linkElements).map((a) => ({
            text: a.textContent?.trim() || '',
            href: a.getAttribute('href') || '',
          }));
        };

        const extractImages = () => {
          const imgElements = element.querySelectorAll('img');
          return Array.from(imgElements).map((img) => ({
            src: img.getAttribute('src') || '',
            alt: img.getAttribute('alt') || undefined,
          }));
        };

        return {
          url: window.location.href,
          title: document.title,
          html: element.innerHTML,
          text: element.textContent?.trim() || '',
          links: links ? extractLinks() : [],
          images: images ? extractImages() : [],
          timestamp: new Date().toISOString(),
        };
      }, selector, includeLinks, includeImages, textOnly);

      return {
        success: true,
        data: content,
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Get content failed',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle select
   */
  private async handleSelect(params: Record<string, unknown>): Promise<ToolResult> {
    const selector = params.selector as string;
    const value = params.value as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('browser_select', { selector, value });
    }

    try {
      await this.ensureBrowser();
      
      if (!this.page) {
        throw new Error('Page not initialized');
      }

      await this.page.select(selector, value);

      return {
        success: true,
        data: {
          selector,
          value,
          selected: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Select failed',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle hover
   */
  private async handleHover(params: Record<string, unknown>): Promise<ToolResult> {
    const selector = params.selector as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('browser_hover', { selector });
    }

    try {
      await this.ensureBrowser();
      
      if (!this.page) {
        throw new Error('Page not initialized');
      }

      await this.page.hover(selector);

      return {
        success: true,
        data: {
          selector,
          hovered: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Hover failed',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle wait
   */
  private async handleWait(params: Record<string, unknown>): Promise<ToolResult> {
    const milliseconds = params.milliseconds as number;
    const selector = params.selector as string;
    const selectorHidden = params.selectorHidden as string;
    const navigation = params.navigation === true;
    const timeout = (params.timeout as number) || 30000;

    try {
      await this.ensureBrowser();
      
      if (!this.page) {
        throw new Error('Page not initialized');
      }

      const startTime = Date.now();

      if (milliseconds) {
        await new Promise((resolve) => setTimeout(resolve, milliseconds));
      }

      if (selector) {
        await this.page.waitForSelector(selector, { timeout });
      }

      if (selectorHidden) {
        await this.page.waitForSelector(selectorHidden, { state: 'hidden', timeout });
      }

      if (navigation) {
        await this.page.waitForNavigation({ timeout });
      }

      return {
        success: true,
        data: {
          waited: true,
          duration_ms: Date.now() - startTime,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Wait failed',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle scroll
   */
  private async handleScroll(params: Record<string, unknown>): Promise<ToolResult> {
    const x = (params.x as number) || 0;
    const y = (params.y as number) || 0;
    const selector = params.selector as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('browser_scroll', { x, y, selector });
    }

    try {
      await this.ensureBrowser();
      
      if (!this.page) {
        throw new Error('Page not initialized');
      }

      if (selector) {
        await this.page.evaluate((sel) => {
          const element = document.querySelector(sel);
          element?.scrollIntoView({ behavior: 'smooth' });
        }, selector);
      } else {
        await this.page.evaluate((scrollX, scrollY) => {
          window.scrollTo(scrollX, scrollY);
        }, x, y);
      }

      return {
        success: true,
        data: {
          scrolled: true,
          x,
          y,
          selector,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Scroll failed',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle download
   */
  private async handleDownload(params: Record<string, unknown>): Promise<ToolResult> {
    const url = params.url as string;
    const filename = params.filename as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('browser_download', { url, filename });
    }

    try {
      // Note: Puppeteer download handling requires CDP session
      // This is a simplified implementation
      const response = await fetch(url);
      const buffer = await response.arrayBuffer();
      
      return {
        success: true,
        data: {
          url,
          filename: filename || url.split('/').pop() || 'download',
          size: buffer.byteLength,
          contentType: response.headers.get('content-type'),
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Download failed',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle close
   */
  private async handleClose(): Promise<ToolResult> {
    try {
      await this.closeBrowser();
      return {
        success: true,
        data: {
          closed: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Close failed',
        metadata: this.getMetadata(),
      };
    }
  }

  // ============================================
  // Browser Management
  // ============================================

  private async ensureBrowser(): Promise<void> {
    if (!this.browser) {
      const puppeteer = await import('puppeteer');
      
      this.browser = await puppeteer.launch({
        headless: process.env.HEADLESS !== 'false',
        args: [
          '--no-sandbox',
          '--disable-setuid-sandbox',
          '--disable-dev-shm-usage',
          '--disable-accelerated-2d-canvas',
          '--disable-gpu',
        ],
      });

      const pages = await this.browser.pages();
      this.page = pages[0];

      // Set viewport
      await this.page.setViewport({
        width: 1920,
        height: 1080,
      });

      this.logger.info('Browser launched');
    }
  }

  private async closeBrowser(): Promise<void> {
    if (this.browser) {
      await this.browser.close();
      this.browser = null;
      this.page = null;
      this.currentUrl = '';
      this.logger.info('Browser closed');
    }
  }

  /**
   * Override stop to close browser
   */
  async stop(): Promise<void> {
    await this.closeBrowser();
    await super.stop();
  }
}

// Start server if run directly
if (process.argv[1]?.endsWith('browser-server.ts')) {
  const server = new BrowserMCPServer({
    dryRunEnabled: process.env.DRY_RUN !== 'false',
    logging: {
      level: process.env.LOG_LEVEL || 'info',
    },
  });
  
  server.start().catch(console.error);
}

export default BrowserMCPServer;
