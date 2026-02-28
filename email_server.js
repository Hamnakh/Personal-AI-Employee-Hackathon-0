const express = require('express');
const nodemailer = require('nodemailer');
const dotenv = require('dotenv');
const fs = require('fs');
const path = require('path');

// Load environment variables
dotenv.config();

// Configuration
const config = {
    smtp: {
        host: process.env.SMTP_HOST || 'smtp.gmail.com',
        port: parseInt(process.env.SMTP_PORT, 10) || 587,
        secure: process.env.SMTP_SECURE === 'true',
        user: process.env.SMTP_USER,
        pass: process.env.SMTP_PASS
    },
    server: {
        port: parseInt(process.env.PORT, 10) || 3000,
        host: process.env.HOST || 'localhost'
    },
    dryRun: process.env.DRY_RUN === 'true',
    logLevel: process.env.LOG_LEVEL || 'info'
};

// Logger class
class Logger {
    constructor(logsDir = 'Logs') {
        this.logsDir = path.join(process.cwd(), logsDir);
        this.ensureLogsDir();
    }

    ensureLogsDir() {
        if (!fs.existsSync(this.logsDir)) {
            fs.mkdirSync(this.logsDir, { recursive: true });
        }
    }

    getLogFilePath() {
        const date = new Date().toISOString().split('T')[0];
        return path.join(this.logsDir, `${date}.json`);
    }

    readLogFile() {
        const logFile = this.getLogFilePath();
        if (fs.existsSync(logFile)) {
            try {
                const data = fs.readFileSync(logFile, 'utf-8');
                return JSON.parse(data);
            } catch {
                return [];
            }
        }
        return [];
    }

    writeLogFile(data) {
        const logFile = this.getLogFilePath();
        fs.writeFileSync(logFile, JSON.stringify(data, null, 2), 'utf-8');
    }

    logEntry(actionType, source, result, riskLevel, approvalStatus, details = {}) {
        const timestamp = new Date().toISOString();
        const correlationId = `corr_${Date.now()}_${Math.floor(Math.random() * 10000)}`;

        const entry = {
            timestamp,
            action_type: actionType,
            source_file: source,
            result,
            risk_level: riskLevel,
            human_approval_status: approvalStatus,
            details,
            correlation_id: correlationId
        };

        try {
            const logData = this.readLogFile();
            logData.push(entry);
            this.writeLogFile(logData);
        } catch (error) {
            console.error('Failed to write log entry:', error.message);
        }

        return correlationId;
    }

    info(message) {
        console.log(`[INFO] ${new Date().toISOString()} - ${message}`);
    }

    error(message) {
        console.error(`[ERROR] ${new Date().toISOString()} - ${message}`);
    }

    warn(message) {
        console.warn(`[WARN] ${new Date().toISOString()} - ${message}`);
    }
}

// Initialize logger
const logger = new Logger();

// Create transporter
function createTransporter() {
    return nodemailer.createTransport({
        host: config.smtp.host,
        port: config.smtp.port,
        secure: config.smtp.secure,
        auth: {
            user: config.smtp.user,
            pass: config.smtp.pass
        }
    });
}

// Validation utilities
const validators = {
    isValidEmail(email) {
        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        return emailRegex.test(email);
    },

    validateEmailRequest(data) {
        const errors = [];

        if (!data.to) {
            errors.push('Recipient email (to) is required');
        } else if (Array.isArray(data.to)) {
            data.to.forEach((email, index) => {
                if (!this.isValidEmail(email)) {
                    errors.push(`Invalid email format at to[${index}]: ${email}`);
                }
            });
        } else if (!this.isValidEmail(data.to)) {
            errors.push(`Invalid recipient email format: ${data.to}`);
        }

        if (!data.from) {
            errors.push('Sender email (from) is required');
        } else if (!this.isValidEmail(data.from)) {
            errors.push(`Invalid sender email format: ${data.from}`);
        }

        if (!data.subject) {
            errors.push('Email subject is required');
        } else if (data.subject.length > 256) {
            errors.push('Subject must be less than 256 characters');
        }

        if (!data.text && !data.html) {
            errors.push('Email body (text or html) is required');
        }

        if (data.text && data.text.length > 100000) {
            errors.push('Text body must be less than 100,000 characters');
        }

        if (data.html && data.html.length > 100000) {
            errors.push('HTML body must be less than 100,000 characters');
        }

        if (data.cc) {
            const ccList = Array.isArray(data.cc) ? data.cc : [data.cc];
            ccList.forEach((email, index) => {
                if (!this.isValidEmail(email)) {
                    errors.push(`Invalid CC email format at index ${index}: ${email}`);
                }
            });
        }

        if (data.bcc) {
            const bccList = Array.isArray(data.bcc) ? data.bcc : [data.bcc];
            bccList.forEach((email, index) => {
                if (!this.isValidEmail(email)) {
                    errors.push(`Invalid BCC email format at index ${index}: ${email}`);
                }
            });
        }

        return errors;
    }
};

// Response utilities
function createResponse(success, message, data = null, errors = null) {
    return {
        success,
        message,
        data,
        errors,
        timestamp: new Date().toISOString(),
        dry_run: config.dryRun
    };
}

