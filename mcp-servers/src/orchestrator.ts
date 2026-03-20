/**
 * MCP Server Orchestrator
 * 
 * Manages multiple MCP servers and provides unified access.
 * Can start/stop servers individually or all together.
 */

import { spawn, ChildProcess } from 'child_process';
import { EventEmitter } from 'events';
import { createInterface } from 'readline';

interface ServerInfo {
  name: string;
  script: string;
  port: number;
  process: ChildProcess | null;
  status: 'stopped' | 'starting' | 'running' | 'error';
  pid?: number;
}

class MCPOrchestrator extends EventEmitter {
  private servers: Map<string, ServerInfo> = new Map();
  private isRunning: boolean = false;

  constructor() {
    super();
    this.initializeServers();
  }

  private initializeServers(): void {
    this.servers.set('email', {
      name: 'Email MCP',
      script: 'src/email-server.ts',
      port: 3001,
      process: null,
      status: 'stopped',
    });

    this.servers.set('browser', {
      name: 'Browser MCP',
      script: 'src/browser-server.ts',
      port: 3002,
      process: null,
      status: 'stopped',
    });

    this.servers.set('twitter', {
      name: 'Twitter MCP',
      script: 'src/twitter-server.ts',
      port: 3003,
      process: null,
      status: 'stopped',
    });

    this.servers.set('facebook', {
      name: 'Facebook MCP',
      script: 'src/facebook-server.ts',
      port: 3004,
      process: null,
      status: 'stopped',
    });

    this.servers.set('instagram', {
      name: 'Instagram MCP',
      script: 'src/instagram-server.ts',
      port: 3005,
      process: null,
      status: 'stopped',
    });

    this.servers.set('calendar', {
      name: 'Calendar MCP',
      script: 'src/calendar-server.ts',
      port: 3006,
      process: null,
      status: 'stopped',
    });
  }

  async startServer(serverName: string): Promise<boolean> {
    const server = this.servers.get(serverName);
    if (!server) {
      console.error(`Server not found: ${serverName}`);
      return false;
    }

    if (server.status === 'running') {
      console.log(`${server.name} is already running`);
      return true;
    }

    console.log(`Starting ${server.name}...`);
    server.status = 'starting';

    try {
      const process = spawn('node', ['--loader', 'ts-node/esm', server.script], {
        stdio: ['pipe', 'pipe', 'pipe'],
        env: { ...process.env },
      });

      server.process = process;
      server.pid = process.pid;

      process.stdout?.on('data', (data) => {
        console.log(`[${server.name}] ${data.toString().trim()}`);
      });

      process.stderr?.on('data', (data) => {
        console.error(`[${server.name}] ${data.toString().trim()}`);
      });

      process.on('close', (code) => {
        console.log(`${server.name} exited with code ${code}`);
        server.status = code === 0 ? 'stopped' : 'error';
        this.emit('serverStopped', serverName);
      });

      process.on('error', (err) => {
        console.error(`${server.name} error:`, err);
        server.status = 'error';
        this.emit('serverError', serverName, err);
      });

      // Wait a bit for startup
      await new Promise((resolve) => setTimeout(resolve, 1000));
      
      server.status = 'running';
      this.emit('serverStarted', serverName);
      console.log(`${server.name} started (PID: ${process.pid})`);
      
      return true;
    } catch (error) {
      console.error(`Failed to start ${server.name}:`, error);
      server.status = 'error';
      return false;
    }
  }

  async stopServer(serverName: string): Promise<boolean> {
    const server = this.servers.get(serverName);
    if (!server) {
      console.error(`Server not found: ${serverName}`);
      return false;
    }

    if (server.status !== 'running' || !server.process) {
      console.log(`${server.name} is not running`);
      return true;
    }

    console.log(`Stopping ${server.name}...`);

    return new Promise((resolve) => {
      server.process?.on('close', () => {
        server.status = 'stopped';
        server.process = null;
        console.log(`${server.name} stopped`);
        resolve(true);
      });

      server.process?.kill('SIGTERM');

      // Force kill after timeout
      setTimeout(() => {
        if (server.process) {
          server.process.kill('SIGKILL');
        }
      }, 5000);
    });
  }

  async startAll(): Promise<void> {
    console.log('Starting all MCP servers...');
    this.isRunning = true;

    for (const [name] of this.servers) {
      await this.startServer(name);
    }

    console.log('All servers started');
    this.emit('allStarted');
  }

  async stopAll(): Promise<void> {
    console.log('Stopping all MCP servers...');
    this.isRunning = false;

    const stopPromises = Array.from(this.servers.keys()).map((name) =>
      this.stopServer(name)
    );

    await Promise.all(stopPromises);
    console.log('All servers stopped');
    this.emit('allStopped');
  }

  getStatus(): Record<string, any> {
    const status: Record<string, any> = {};
    
    for (const [name, server] of this.servers) {
      status[name] = {
        name: server.name,
        status: server.status,
        port: server.port,
        pid: server.pid,
      };
    }

    return status;
  }

  listServers(): void {
    console.log('\n=== MCP Servers ===\n');
    
    for (const [name, server] of this.servers) {
      const statusIcon = {
        stopped: '⏹️',
        starting: '🔄',
        running: '✅',
        error: '❌',
      }[server.status];

      console.log(`${statusIcon} ${server.name}`);
      console.log(`   ID: ${name}`);
      console.log(`   Port: ${server.port}`);
      console.log(`   Status: ${server.status}`);
      if (server.pid) {
        console.log(`   PID: ${server.pid}`);
      }
      console.log('');
    }
  }
}

// CLI interface
async function main(): Promise<void> {
  const orchestrator = new MCPOrchestrator();
  const args = process.argv.slice(2);

  if (args.length === 0) {
    console.log(`
MCP Server Orchestrator

Usage:
  node orchestrator.ts start [server]    - Start server(s)
  node orchestrator.ts stop [server]     - Stop server(s)
  node orchestrator.ts status            - Show server status
  node orchestrator.ts list              - List all servers
  node orchestrator.ts run               - Run all servers interactively

Servers: email, browser, twitter, facebook, instagram, calendar

Examples:
  node orchestrator.ts start email       - Start Email MCP
  node orchestrator.ts start all         - Start all servers
  node orchestrator.ts stop twitter      - Stop Twitter MCP
  node orchestrator.ts status            - Show all statuses
`);
    return;
  }

  const command = args[0];
  const target = args[1];

  switch (command) {
    case 'start':
      if (target === 'all' || !target) {
        await orchestrator.startAll();
      } else {
        await orchestrator.startServer(target);
      }
      break;

    case 'stop':
      if (target === 'all' || !target) {
        await orchestrator.stopAll();
      } else {
        await orchestrator.stopServer(target);
      }
      break;

    case 'status':
    case 'list':
      orchestrator.listServers();
      break;

    case 'run':
      console.log('Starting MCP servers (Ctrl+C to stop)...\n');
      await orchestrator.startAll();

      // Keep running
      process.on('SIGINT', async () => {
        console.log('\nShutting down...');
        await orchestrator.stopAll();
        process.exit(0);
      });

      // Keep process alive
      await new Promise(() => {});
      break;

    default:
      console.log(`Unknown command: ${command}`);
  }
}

main().catch(console.error);

export default MCPOrchestrator;
