# ServiceNow Notification (Table API)

<!-- compatibility-badges:start -->
![Checkmk min](https://img.shields.io/badge/Checkmk%20min-2.4.0-2f4f4f) ![packaged](https://img.shields.io/badge/packaged-2.5.0-blue)
<!-- compatibility-badges:end -->

Notification plugin that creates ServiceNow incidents through the standard Table API on `PROBLEM` notifications, acknowledges the Checkmk problem with the incident number and resolves the incident on `RECOVERY`. It needs no Scripted REST API or other customizing on the ServiceNow side, only a user with read and write access to the `incident` table.

> **Version 3.0.0 is a different plugin.** Up to 2.1.1, `service_now_notify` called the custom Scripted REST endpoints `checkmk/incident/create` and `checkmk/incident/close` of one specific integration. That plugin now lives on unchanged as `servicenow_custom_api_notify`. Updating `service_now_notify` from 2.x to 3.0.0 replaces the custom API script with this Table API plugin, and existing rules stop working: the script exits with an error that names `servicenow_custom_api_notify`. If you use the custom endpoints, install `servicenow_custom_api_notify` and point your notification rules to it before (or instead of) the update. See its README for the steps.

## How it works

Every incident carries a correlation ID `<site>|<host>` for host notifications and `<site>|<host>|<service>` for service notifications (`<site>|<host>|EC <event id>` for Event Console events). The ID is written to the incident field `correlation_id`, `correlation_display` is set to `Checkmk`.

- `PROBLEM`: the script looks for active incidents with this correlation ID (`GET /api/now/table/incident?sysparm_query=correlation_display=Checkmk^correlation_id=<id>^active=true^ORDERBYDESCsys_created_on`, with `sysparm_limit=20` and `sysparm_no_count=true`). If there is none, it creates one (`POST /api/now/table/incident`) and acknowledges the problem in Checkmk with the incident number (see below). If one is still open (for example WARN followed by CRIT), it adds a work note with the new state instead of creating a second incident.
- `RECOVERY`: all active incidents with the correlation ID are updated (`PATCH /api/now/table/incident/<sys_id>`) with `state` and `incident_state` (6 Resolved or 7 Closed), `close_code` and `close_notes`. Without an open incident nothing happens.
- `ACKNOWLEDGEMENT`, `DOWNTIMESTART`, `DOWNTIMEEND`, `DOWNTIMECANCELLED`: a work note with user and comment is added to the open incidents, see below. Without an open incident nothing happens. With write back mode *Acknowledge the problem* acknowledgements are ignored.
- Other notification types (flapping, custom) are ignored.

ServiceNow drops query conditions on fields the user is not allowed to read and then returns all incidents that match the remaining conditions. A recovery would then resolve incidents of other objects. The script therefore reads `correlation_id`, `correlation_display` and `active` of every returned incident and only acts on incidents where all three match. Other incidents are left alone and a warning is logged. If the log shows this warning, give the user read access to these fields: otherwise every `PROBLEM` creates a new incident because the open one is never found.

### Work notes for acknowledgements and downtimes

With *Work notes for acknowledgements and downtimes* (on by default) acknowledgements and downtime start, end and cancel add a work note to the open incident, for example:

```
Acknowledged in Checkmk
User: <user>
Comment: <comment>
```

With write back mode *Acknowledge the problem* (the default) the plugin acknowledges the problem itself, so acknowledgements get no work note at all: the incident number in the acknowledgement already links both sides. Downtimes still get the note.

In the other modes the note is only written for acknowledgements done in Checkmk. An acknowledgement that comes from ServiceNow, for example a ServiceNow side integration that acknowledges the problem in Checkmk when someone takes the incident, would only echo the incident's own activity back into it. Such an acknowledgement gets no work note. It is recognized by the author `ServiceNow` or a comment that starts with `ServiceNow incident`.

Acknowledgement and downtime notifications only reach the script if the notification rule includes these events (*Acknowledgement of problem*, *Start or end of downtime*).

Fields of a new incident:

| Field | Value |
| --- | --- |
| `short_description` | `Checkmk: <host> / <service> is <state>: <output>`, cut to 160 characters |
| `description` | host, service, state, output, long output, site and time |
| `correlation_id`, `correlation_display` | see above |
| `caller_id`, `assignment_group`, `category`, `subcategory` | from the rule, if set |
| `impact`, `urgency` | from the rule, if set (1 High, 2 Medium, 3 Low) |
| `cmdb_ci` | the host name, if enabled |
| any other field | from *Additional incident fields* |

The correlation ID has at most 100 characters (the default length of `correlation_id`): longer IDs are cut and get a SHA1 of the full ID appended. A `^` in host or service names is replaced by `_`, because `^` separates the conditions of a ServiceNow query.

### Writing the incident number back

*Write incident number back* decides what happens in Checkmk after an incident was created. The text is always `ServiceNow incident <number>`, the author `ServiceNow`.

- *Acknowledge the problem* (default): host and service problems are acknowledged (`ACKNOWLEDGE_HOST_PROBLEM` / `ACKNOWLEDGE_SVC_PROBLEM`, sticky, persistent comment, no notification). The acknowledgement sends no notification of its own, so it never loops back to ServiceNow. Event Console events are acknowledged with the number as comment (EC command `UPDATE` with the acknowledge flag, phase `ack`, owner unchanged).
- *Add a comment*: host and services get a persistent comment, Event Console events get the number as comment and stay open (phase and owner unchanged).
- *Do not write back*: nothing is written to Checkmk.

A failed write back is logged, the notification still counts as sent so that no second incident gets created.

### Exit codes

- 0: done (also when there was nothing to do).
- 1: ServiceNow not reachable, Checkmk retries the notification. A retried `PROBLEM` finds the incident if it was created and adds a work note.
- 2: ServiceNow answered with an error, or the rule is incomplete.

Log: `~/var/log/service_now_notify.log`. Header names are logged, header values and passwords never.

## Package contents

| Path | Purpose |
| --- | --- |
| `src/notifications/service_now_notify` | Notification script executed by Checkmk. |
| `src/service_now_notify/rulesets/service_now_notify.py` | Notification parameter form. |

## Installation

1. Install the MKP on the Checkmk site.
2. Create a notification rule and select *ServiceNow (Table API)* as notification method.
3. Enter instance URL, user and password, and the incident fields you need.
4. Send a test notification and check the incident in ServiceNow.

## Configuration

| Parameter | Meaning |
| --- | --- |
| Instance URL | Base URL, for example `https://example.service-now.com`. |
| User, Password | HTTP basic authentication. The password can come from the password store. |
| HTTP proxy | Checkmk proxy setting: environment (default), no proxy, a global proxy or an explicit URL. |
| Timeout | Timeout of every request in seconds, default 10. |
| Additional HTTP headers | Name and value, the value is stored like a password (password store possible). For gateways that want an API key. |
| Caller, Assignment group | `caller_id` and `assignment_group`: sys_id (recommended) or the display value. |
| Category, Subcategory | Choice values of the instance. |
| Impact, Urgency | 1 High, 2 Medium, 3 Low. |
| Configuration item | Sets `cmdb_ci` to the Checkmk host name. |
| Additional incident fields | Any further field, for example `contact_type` or a custom `u_` field. Overrides the fields above. |
| State on recovery | Resolved (6, default) or Closed (7). |
| Resolution code | `close_code`, default `Solution provided`. Must be a resolution code of the instance; older releases use for example `Solved (Permanently)`. |
| Resolution notes | `close_notes`, default `Recovered in Checkmk`, the Checkmk state and output are added. |
| Work notes for acknowledgements and downtimes | See above, on by default. |
| Write incident number back | Acknowledge the problem (default), add a comment or do not write back, see above. |

## Known limitations

- ServiceNow requires `close_code` and `close_notes` to resolve an incident. With a resolution code the instance does not know, the update may be rejected (data policy) or stored with an invalid value.
- Business rules or ACLs of the instance can block the state change even when the API answers 200.
- The write back uses the local sockets of the site that runs the notification. With notifications forwarded to a central site, the event or object must exist on that site.
- Bulk notifications are not supported.

## Changelog

- 3.0.0: new plugin for the standard ServiceNow Table API, acknowledges the Checkmk problem with the incident number, with work notes for acknowledgements and downtimes and the Checkmk proxy setting, replacing the former `service_now_notify` 2.x under the same package name. The former plugin (custom Scripted REST endpoints) is now `servicenow_custom_api_notify`. Rules created for 2.x do not work with 3.0.0 and must be moved to `servicenow_custom_api_notify`.