// Email service
class EmailService {
    constructor() {
        this.transporter = createTransporter();
    }

    async sendEmail(options) {
        const { from, to, subject, text, html, cc, bcc, attachments } = options;

        if (config.dryRun) {
            logger.info('[DRY RUN] Email would be sent:');
            logger.info(`  From: ${from}`);
            logger.info(`  To: ${to}`);
            logger.info(`  Subject: ${subject}`);
            logger.info(`  Body: ${text ? text.substring(0, 100) : '[HTML content]'}...`);

            return {
                messageId: `dry_run_${Date.now()}`,
                accepted: Array.isArray(to) ? to : [to],
                rejected: [],
                dryRun: true
            };
        }

        const mailOptions = {
            from,
            to,
            subject,
            text,
            html
        };

        if (cc) mailOptions.cc = cc;
        if (bcc) mailOptions.bcc = bcc;
        if (attachments) mailOptions.attachments = attachments;

        try {
            const info = await this.transporter.sendMail(mailOptions);
            return {
                messageId: info.messageId,
                accepted: info.accepted,
                rejected: info.rejected,
                dryRun: false
            };
        } catch (error) {
            throw error;
        }
    }

    verifyConnection() {
        return new Promise((resolve, reject) => {
            if (config.dryRun) {
                resolve({ connected: true, dryRun: true });
                return;
            }

            this.transporter.verify((error, success) => {
                if (error) {
                    reject(error);
                } else {
                    resolve({ connected: success, dryRun: false });
                }
            });
        });
    }
}

// Initialize email service
const emailService = new EmailService();

// Express app
const app = express();

// Middleware
app.use(express.json({ limit: '1mb' }));
app.use(express.urlencoded({ extended: true }));

// Request logging middleware
app.use((req, res, next) => {
    const start = Date.now();
    logger.info(`${req.method} ${req.path} - Request received`);

    res.on('finish', () => {
        const duration = Date.now() - start;
        logger.info(`${req.method} ${req.path} - ${res.statusCode} - ${duration}ms`);
    });

    next();
});

// Security headers middleware
app.use((req, res, next) => {
    res.setHeader('X-Content-Type-Options', 'nosniff');
    res.setHeader('X-Frame-Options', 'DENY');
    res.setHeader('X-XSS-Protection', '1; mode=block');
    res.setHeader('Strict-Transport-Security', 'max-age=31536000; includeSubDomains');
    next();
});

// Rate limiting (simple in-memory implementation)
const rateLimitStore = new Map();
const RATE_LIMIT_WINDOW = 60000; // 1 minute
const RATE_LIMIT_MAX = 10; // 10 requests per minute

function rateLimiter(req, res, next) {
    const ip = req.ip || req.connection.remoteAddress;
    const now = Date.now();

    if (!rateLimitStore.has(ip)) {
        rateLimitStore.set(ip, []);
    }

    const requests = rateLimitStore.get(ip);
    const recentRequests = requests.filter(time => now - time < RATE_LIMIT_WINDOW);

    if (recentRequests.length >= RATE_LIMIT_MAX) {
        logger.warn(`Rate limit exceeded for IP: ${ip}`);
        return res.status(429).json(createResponse(
            false,
            'Too many requests. Please try again later.',
            null,
            ['Rate limit exceeded']
        ));
    }

    recentRequests.push(now);
    rateLimitStore.set(ip, recentRequests);

    // Cleanup old entries
    setTimeout(() => {
        const current = rateLimitStore.get(ip) || [];
        rateLimitStore.set(ip, current.filter(time => now - time < RATE_LIMIT_WINDOW));
    }, RATE_LIMIT_WINDOW);

    next();
}

app.use(rateLimiter);

// Health check endpoint
app.get('/health', (req, res) => {
    res.json({
        status: 'healthy',
        timestamp: new Date().toISOString(),
        dry_run: config.dryRun,
        version: '1.0.0'
    });
});

