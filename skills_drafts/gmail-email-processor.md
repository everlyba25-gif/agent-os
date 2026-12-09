---
name: gmail-email-processor
description: Skill for fetching and processing Gmail emails
version: 1.0.0
author: Agent-OS
---

# Gmail Email Processor Skill

This skill provides actions for fetching unread emails from Gmail using the Gmail API.

## Actions

### fetch_unread_emails
Fetch unread emails from Gmail for a specific date.

**Parameters:**
- `date` (string, required): Date in YYYY-MM-DD format
- `max_results` (integer, optional): Maximum number of emails to fetch (default: 50)

**Returns:**
List of emails with: sender, subject, body, date, message_id

### mark_as_read
Mark emails as read.

**Parameters:**
- `message_ids` (array of strings, required): List of message IDs to mark as read

**Returns:**
Success status

### get_email_details
Get full details of a specific email.

**Parameters:**
- `message_id` (string, required): Gmail message ID

**Returns:**
Full email details including headers, body, attachments