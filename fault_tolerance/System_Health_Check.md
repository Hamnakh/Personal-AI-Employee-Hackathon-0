# System Health Check for AI Employee

## Overview

This document defines the health monitoring system for the AI Employee, including health check endpoints, metrics collection, alerting thresholds, and recovery procedures.

## Health Check Architecture

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                           SYSTEM HEALTH MONITORING                           │
└─────────────────────────────────────────────────────────────────────────────┘

                                    ┌─────────────┐
                                    │   Dashboard │
                                    │   (Grafana) │
                                    └──────┬──────┘
                                           │
                                    ┌──────▼──────┐
                                    │   Metrics   │
                                    │   Database  │
                                    │  (Prometheus)│
                                    └──────┬──────┘
                                           │
         ┌─────────────────────────────────┼─────────────────────────────────┐
         │                                 │                                 │
         ▼                                 ▼                                 ▼
┌─────────────────┐              ┌─────────────────┐              ┌─────────────────┐
│   APPLICATION   │              │   INFRASTRUCTURE│              │    EXTERNAL     │
│     METRICS     │              │     METRICS     │              │     METRICS     │
│  ─────────────  │              │  ─────────────  │              │  ─────────────  │
│ • Request rate  │              │ • CPU usage     │              │ • API latency   │
│ • Error rate    │              │ • Memory usage  │              │ • API errors    │
│ • Latency       │              │ • Disk usage    │              │ • Rate limits   │
│ • Queue depth   │              │ • Network I/O   │              │ • Quota usage   │
│ • Cache hit     │              │ • Process count │              │                 │
└─────────────────┘              └─────────────────┘              └─────────────────┘
```

---

## Health Check Endpoints

### Primary Health Endpoint

**GET /health**

Returns overall system health status.

```json
{
  "status": "healthy",
  "timestamp": "2026-03-05T10:30:00Z",
  "version": "1.0.0",
  "uptime_seconds": 86400,
  "checks": {
    "database": {"status": "healthy", "latency_ms": 5},
    "watchers": {"status": "healthy", "active": 5, "total": 5},
    "mcp_servers": {"status": "healthy", "active": 6, "total": 6},
    "queue": {"status": "healthy", "depth": 12, "oldest_seconds": 45}
  }
}
```

### Component Health Endpoints

| Endpoint | Description | Response Time |
|----------|-------------|---------------|
| `GET /health/watchers` | Watcher status | < 100ms |
| `GET /health/mcp` | MCP server status | < 100ms |
| `GET /health/queue` | Queue health | < 50ms |
| `GET /health/errors` | Recent errors | < 100ms |
| `GET /health/metrics` | All metrics | < 200ms |

### Watcher Health Response

```json
{
  "status": "healthy",
  "timestamp": "2026-03-05T10:30:00Z",
  "watchers": [
    {
      "name": "gmail",
      "status": "running",
      "pid": 12345,
      "uptime_seconds": 86400,
      "last_poll": "2026-03-05T10:29:30Z",
      "items_processed": 1523,
      "items_failed": 3,
      "error_rate": 0.002
    },
    {
      "name": "whatsapp",
      "status": "running",
      "pid": 12346,
      "uptime_seconds": 86400,
      "last_poll": "2026-03-05T10:29:45Z",
      "items_processed": 892,
      "items_failed": 1,
      "error_rate": 0.001
    }
  ],
  "summary": {
    "total": 5,
    "running": 5,
    "stopped": 0,
    "error": 0
  }
}
```

### MCP Server Health Response

```json
{
  "status": "healthy",
  "timestamp": "2026-03-05T10:30:00Z",
  "servers": [
    {
      "name": "email-mcp",
      "status": "running",
      "port": 3001,
      "pid": 23456,
      "uptime_seconds": 86400,
      "requests_processed": 5230,
      "requests_failed": 12,
      "avg_latency_ms": 45,
      "circuit_state": "closed"
    },
    {
      "name": "twitter-mcp",
      "status": "degraded",
      "port": 3003,
      "pid": 23458,
      "uptime_seconds": 43200,
      "requests_processed": 1230,
      "requests_failed": 89,
      "avg_latency_ms": 250,
      "circuit_state": "half-open"
    }
  ],
  "summary": {
    "total": 6,
    "running": 5,
    "degraded": 1,
    "stopped": 0
  }
}
```

### Queue Health Response

```json
{
  "status": "healthy",
  "timestamp": "2026-03-05T10:30:00Z",
  "queues": {
    "actions": {
      "depth": 12,
      "oldest_item_seconds": 45,
      "processing_rate": 10.5,
      "status": "healthy"
    },
    "emails": {
      "depth": 5,
      "oldest_item_seconds": 120,
      "processing_rate": 2.1,
      "status": "healthy"
    },
    "social": {
      "depth": 25,
      "oldest_item_seconds": 300,
      "processing_rate": 5.2,
      "status": "warning"
    }
  },
  "totals": {
    "total_depth": 42,
    "oldest_item_seconds": 300,
    "total_processing_rate": 17.8
  }
}
```

---

## Metrics Collection

### Application Metrics

| Metric | Type | Description | Collection Interval |
|--------|------|-------------|---------------------|
| `watcher.items_processed` | Counter | Items processed by watcher | Per event |
| `watcher.items_failed` | Counter | Items failed by watcher | Per event |
| `watcher.poll_latency_ms` | Histogram | Time per poll operation | Per poll |
| `mcp.requests_total` | Counter | Total MCP requests | Per request |
| `mcp.requests_failed` | Counter | Failed MCP requests | Per request |
| `mcp.request_latency_ms` | Histogram | MCP request latency | Per request |
| `queue.depth` | Gauge | Current queue depth | Every 10s |
| `queue.age_seconds` | Gauge | Age of oldest item | Every 10s |
| `errors.total` | Counter | Total errors | Per error |
| `circuit.state` | Gauge | Circuit breaker state | Per change |

### Infrastructure Metrics

| Metric | Source | Description |
|--------|--------|-------------|
| `cpu.percent` | OS | CPU usage percentage |
| `memory.percent` | OS | Memory usage percentage |
| `disk.percent` | OS | Disk usage percentage |
| `network.bytes_in` | OS | Network bytes received |
| `network.bytes_out` | OS | Network bytes sent |
| `process.count` | OS | Number of running processes |

### External Service Metrics

| Metric | Source | Description |
|--------|--------|-------------|
| `api.gmail.latency_ms` | Gmail API | API response latency |
| `api.twitter.errors` | Twitter API | API error count |
| `api.rate_limit_remaining` | All APIs | Rate limit remaining |
| `api.quota_usage` | All APIs | Quota usage percentage |

---

## Alerting Thresholds

### Watcher Alerts

| Metric | Warning | Critical | Resolution |
|--------|---------|----------|------------|
| Watcher stopped | N/A | Any watcher down | Restart watcher |
| Error rate | > 5% | > 20% | Investigate errors |
| Poll delay | > 2x interval | > 5x interval | Check API status |
| Items failed | > 10/hour | > 50/hour | Review failure原因 |

### MCP Server Alerts

| Metric | Warning | Critical | Resolution |
|--------|---------|----------|------------|
| Server down | N/A | Any server down | Restart server |
| Error rate | > 5% | > 15% | Check dependencies |
| Latency p99 | > 500ms | > 2000ms | Scale or optimize |
| Circuit open | Any | > 2 circuits | Investigate failures |

### Queue Alerts

| Metric | Warning | Critical | Resolution |
|--------|---------|----------|------------|
| Queue depth | > 100 | > 500 | Scale processing |
| Queue age | > 5 min | > 30 min | Add workers |
| Processing rate | < 50% normal | < 20% normal | Investigate slowdown |

### System Alerts

| Metric | Warning | Critical | Resolution |
|--------|---------|----------|------------|
| CPU usage | > 70% | > 90% | Scale or optimize |
| Memory usage | > 70% | > 90% | Scale or fix leak |
| Disk usage | > 70% | > 90% | Cleanup or expand |
| Error rate | > 5% | > 20% | Investigate root cause |

---

## Health Check Implementation

### Health Check Class

```python
class SystemHealthChecker:
    """Centralized health checking for AI Employee system."""
    
    def __init__(self, config):
        self.config = config
        self.watchers = {}
        self.mcp_servers = {}
        self.last_check = None
        self.health_cache = None
        self.cache_ttl = 30  # seconds
    
    async def get_health(self) -> dict:
        """Get overall system health."""
        # Return cached result if fresh
        if self._cache_valid():
            return self.health_cache
        
        # Perform health checks
        health = await self._perform_health_checks()
        
        # Cache and return
        self.health_cache = health
        self.last_check = time.time()
        return health
    
    async def _perform_health_checks(self) -> dict:
        """Perform all health checks."""
        watcher_health = await self._check_watchers()
        mcp_health = await self._check_mcp_servers()
        queue_health = await self._check_queue()
        system_health = await self._check_system()
        
        # Determine overall status
        statuses = [
            watcher_health["status"],
            mcp_health["status"],
            queue_health["status"],
            system_health["status"],
        ]
        
        if "unhealthy" in statuses:
            overall = "unhealthy"
        elif "degraded" in statuses:
            overall = "degraded"
        else:
            overall = "healthy"
        
        return {
            "status": overall,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "version": __version__,
            "uptime_seconds": time.time() - START_TIME,
            "checks": {
                "watchers": watcher_health,
                "mcp_servers": mcp_health,
                "queue": queue_health,
                "system": system_health,
            }
        }
    
    async def _check_watchers(self) -> dict:
        """Check health of all watchers."""
        watchers = []
        running = 0
        stopped = 0
        error = 0
        
        for name, watcher in self.watchers.items():
            try:
                status = watcher.get_status()
                watchers.append({
                    "name": name,
                    "status": "running" if status["state"] == "running" else "stopped",
                    "pid": status.get("pid"),
                    "uptime_seconds": status.get("uptime_seconds", 0),
                    "last_poll": status.get("metrics", {}).get("last_poll_time"),
                    "items_processed": status.get("metrics", {}).get("items_processed", 0),
                    "items_failed": status.get("metrics", {}).get("items_failed", 0),
                    "error_rate": self._calculate_error_rate(status),
                })
                
                if status["state"] == "running":
                    running += 1
                else:
                    stopped += 1
                    
            except Exception as e:
                watchers.append({
                    "name": name,
                    "status": "error",
                    "error": str(e),
                })
                error += 1
        
        # Determine overall status
        if error > 0:
            overall = "unhealthy"
        elif stopped > 0:
            overall = "degraded"
        else:
            overall = "healthy"
        
        return {
            "status": overall,
            "watchers": watchers,
            "summary": {
                "total": len(watchers),
                "running": running,
                "stopped": stopped,
                "error": error,
            }
        }
    
    async def _check_mcp_servers(self) -> dict:
        """Check health of all MCP servers."""
        servers = []
        running = 0
        degraded = 0
        stopped = 0
        
        for name, server in self.mcp_servers.items():
            try:
                # Check if server responds
                health = await server.health_check(timeout=5)
                
                servers.append({
                    "name": name,
                    "status": health.get("status", "unknown"),
                    "port": server.port,
                    "pid": server.pid,
                    "uptime_seconds": health.get("uptime", 0),
                    "requests_processed": health.get("requests_processed", 0),
                    "requests_failed": health.get("requests_failed", 0),
                    "avg_latency_ms": health.get("avg_latency_ms", 0),
                    "circuit_state": health.get("circuit_state", "unknown"),
                })
                
                if health.get("status") == "healthy":
                    running += 1
                elif health.get("status") == "degraded":
                    degraded += 1
                else:
                    stopped += 1
                    
            except Exception as e:
                servers.append({
                    "name": name,
                    "status": "error",
                    "error": str(e),
                })
                stopped += 1
        
        # Determine overall status
        if stopped > 0:
            overall = "unhealthy"
        elif degraded > 0:
            overall = "degraded"
        else:
            overall = "healthy"
        
        return {
            "status": overall,
            "servers": servers,
            "summary": {
                "total": len(servers),
                "running": running,
                "degraded": degraded,
                "stopped": stopped,
            }
        }
    
    async def _check_queue(self) -> dict:
        """Check health of message queues."""
        queues = {}
        total_depth = 0
        oldest_item = 0
        
        for queue_name, queue in self.queues.items():
            try:
                stats = await queue.get_stats()
                
                depth = stats.get("depth", 0)
                age = stats.get("oldest_item_seconds", 0)
                rate = stats.get("processing_rate", 0)
                
                # Determine queue status
                if depth > 500 or age > 1800:  # 30 min
                    status = "unhealthy"
                elif depth > 100 or age > 300:  # 5 min
                    status = "warning"
                else:
                    status = "healthy"
                
                queues[queue_name] = {
                    "depth": depth,
                    "oldest_item_seconds": age,
                    "processing_rate": rate,
                    "status": status,
                }
                
                total_depth += depth
                oldest_item = max(oldest_item, age)
                
            except Exception as e:
                queues[queue_name] = {
                    "status": "error",
                    "error": str(e),
                }
        
        # Determine overall status
        unhealthy_queues = sum(1 for q in queues.values() if q.get("status") == "unhealthy")
        warning_queues = sum(1 for q in queues.values() if q.get("status") == "warning")
        
        if unhealthy_queues > 0:
            overall = "unhealthy"
        elif warning_queues > 0:
            overall = "warning"
        else:
            overall = "healthy"
        
        return {
            "status": overall,
            "queues": queues,
            "totals": {
                "total_depth": total_depth,
                "oldest_item_seconds": oldest_item,
            }
        }
    
    async def _check_system(self) -> dict:
        """Check system-level health."""
        try:
            import psutil
            
            cpu_percent = psutil.cpu_percent(interval=1)
            memory = psutil.virtual_memory()
            disk = psutil.disk_usage("/")
            
            # Determine status
            if cpu_percent > 90 or memory.percent > 90 or disk.percent > 90:
                status = "unhealthy"
            elif cpu_percent > 70 or memory.percent > 70 or disk.percent > 70:
                status = "warning"
            else:
                status = "healthy"
            
            return {
                "status": status,
                "cpu_percent": cpu_percent,
                "memory_percent": memory.percent,
                "memory_available_gb": memory.available / (1024**3),
                "disk_percent": disk.percent,
                "disk_free_gb": disk.free / (1024**3),
            }
            
        except Exception as e:
            return {
                "status": "unknown",
                "error": str(e),
            }
    
    def _cache_valid(self) -> bool:
        """Check if cached health is still valid."""
        if self.last_check is None:
            return False
        return time.time() - self.last_check < self.cache_ttl
    
    def _calculate_error_rate(self, status: dict) -> float:
        """Calculate error rate from status."""
        metrics = status.get("metrics", {})
        processed = metrics.get("items_processed", 0)
        failed = metrics.get("items_failed", 0)
        
        if processed == 0:
            return 0.0
        
        return failed / (processed + failed)
