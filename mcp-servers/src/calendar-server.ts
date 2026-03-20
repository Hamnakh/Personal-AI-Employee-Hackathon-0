/**
 * Calendar MCP Server
 * 
 * Provides calendar functionality via Google Calendar API:
 * - Create/read/update/delete events
 * - Check availability
 * - Find meeting times
 * - Manage calendars
 * - Handle reminders
 * 
 * Supports dry-run mode for development.
 */

import { BaseMCPServer } from './base-server.js';
import { ToolResult, CalendarEvent, CalendarFreeBusyResult, MCPServerConfig } from './types.js';

// Default configuration
const DEFAULT_CONFIG: MCPServerConfig = {
  name: 'calendar-mcp',
  version: '1.0.0',
  description: 'Calendar management via Google Calendar API',
  port: 3006,
  dryRunEnabled: true,
  logging: {
    level: 'info',
  },
  rateLimit: {
    requestsPerMinute: 100,
    burstSize: 30,
  },
};

export class CalendarMCPServer extends BaseMCPServer {
  private calendarClient: any = null;
  private defaultCalendarId: string = 'primary';

  constructor(config: Partial<MCPServerConfig> = {}) {
    super({ ...DEFAULT_CONFIG, ...config });
    this.initializeTools();
  }

  /**
   * Initialize all calendar tools
   */
  private initializeTools(): void {
    this.registerTool({
      name: 'calendar_create_event',
      description: 'Create a new calendar event',
      inputSchema: {
        type: 'object',
        properties: {
          summary: {
            type: 'string',
            description: 'Event title/summary',
            required: true,
          },
          description: {
            type: 'string',
            description: 'Event description',
          },
          start: {
            type: 'string',
            description: 'Start time (ISO 8601)',
            required: true,
          },
          end: {
            type: 'string',
            description: 'End time (ISO 8601)',
            required: true,
          },
          location: {
            type: 'string',
            description: 'Event location',
          },
          attendees: {
            type: 'array',
            items: { type: 'string' },
            description: 'Attendee email addresses',
          },
          reminders: {
            type: 'array',
            items: {
              type: 'object',
              properties: {
                method: { type: 'string', enum: ['email', 'popup'] },
                minutes: { type: 'number' },
              },
            },
            description: 'Reminder settings',
          },
          recurrence: {
            type: 'array',
            items: { type: 'string' },
            description: 'Recurrence rules (RRULE format)',
          },
          calendarId: {
            type: 'string',
            description: 'Calendar ID (default: primary)',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['summary', 'start', 'end'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleCreateEvent(params));

    this.registerTool({
      name: 'calendar_get_events',
      description: 'Get events from calendar',
      inputSchema: {
        type: 'object',
        properties: {
          calendarId: {
            type: 'string',
            description: 'Calendar ID (default: primary)',
          },
          timeMin: {
            type: 'string',
            description: 'Start of time range (ISO 8601)',
          },
          timeMax: {
            type: 'string',
            description: 'End of time range (ISO 8601)',
          },
          maxResults: {
            type: 'number',
            description: 'Maximum events to return',
            default: 50,
          },
          orderBy: {
            type: 'string',
            enum: ['startTime', 'updated'],
            description: 'Order by field',
            default: 'startTime',
          },
          singleEvents: {
            type: 'boolean',
            description: 'Expand recurring events',
            default: true,
          },
          query: {
            type: 'string',
            description: 'Free text search query',
          },
        },
      },
    }, async (params) => await this.handleGetEvents(params));

    this.registerTool({
      name: 'calendar_get_event',
      description: 'Get a specific event by ID',
      inputSchema: {
        type: 'object',
        properties: {
          eventId: {
            type: 'string',
            description: 'Event ID',
            required: true,
          },
          calendarId: {
            type: 'string',
            description: 'Calendar ID (default: primary)',
          },
        },
        required: ['eventId'],
      },
    }, async (params) => await this.handleGetEvent(params));

    this.registerTool({
      name: 'calendar_update_event',
      description: 'Update an existing event',
      inputSchema: {
        type: 'object',
        properties: {
          eventId: {
            type: 'string',
            description: 'Event ID to update',
            required: true,
          },
          summary: {
            type: 'string',
            description: 'New event title',
          },
          description: {
            type: 'string',
            description: 'New description',
          },
          start: {
            type: 'string',
            description: 'New start time (ISO 8601)',
          },
          end: {
            type: 'string',
            description: 'New end time (ISO 8601)',
          },
          location: {
            type: 'string',
            description: 'New location',
          },
          attendees: {
            type: 'array',
            items: { type: 'string' },
            description: 'New attendee list',
          },
          calendarId: {
            type: 'string',
            description: 'Calendar ID (default: primary)',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['eventId'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleUpdateEvent(params));

    this.registerTool({
      name: 'calendar_delete_event',
      description: 'Delete an event',
      inputSchema: {
        type: 'object',
        properties: {
          eventId: {
            type: 'string',
            description: 'Event ID to delete',
            required: true,
          },
          calendarId: {
            type: 'string',
            description: 'Calendar ID (default: primary)',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['eventId'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleDeleteEvent(params));

    this.registerTool({
      name: 'calendar_check_availability',
      description: 'Check free/busy availability for attendees',
      inputSchema: {
        type: 'object',
        properties: {
          startTime: {
            type: 'string',
            description: 'Start of availability window (ISO 8601)',
            required: true,
          },
          endTime: {
            type: 'string',
            description: 'End of availability window (ISO 8601)',
            required: true,
          },
          attendees: {
            type: 'array',
            items: { type: 'string' },
            description: 'Attendee email addresses to check',
          },
          timeZone: {
            type: 'string',
            description: 'Timezone for the query',
            default: 'UTC',
          },
        },
        required: ['startTime', 'endTime'],
      },
    }, async (params) => await this.handleCheckAvailability(params));

    this.registerTool({
      name: 'calendar_find_meeting_time',
      description: 'Find available meeting times for attendees',
      inputSchema: {
        type: 'object',
        properties: {
          duration: {
            type: 'number',
            description: 'Meeting duration in minutes',
            required: true,
          },
          attendees: {
            type: 'array',
            items: { type: 'string' },
            description: 'Attendee email addresses',
          },
          timeMin: {
            type: 'string',
            description: 'Earliest start time (ISO 8601)',
          },
          timeMax: {
            type: 'string',
            description: 'Latest end time (ISO 8601)',
          },
          maxResults: {
            type: 'number',
            description: 'Maximum time slots to return',
            default: 5,
          },
        },
        required: ['duration'],
      },
    }, async (params) => await this.handleFindMeetingTime(params));

    this.registerTool({
      name: 'calendar_accept_event',
      description: 'Accept/RSVP yes to an event invitation',
      inputSchema: {
        type: 'object',
        properties: {
          eventId: {
            type: 'string',
            description: 'Event ID',
            required: true,
          },
          calendarId: {
            type: 'string',
            description: 'Calendar ID (default: primary)',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['eventId'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleAcceptEvent(params));

    this.registerTool({
      name: 'calendar_decline_event',
      description: 'Decline/RSVP no to an event invitation',
      inputSchema: {
        type: 'object',
        properties: {
          eventId: {
            type: 'string',
            description: 'Event ID',
            required: true,
          },
          calendarId: {
            type: 'string',
            description: 'Calendar ID (default: primary)',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['eventId'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleDeclineEvent(params));

    this.registerTool({
      name: 'calendar_get_calendars',
      description: 'List all calendars accessible to the user',
      inputSchema: {
        type: 'object',
        properties: {
          maxResults: {
            type: 'number',
            description: 'Maximum calendars to return',
            default: 50,
          },
        },
      },
    }, async (params) => await this.handleGetCalendars(params));

    this.registerTool({
      name: 'calendar_create_calendar',
      description: 'Create a new calendar',
      inputSchema: {
        type: 'object',
        properties: {
          summary: {
            type: 'string',
            description: 'Calendar name',
            required: true,
          },
          description: {
            type: 'string',
            description: 'Calendar description',
          },
          timeZone: {
            type: 'string',
            description: 'Calendar timezone',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['summary'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleCreateCalendar(params));

    this.registerTool({
      name: 'calendar_quick_add',
      description: 'Quick add event from natural language text',
      inputSchema: {
        type: 'object',
        properties: {
          text: {
            type: 'string',
            description: 'Natural language event description',
            required: true,
          },
          calendarId: {
            type: 'string',
            description: 'Calendar ID (default: primary)',
          },
          dryRun: {
            type: 'boolean',
            description: 'Dry-run mode',
          },
        },
        required: ['text'],
      },
      dryRunSupported: true,
    }, async (params) => await this.handleQuickAdd(params));
  }

  /**
   * Handle create event
   */
  private async handleCreateEvent(params: Record<string, unknown>): Promise<ToolResult> {
    const summary = params.summary as string;
    const description = params.description as string;
    const start = params.start as string;
    const end = params.end as string;
    const location = params.location as string;
    const attendees = params.attendees as string[];
    const reminders = params.reminders as Array<{ method: string; minutes: number }>;
    const recurrence = params.recurrence as string[];
    const calendarId = (params.calendarId as string) || this.defaultCalendarId;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('calendar_create_event', {
        summary, start, end, location, attendees, calendarId,
      });
    }

    try {
      const calendar = await this.getCalendarClient();
      
      const eventRequest: any = {
        summary,
        start: { dateTime: start, timeZone: 'UTC' },
        end: { dateTime: end, timeZone: 'UTC' },
      };

      if (description) eventRequest.description = description;
      if (location) eventRequest.location = location;
      if (attendees) {
        eventRequest.attendees = attendees.map((email) => ({ email }));
      }
      if (reminders) {
        eventRequest.reminders = {
          useDefault: false,
          overrides: reminders,
        };
      }
      if (recurrence) {
        eventRequest.recurrence = recurrence;
      }

      const event = await calendar.events.insert({
        calendarId,
        requestBody: eventRequest,
        sendUpdates: attendees ? 'all' : 'none',
      });

      return {
        success: true,
        data: {
          eventId: event.data.id,
          summary: event.data.summary,
          start: event.data.start?.dateTime,
          end: event.data.end?.dateTime,
          htmlLink: event.data.htmlLink,
          status: event.data.status,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to create event',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get events
   */
  private async handleGetEvents(params: Record<string, unknown>): Promise<ToolResult> {
    const calendarId = (params.calendarId as string) || this.defaultCalendarId;
    const timeMin = params.timeMin as string;
    const timeMax = params.timeMax as string;
    const maxResults = Math.min((params.maxResults as number) || 50, 2500);
    const orderBy = (params.orderBy as string) || 'startTime';
    const singleEvents = params.singleEvents !== false;
    const query = params.query as string;

    try {
      const calendar = await this.getCalendarClient();
      
      const request: any = {
        calendarId,
        maxResults,
        orderBy,
        singleEvents,
      };

      if (timeMin) request.timeMin = timeMin;
      if (timeMax) request.timeMax = timeMax;
      if (query) request.q = query;

      const response = await calendar.events.list(request);

      const events: CalendarEvent[] = response.data.items?.map((event: any) => ({
        id: event.id,
        summary: event.summary,
        description: event.description,
        start: event.start,
        end: event.end,
        location: event.location,
        attendees: event.attendees,
        organizer: event.organizer,
        status: event.status,
        htmlLink: event.htmlLink,
        recurrence: event.recurrence,
      })) || [];

      return {
        success: true,
        data: {
          events,
          count: events.length,
          nextPageToken: response.data.nextPageToken,
          calendarId,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get events',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get event
   */
  private async handleGetEvent(params: Record<string, unknown>): Promise<ToolResult> {
    const eventId = params.eventId as string;
    const calendarId = (params.calendarId as string) || this.defaultCalendarId;

    try {
      const calendar = await this.getCalendarClient();
      
      const event = await calendar.events.get({
        calendarId,
        eventId,
      });

      const calendarEvent: CalendarEvent = {
        id: event.data.id,
        summary: event.data.summary,
        description: event.data.description,
        start: event.data.start,
        end: event.data.end,
        location: event.data.location,
        attendees: event.data.attendees,
        organizer: event.data.organizer,
        status: event.data.status,
        htmlLink: event.data.htmlLink,
        recurrence: event.data.recurrence,
      };

      return {
        success: true,
        data: calendarEvent,
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get event',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle update event
   */
  private async handleUpdateEvent(params: Record<string, unknown>): Promise<ToolResult> {
    const eventId = params.eventId as string;
    const calendarId = (params.calendarId as string) || this.defaultCalendarId;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('calendar_update_event', { eventId, ...params });
    }

    try {
      const calendar = await this.getCalendarClient();
      
      // First get the existing event
      const existingEvent = await calendar.events.get({ calendarId, eventId });
      
      // Update fields
      if (params.summary) existingEvent.data.summary = params.summary;
      if (params.description !== undefined) existingEvent.data.description = params.description;
      if (params.start) {
        existingEvent.data.start = { dateTime: params.start, timeZone: 'UTC' };
      }
      if (params.end) {
        existingEvent.data.end = { dateTime: params.end, timeZone: 'UTC' };
      }
      if (params.location !== undefined) existingEvent.data.location = params.location;
      if (params.attendees) {
        existingEvent.data.attendees = params.attendees.map((email: string) => ({ email }));
      }

      const event = await calendar.events.update({
        calendarId,
        eventId,
        requestBody: existingEvent.data,
        sendUpdates: params.attendees ? 'all' : 'none',
      });

      return {
        success: true,
        data: {
          eventId: event.data.id,
          summary: event.data.summary,
          updated: event.data.updated,
          htmlLink: event.data.htmlLink,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to update event',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle delete event
   */
  private async handleDeleteEvent(params: Record<string, unknown>): Promise<ToolResult> {
    const eventId = params.eventId as string;
    const calendarId = (params.calendarId as string) || this.defaultCalendarId;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('calendar_delete_event', { eventId, calendarId });
    }

    try {
      const calendar = await this.getCalendarClient();
      
      await calendar.events.delete({
        calendarId,
        eventId,
      });

      return {
        success: true,
        data: {
          eventId,
          deleted: true,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to delete event',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle check availability
   */
  private async handleCheckAvailability(params: Record<string, unknown>): Promise<ToolResult> {
    const startTime = params.startTime as string;
    const endTime = params.endTime as string;
    const attendees = params.attendees as string[];
    const timeZone = (params.timeZone as string) || 'UTC';

    try {
      const calendar = await this.getCalendarClient();
      
      const items: any[] = [{ calendar: this.defaultCalendarId }];
      if (attendees) {
        attendees.forEach((email) => {
          items.push({ calendar: email });
        });
      }

      const response = await calendar.freebusy.query({
        requestBody: {
          timeMin: startTime,
          timeMax: endTime,
          timeZone,
          items,
        },
      });

      const result: CalendarFreeBusyResult = {
        calendars: response.data.calendars,
      };

      return {
        success: true,
        data: result,
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to check availability',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle find meeting time
   */
  private async handleFindMeetingTime(params: Record<string, unknown>): Promise<ToolResult> {
    const duration = params.duration as number;
    const attendees = params.attendees as string[];
    const timeMin = (params.timeMin as string) || new Date().toISOString();
    const timeMax = (params.timeMax as string) || new Date(Date.now() + 7 * 24 * 60 * 60 * 1000).toISOString();
    const maxResults = (params.maxResults as number) || 5;

    try {
      const calendar = await this.getCalendarClient();
      
      // Get busy times for all attendees
      const items: any[] = [{ calendar: this.defaultCalendarId }];
      if (attendees) {
        attendees.forEach((email) => {
          items.push({ calendar: email });
        });
      }

      const busyResponse = await calendar.freebusy.query({
        requestBody: {
          timeMin,
          timeMax,
          items,
        },
      });

      // Collect all busy periods
      const allBusy: Array<{ start: string; end: string }> = [];
      Object.values(busyResponse.data.calendars || {}).forEach((cal: any) => {
        if (cal.busy) {
          allBusy.push(...cal.busy);
        }
      });

      // Sort busy periods by start time
      allBusy.sort((a, b) => new Date(a.start).getTime() - new Date(b.start).getTime());

      // Find free slots
      const freeSlots: Array<{ start: string; end: string }> = [];
      const durationMs = duration * 60 * 1000;
      const minStart = new Date(timeMin).getTime();
      const maxEnd = new Date(timeMax).getTime();

      let currentTime = minStart;

      for (const busy of allBusy) {
        const busyStart = new Date(busy.start).getTime();
        const busyEnd = new Date(busy.end).getTime();

        if (busyStart > currentTime) {
          // Found a free slot
          const slotEnd = Math.min(busyStart, maxEnd);
          if (slotEnd - currentTime >= durationMs) {
            freeSlots.push({
              start: new Date(currentTime).toISOString(),
              end: new Date(currentTime + durationMs).toISOString(),
            });

            if (freeSlots.length >= maxResults) break;
          }
        }

        currentTime = Math.max(currentTime, busyEnd);
      }

      // Check for slot after last busy period
      if (freeSlots.length < maxResults && currentTime < maxEnd) {
        if (maxEnd - currentTime >= durationMs) {
          freeSlots.push({
            start: new Date(currentTime).toISOString(),
            end: new Date(currentTime + durationMs).toISOString(),
          });
        }
      }

      return {
        success: true,
        data: {
          duration,
          availableSlots: freeSlots,
          count: freeSlots.length,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to find meeting time',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle accept event
   */
  private async handleAcceptEvent(params: Record<string, unknown>): Promise<ToolResult> {
    const eventId = params.eventId as string;
    const calendarId = (params.calendarId as string) || this.defaultCalendarId;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('calendar_accept_event', { eventId });
    }

    try {
      const calendar = await this.getCalendarClient();
      
      await calendar.events.patch({
        calendarId,
        eventId,
        requestBody: {
          attendees: [{ email: 'me', responseStatus: 'accepted' }],
        },
      });

      return {
        success: true,
        data: {
          eventId,
          responseStatus: 'accepted',
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to accept event',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle decline event
   */
  private async handleDeclineEvent(params: Record<string, unknown>): Promise<ToolResult> {
    const eventId = params.eventId as string;
    const calendarId = (params.calendarId as string) || this.defaultCalendarId;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('calendar_decline_event', { eventId });
    }

    try {
      const calendar = await this.getCalendarClient();
      
      await calendar.events.patch({
        calendarId,
        eventId,
        requestBody: {
          attendees: [{ email: 'me', responseStatus: 'declined' }],
        },
      });

      return {
        success: true,
        data: {
          eventId,
          responseStatus: 'declined',
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to decline event',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle get calendars
   */
  private async handleGetCalendars(params: Record<string, unknown>): Promise<ToolResult> {
    const maxResults = Math.min((params.maxResults as number) || 50, 250);

    try {
      const calendar = await this.getCalendarClient();
      
      const response = await calendar.calendarList.list({ maxResults });

      const calendars = response.data.items?.map((cal: any) => ({
        id: cal.id,
        summary: cal.summary,
        description: cal.description,
        timeZone: cal.timeZone,
        backgroundColor: cal.backgroundColor,
        primary: cal.primary,
        accessRole: cal.accessRole,
      })) || [];

      return {
        success: true,
        data: {
          calendars,
          count: calendars.length,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to get calendars',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle create calendar
   */
  private async handleCreateCalendar(params: Record<string, unknown>): Promise<ToolResult> {
    const summary = params.summary as string;
    const description = params.description as string;
    const timeZone = params.timeZone as string;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('calendar_create_calendar', { summary, description, timeZone });
    }

    try {
      const calendar = await this.getCalendarClient();
      
      const newCalendar = await calendar.calendars.insert({
        requestBody: {
          summary,
          description,
          timeZone: timeZone || 'UTC',
        },
      });

      return {
        success: true,
        data: {
          calendarId: newCalendar.data.id,
          summary: newCalendar.data.summary,
          htmlLink: `https://calendar.google.com/calendar?cid=${newCalendar.data.id}`,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to create calendar',
        metadata: this.getMetadata(),
      };
    }
  }

  /**
   * Handle quick add
   */
  private async handleQuickAdd(params: Record<string, unknown>): Promise<ToolResult> {
    const text = params.text as string;
    const calendarId = (params.calendarId as string) || this.defaultCalendarId;

    if (this.isDryRun(params)) {
      return this.createDryRunResult('calendar_quick_add', { text });
    }

    try {
      const calendar = await this.getCalendarClient();
      
      const event = await calendar.events.quickAdd({
        calendarId,
        text,
        sendUpdates: 'none',
      });

      return {
        success: true,
        data: {
          eventId: event.data.id,
          summary: event.data.summary,
          start: event.data.start?.dateTime,
          end: event.data.end?.dateTime,
          htmlLink: event.data.htmlLink,
        },
        metadata: { ...this.getMetadata(), duration_ms: Date.now() },
      };
    } catch (error) {
      return {
        success: false,
        error: error instanceof Error ? error.message : 'Failed to quick add event',
        metadata: this.getMetadata(),
      };
    }
  }

  // ============================================
  // Helper Methods
  // ============================================

  private async getCalendarClient(): Promise<any> {
    if (!this.calendarClient) {
      const { google } = await import('googleapis');
      
      const auth = await google.auth.getClient({
        scopes: ['https://www.googleapis.com/auth/calendar'],
      });
      
      this.calendarClient = google.calendar({ version: 'v3', auth });
    }
    
    return this.calendarClient;
  }
}

// Start server if run directly
if (process.argv[1]?.endsWith('calendar-server.ts')) {
  const server = new CalendarMCPServer({
    dryRunEnabled: process.env.DRY_RUN !== 'false',
    logging: {
      level: process.env.LOG_LEVEL || 'info',
    },
  });
  
  server.start().catch(console.error);
}

export default CalendarMCPServer;