// Main email endpoint
app.post('/send-email', async (req, res) => {
    const correlationId = logger.logEntry(
        'EMAIL_SEND_REQUEST',
        'email_server.js',
        'PENDING',
        'MEDIUM',
        'NOT_REQUIRED',
        { endpoint: '/send-email', method: 'POST' }
    );

    try {
        // Validate input
        const validationErrors = validators.validateEmailRequest(req.body);

        if (validationErrors.length > 0) {
            logger.logEntry(
                'EMAIL_VALIDATION_FAILED',
                'email_server.js',
                'FAILURE',
                'LOW',
                'NOT_REQUIRED',
                { errors: validationErrors, correlation_id: correlationId }
            );

            return res.status(400).json(createResponse(
                false,
                'Validation failed',
                null,
                validationErrors
            ));
        }

        const { from, to, subject, text, html, cc, bcc, attachments } = req.body;

        // Send email
        const result = await emailService.sendEmail({
            from,
            to,
            subject,
            text,
            html,
            cc,
            bcc,
            attachments
        });

        logger.logEntry(
            'EMAIL_SENT',
            'email_server.js',
            'SUCCESS',
            'MEDIUM',
            'AUTO_APPROVED',
            {
                to: Array.isArray(to) ? to : [to],
                subject,
                message_id: result.messageId,
                dry_run: result.dryRun,
                correlation_id: correlationId
            }
        );

        res.status(200).json(createResponse(
            true,
            result.dryRun ? 'Email simulated (DRY_RUN mode)' : 'Email sent successfully',
            {
                messageId: result.messageId,
                accepted: result.accepted,
                rejected: result.rejected
            }
        ));

    } catch (error) {
        logger.logEntry(
            'EMAIL_SEND_FAILED',
            'email_server.js',
            'FAILURE',
            'HIGH',
            'NOT_REQUIRED',
            {
                error: error.message,
                error_code: error.code,
                correlation_id: correlationId
            }
        );

        logger.error(`Failed to send email: ${error.message}`);

        let errorMessage = 'Failed to send email';
        let statusCode = 500;

        if (error.code === 'EAUTH') {
            errorMessage = 'Authentication failed. Check SMTP credentials.';
            statusCode = 401;
        } else if (error.code === 'ENOTFOUND') {
            errorMessage = 'SMTP server not found. Check host configuration.';
            statusCode = 503;
        } else if (error.code === 'ECONNREFUSED') {
            errorMessage = 'Connection refused by SMTP server.';
            statusCode = 503;
        }

        res.status(statusCode).json(createResponse(
            false,
            errorMessage,
            null,
            [error.message]
        ));
    }
});

// Verify SMTP connection endpoint
app.get('/verify-connection', async (req, res) => {
    const correlationId = logger.logEntry(
        'CONNECTION_VERIFY',
        'email_server.js',
        'PENDING',
        'LOW',
        'NOT_REQUIRED',
        { endpoint: '/verify-connection' }
    );

    try {
        const result = await emailService.verifyConnection();

        logger.logEntry(
            'CONNECTION_VERIFIED',
            'email_server.js',
            'SUCCESS',
            'LOW',
            'NOT_REQUIRED',
            { ...result, correlation_id: correlationId }
        );

        res.json(createResponse(
            true,
            result.dryRun ? 'Connection verified (DRY_RUN mode)' : 'SMTP connection successful',
            result
        ));

    } catch (error) {
        logger.logEntry(
            'CONNECTION_FAILED',
            'email_server.js',
            'FAILURE',
            'MEDIUM',
            'NOT_REQUIRED',
            {
                error: error.message,
                correlation_id: correlationId
            }
        );

        res.status(503).json(createResponse(
            false,
            'SMTP connection failed',
            null,
            [error.message]
        ));
    }
});

// Get configuration endpoint (safe - doesn't expose secrets)
app.get('/config', (req, res) => {
    res.json(createResponse(
        true,
        'Server configuration',
        {
            smtp_host: config.smtp.host,
            smtp_port: config.smtp.port,
            smtp_secure: config.smtp.secure,
            smtp_user: config.smtp.user ? `${config.smtp.user.split('@')[0]}***@${config.smtp.user.split('@')[1]}` : null,
            dry_run: config.dryRun,
            server_port: config.server.port,
            server_host: config.server.host
        }
    ));
});

// 404 handler
app.use((req, res) => {
    res.status(404).json(createResponse(
        false,
        'Endpoint not found',
        null,
        [`${req.method} ${req.path} is not available`]
    ));
});

// Error handler
app.use((err, req, res, next) => {
    logger.error(`Unhandled error: ${err.message}`);

    res.status(500).json(createResponse(
        false,
        'Internal server error',
        null,
        [err.message]
    ));
});

// Graceful shutdown
function gracefulShutdown(signal) {
    logger.info(`Received ${signal}. Shutting down gracefully...`);

    setTimeout(() => {
        logger.error('Forced shutdown due to timeout');
        process.exit(1);
    }, 10000);

    process.exit(0);
}

process.on('SIGTERM', () => gracefulShutdown('SIGTERM'));
process.on('SIGINT', () => gracefulShutdown('SIGINT'));

// Start server
const PORT = config.server.port;
const HOST = config.server.host;

app.listen(PORT, HOST, () => {
    logger.info('='.repeat(60));
    logger.info('MCP-Style Email Server Started');
    logger.info('='.repeat(60));
    logger.info(`Server: http://${HOST}:${PORT}`);
    logger.info(`DRY_RUN mode: ${config.dryRun}`);
    logger.info(`SMTP Host: ${config.smtp.host}:${config.smtp.port}`);
    logger.info('='.repeat(60));
    logger.info('Endpoints:');
    logger.info('  POST /send-email      - Send an email');
    logger.info('  GET  /health          - Health check');
    logger.info('  GET  /verify-connection - Verify SMTP connection');
    logger.info('  GET  /config          - View configuration');
    logger.info('='.repeat(60));

    logger.logEntry(
        'SERVER_STARTED',
        'email_server.js',
        'SUCCESS',
        'LOW',
        'NOT_REQUIRED',
        {
            port: PORT,
            host: HOST,
            dry_run: config.dryRun
        }
    );
});

module.exports = app;