```

---

## Automated Recovery Procedures

### Watcher Auto-Recovery

```python
async def watcher_recovery_orchestrator(watcher_name: str, failure_type: str):
    """Automated recovery for watcher failures."""
    
    logger.info(f"Starting recovery for {watcher_name}: {failure_type}")
    
    if failure_type == "crashed":
        # Simple restart
        await restart_watcher(watcher_name)
        
    elif failure_type == "unresponsive":
        # Try graceful restart first
        await graceful_restart_watcher(watcher_name)
        if not await verify_watcher_healthy(watcher_name):
            await force_restart_watcher(watcher_name)
            
    elif failure_type == "error_loop":
        # Clear state and restart
        await clear_watcher_state(watcher_name)
        await restart_watcher(watcher_name)
        
    elif failure_type == "memory_exhausted":
        # Restart with memory limits
        await restart_watcher_with_limits(watcher_name, memory_limit="512M")
    
    # Verify recovery
    if await verify_watcher_healthy(watcher_name):
        logger.info(f"Successfully recovered {watcher_name}")
        return True
    else:
        logger.error(f"Failed to recover {watcher_name}")
        await alert_team("watcher_recovery_failed", watcher_name)
        return False
```

### MCP Server Auto-Recovery

```python
async def mcp_server_recovery_orchestrator(server_name: str, failure_type: str):
    """Automated recovery for MCP server failures."""
    
    logger.info(f"Starting recovery for {server_name}: {failure_type}")
    
    if failure_type == "unavailable":
        # Try restart
        await restart_mcp_server(server_name)
        
    elif failure_type == "circuit_open":
        # Wait for circuit to close, monitor
        await wait_for_circuit_close(server_name)
        
    elif failure_type == "high_latency":
        # Scale or restart
        if await can_scale_server(server_name):
            await scale_server(server_name)
        else:
            await restart_mcp_server(server_name)
            
    elif failure_type == "memory_leak":
        # Rolling restart
        await rolling_restart_server(server_name)
    
    # Verify recovery
    if await verify_server_healthy(server_name):
        logger.info(f"Successfully recovered {server_name}")
        return True
    else:
        logger.error(f"Failed to recover {server_name}")
        await alert_team("mcp_recovery_failed", server_name)
        return False
