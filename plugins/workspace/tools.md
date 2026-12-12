# Workspace MCP -- Tools Reference

workspace exposes Google Workspace through 11 composite tools driven by an `action` parameter, plus `config` (credential and account management) and `help`. That is the N+2 layout every server in this stack follows: one tool per domain, never one tool per API call.

Every domain tool also accepts `account` -- the email address of the Google account the call should act as. Omit it and the call runs against the primary account. Naming an account that is not configured is an error that says so; the call is never quietly rerouted to the primary, because a silent fallback would act on the wrong mailbox or drive.

`time`, `config`, and `help` need no Google account. Both over HTTP and over stdio they answer immediately without an account (calling a domain tool returns setup instructions until an account is authorized via `workspace auth` or `config(action="account_add")`). `time` is the quickest check that the server is wired up at all.

The parameter names below are the ones the action handlers read. Where the advertised input schema lists a different name (for example `destinationFolderId`, `spaceId`, or `resourceName`), the handler ignores it.

Reads whose payload can grow are bounded to 20,000 characters by default. Raise the cap with `max_chars` (1 to 100,000) or pass `full: true` for the complete payload; truncation is always marked in the result, and pagination cursors are never cut.

Every tool is also a shell subcommand: `workspace <tool> <action> [--param <value>]... [--json]`. The MCP `config` tool is `workspace config-tool` on the command line, because `workspace config` is the operator command that reads the credential store.

## docs

Google Docs.

| Action | Purpose | Key parameters |
|---|---|---|
| `getText` | Read document text | `documentId` (required); `tabId`, `limit`, `preview` |
| `create` | Create a document | `title` (required), `content` |
| `writeText` | Insert text | `documentId`, `text` (required); `position`, `tabId` |
| `getSuggestions` | List pending suggestions | `documentId` (required) |
| `replaceText` | Find and replace | `documentId`, `findText`, `replaceText` (required); `tabId` |
| `formatText` | Apply formatting ranges | `documentId`, `formats` (required); `tabId` |

`position` accepts `"beginning"`, `"end"` (default), or a positive integer index.

## drive

Files and folders.

| Action | Purpose | Key parameters |
|---|---|---|
| `search` | Search files | `query`; `pageSize`, `pageToken`, `corpus`, `unreadOnly` |
| `findFolder` | Locate a folder by name | `folderName` |
| `createFolder` | Create a folder | `name`; `parentId` |
| `moveFile` | Move a file | `fileId`; `folderId` or `folderName` |
| `renameFile` | Rename a file | `fileId`, `newName` |
| `trashFile` | Send a file to trash | `fileId` |
| `downloadFile` | Download a file into the server's package directory (stdio only); a path outside it is rejected | `fileId`, `localPath` |
| `getComments` | Read file comments | `fileId`; `pageSize`, `pageToken` |

## calendar

Events across calendars.

| Action | Purpose | Key parameters |
|---|---|---|
| `listCalendars` | List available calendars | -- |
| `listEvents` | List events | `calendarId`, `timeMin`, `timeMax`, `maxResults`, `pageToken` (all optional) |
| `getEvent` | Read one event | `eventId`; `calendarId` |
| `createEvent` | Create an event | `start`, `end`; `calendarId`, `summary`, `description`, `attendees` |
| `updateEvent` | Modify an event | `eventId` + fields to change; `calendarId` |
| `deleteEvent` | Delete an event | `eventId`; `calendarId` |
| `respondToEvent` | Accept / decline an invite | `eventId`, `responseStatus`; `calendarId`, `responseMessage`, `sendNotification` |
| `findFreeTime` | Find open slots | `attendees`, `timeMin`, `timeMax`, `duration` |

`calendarId` defaults to the primary calendar. `listEvents` defaults to the window from now to 30 days out. `createEvent` and `updateEvent` take `start` and `end` as objects, `{"dateTime": "..."}` or `{"date": "..."}`. `responseStatus` is `accepted`, `declined`, or `tentative`.