```

---

## Runbook: Health Check Responses

### Response: Watcher Down

```
1. Identify the failed watcher
   - Check /health/watchers endpoint
   - Note watcher name and last known state

2. Check watcher logs
   - Location: logs/watchers/{watcher_name}.log
   - Look for errors in last 5 minutes

3. Attempt restart
   - Command: python -m watchers.orchestrator restart {watcher_name}
   - Wait 30 seconds for startup

4. Verify recovery
   - Check /health/watchers endpoint
   - Verify watcher status is "running"
   - Check items_processed is increasing

5. If restart fails
   - Check system resources (CPU, memory, disk)
   - Check API credentials validity
   - Escalate to on-call engineer
```

### Response: MCP Server Degraded

```
1. Identify the issue
   - Check /health/mcp endpoint
   - Note error rate and latency metrics

2. Check server logs
   - Location: logs/mcp/{server_name}.log
   - Look for error patterns

3. Check dependencies
   - Verify external API status
   - Check rate limit status
   - Verify credentials

4. If API issue
   - Wait for API recovery
   - Monitor circuit breaker state
   - Queue will buffer requests

5. If server issue
   - Restart server
   - Monitor recovery
   - Escalate if persistent
```

### Response: Queue Backlog

```
1. Assess backlog
   - Check /health/queue endpoint
   - Note depth and oldest item age