## gmail

Mail.

| Action | Purpose | Key parameters |
|---|---|---|
| `search` | Search messages | `query`; `maxResults`, `pageToken`, `labelIds`, `includeSpamTrash` |
| `get` | Read one message | `messageId`; `format` |
| `send` | Send a message | `to`, `subject`, `body`; `cc`, `bcc`, `replyTo`, `isHtml` |
| `createDraft` | Save a draft | `to`, `subject`, `body`; `cc`, `bcc`, `replyTo`, `isHtml`, `threadId`, `attachments` |
| `sendDraft` | Send an existing draft | `draftId` |
| `modify` | Change labels on a message | `messageId`; `addLabelIds`, `removeLabelIds` |
| `batchModify` | Change labels on many messages | `messageIds`; `addLabelIds`, `removeLabelIds` |
| `modifyThread` | Change labels on a thread | `threadId`; `addLabelIds`, `removeLabelIds` |
| `downloadAttachment` | Save an attachment to a local path | `messageId`, `attachmentId`, `localPath` |
| `listLabels` | List labels | -- |
| `createLabel` | Create a label | `name`; `labelListVisibility`, `messageListVisibility` |

## sheets

Read and write Google Spreadsheets.

| Action | Purpose | Key parameters |
|---|---|---|
| `getText` | Read the sheet as text | `spreadsheetId`, optional `max_chars` / `full` |
| `getRange` | Read a specific range | `spreadsheetId`, `range` |
| `getMetadata` | Sheet names, sizes, properties | `spreadsheetId` |
| `create` | Create a new spreadsheet | `title`, optional `sheetTitles` |
| `updateRange` | Write values to a range | `spreadsheetId`, `range`, `values`, optional `valueInputOption` (`USER_ENTERED` / `RAW`) |
| `appendRows` | Append rows to a sheet | `spreadsheetId`, `range`, `values`, optional `valueInputOption` / `insertDataOption` (`INSERT_ROWS` / `OVERWRITE`) |
| `clearRange` | Clear cell values in a range | `spreadsheetId`, `range` |
| `addSheet` | Add a worksheet tab | `spreadsheetId`, `title` |

Use `drive` to trash or delete an entire spreadsheet file.

## slides

Presentations -- 19 actions covering slides, text, shapes, images, tables, and speaker notes.

| Group | Actions |
|---|---|
| Read | `getText`, `getMetadata`, `getImages`, `getSpeakerNotes`, `getSlideThumbnail` |
| Deck structure | `create`, `addSlide`, `deleteSlide`, `duplicateSlide`, `reorderSlides` |
| Text | `insertText`, `deleteText`, `replaceAllText`, `updateSpeakerNotes`, `updateTextStyle` |
| Objects | `addShape`, `addImage`, `addTable`, `updateShapeProperties` |

Common parameters: `presentationId` (every action except `create`, which takes `title`), `slideObjectId` for slide-level actions, and `objectId` for text and shape edits. `getImages` also takes `localPath`, an absolute directory to save the images in, and `getSlideThumbnail` takes `localPath`, an absolute file path for the thumbnail.

## tasks

Task lists and tasks.

| Action | Purpose | Key parameters |
|---|---|---|
| `listTaskLists` | List task lists | `maxResults`, `pageToken` (optional) |
| `listTasks` | List tasks in a list | `taskListId`; `maxResults`, `pageToken` |
| `createTask` | Create a task | `taskListId`, `title`; `notes`, `due` |
| `updateTask` | Modify a task | `taskListId`, `taskId` + fields to change |
| `completeTask` | Mark a task done | `taskListId`, `taskId` |
| `deleteTask` | Delete a task | `taskListId`, `taskId` |

## chat

Google Chat.