2. Identify bottleneck
   - Check processing rate
   - Check error rate
   - Identify slow queue

3. Scale processing
   - Add worker processes
   - Command: python -m workers.scaler add 2

4. Monitor clearance
   - Watch queue depth decrease
   - Verify processing rate increases

5. If not clearing
   - Check for stuck items
   - Check downstream services
   - Consider manual intervention
```

---

## Dashboard Configuration

### Grafana Dashboard Panels

| Panel | Type | Metrics |
|-------|------|---------|
| System Status | Stat | Overall health |
| Watcher Status | Table | Per-watcher health |
| MCP Server Status | Table | Per-server health |
| Queue Depth | Time series | Queue depth over time |
| Error Rate | Time series | Errors per minute |
| Request Latency | Heatmap | Latency distribution |
| CPU/Memory | Time series | Resource usage |
| API Calls | Time series | External API calls |

### Alert Rules

```yaml
groups:
  - name: ai_employee_alerts
    rules:
      - alert: WatcherDown
        expr: watcher_status != "running"
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Watcher {{ $labels.name }} is down"
      
      - alert: HighErrorRate
        expr: rate(errors_total[5m]) > 0.05
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "Error rate above 5%"
      
      - alert: QueueBacklog
        expr: queue_depth > 500
        for: 10m
        labels:
          severity: warning
        annotations:
          summary: "Queue depth above 500"
      
      - alert: CircuitBreakerOpen
        expr: circuit_state == "open"
        for: 1m
        labels:
          severity: critical
        annotations:
          summary: "Circuit breaker open for {{ $labels.service }}"
```

---

## Version History

| Version | Date | Author | Changes |
|---------|------|--------|---------|
| 1.0 | 2026-03-05 | AI Employee | Initial document |

---

*This document should be reviewed quarterly and updated after any incident.*