| Action | Purpose | Key parameters |
|---|---|---|
| `listSpaces` | List spaces | `pageSize`, `pageToken` (optional) |
| `findSpaceByName` | Locate a space by display name | `displayName` |
| `setUpSpace` | Create a space with members | `displayName`, `userNames` |
| `getMessages` | Read messages in a space | `spaceName`; `threadName`, `unreadOnly`, `orderBy`, `pageSize`, `pageToken` |
| `listThreads` | List threads in a space | `spaceName`; `pageSize`, `pageToken` |
| `sendMessage` | Post to a space | `spaceName`, `message`; `threadName` |
| `sendDm` | Direct-message a person | `email`, `message`; `threadName` |
| `findDmByEmail` | Locate the DM with a person, creating it if none exists | `email` |

## people

Profile lookups.

| Action | Purpose | Key parameters |
|---|---|---|
| `getMe` | The authenticated user's profile | -- |
| `getUserProfile` | Another person's profile | one of `userId`, `email`, `name` |
| `getUserRelations` | Relations on a profile | `userId` (default `people/me`); `relationType` |

## forms

Forms.

| Action | Purpose | Key parameters |
|---|---|---|
| `create` | Create a form | `title`; `documentTitle` |
| `get` | Read a form's structure | `formId` |
| `batchUpdate` | Add or change questions | `formId`, `requests` |
| `listResponses` | List submitted responses | `formId`; `pageSize`, `pageToken`, `filter` |
| `getResponse` | Read one response | `formId`, `responseId` |

Three things about Forms that are easy to get wrong:

- Questions are added with `batchUpdate`, not at `create`. A `create` call takes only `title` and an optional `documentTitle`.
- Responses are read-only. The Forms API cannot write one, so there is no `createResponse`.
- Listing or deleting forms goes through `drive`, not here.

`formId` also accepts the editor URL `https://docs.google.com/forms/d/<formId>/edit`.

## time

Local date, time, and timezone helpers. No Google account needed.

| Action | Purpose |
|---|---|
| `getCurrentDate` | Today's date |
| `getCurrentTime` | Current time |
| `getTimeZone` | The local timezone |

## config

Credential state and account management.

| Action | Purpose | Key parameters |
|---|---|---|
| `status` | Credential state, the configured accounts, and which one is primary | -- |
| `setup_start` | Return setup instructions: run `workspace auth` on the host (or `config(action="account_add")` in stdio) to start the Google consent flow, then retry the tool | -- |
| `setup_reset` | Wipe the calling user's saved credentials (every account in that store) | -- |
| `setup_complete` | Re-check state after consent | -- |
| `account_add` | Stdio: return a loopback URL that adds one more account once consent completes. HTTP: return the `workspace auth --user <namespace>` command to run on the host | `value` (`"primary"` makes the new account primary; stdio only) |
| `account_list` | Configured accounts and which is primary | -- |
| `account_remove` | Forget one account | `account` (required) |
| `account_set_default` | Make one account primary | `account` (required) |
| `set` | No-op -- there are no mutable runtime settings | `key`, `value` |
| `cache_clear` | No-op (nothing to clear) | -- |

The first account authorized becomes the primary. Removing the primary promotes one of the remaining accounts; removing the last one puts the server back to `awaiting_setup`. Adding an account leaves the primary unchanged unless `account_add` is called with `value="primary"` in stdio; otherwise use `account_set_default`.

`account_add` picks its flow by transport. In stdio it starts a temporary loopback consent server and returns the URL to open (the flow expires after 10 minutes). In HTTP mode consent is not served over the endpoint; it returns the `workspace auth --user <namespace>` command to run on the server host, and the OAuth client has to be a Web application type. See [setup](/servers/workspace/setup/).

## help

Full documentation for one topic.

| Parameter | Values |
|---|---|
| `topic` | `docs` \| `drive` \| `calendar` \| `gmail` \| `sheets` \| `slides` \| `tasks` \| `chat` \| `people` \| `forms` \| `time` \| `config` \| `overview` |
