# ServiceNow Notification (custom Scripted REST API)

<!-- compatibility-badges:start -->
![Checkmk min](https://img.shields.io/badge/Checkmk%20min-2.4.0-2f4f4f) ![packaged](https://img.shields.io/badge/packaged-2.5.0-blue)
<!-- compatibility-badges:end -->

Notification plugin that creates and closes ServiceNow incidents for Checkmk host and service events, using Checkmk contact groups to derive the ServiceNow assignment group. A contact group prefix of `SNOW_<number>_...` determines the assignment: the group with the highest number wins, and host or service custom attributes can override it explicitly.

> Renamed from `service_now_notify`. Up to version 2.1.1 this plugin was published as `service_now_notify`. That name now belongs to a new plugin that uses the standard ServiceNow Table API. The code of this plugin is unchanged, only the package, script and ruleset names changed.

### Migrating from `service_now_notify` 2.1.1 or older

Checkmk notification rules store the name of the notification script, and the parameters are bound to that name. The rename therefore needs manual steps:

1. Install `servicenow_custom_api_notify` before (or instead of) updating `service_now_notify`. Installing `service_now_notify` 3.0.0 or newer over 2.1.1 replaces the custom API script with the Table API plugin.
2. In every notification rule that uses *Service Now Notify*, select *ServiceNow Notify (custom API)* as notification method and enter API URL, user, password and proxy again (stored passwords can be reused).
3. Activate the changes and send a test notification.

Rules that still point to `service_now_notify` stop working with the old parameters once version 3.0.0 is installed: the new script exits with an error that names this plugin.

## How it works

On `PROBLEM` notifications the script POSTs a JSON payload to
`<api_url>checkmk/incident/create` using HTTP Basic authentication. On `RECOVERY` it posts to `checkmk/incident/close`. Both endpoints are called through an optional HTTPS proxy.

Key payload fields:

- `QUELLEID`: `<site>|<host>[|<service>]`
- `FQDN`, `KURZBESCHREIBUNG` (plugin output), `SERVERITY` (state)
- `MP`: management pack dict with hostname/service/contacts
- `ASSIGNMENT`: picked from contact groups whose names start with `SNOW_`, comparing the numeric segment between the first two underscores. Default fallback is `SNOW_000_OS`.
- `ASSIGNMENT_GROUP`: overridden by the host custom attribute `HOST_SNOW_RESP_GRP` or the service custom attribute `SERVICE_SVC_SNOW_RESP_GRP_2` when present.
- `DISPOSITION`: derived from the service level (`0 -> Keine_Bereitschaft`, `10 -> Bereitschaft`).

### On-call duty suppression via service labels

Service labels can force the service level (and therefore `DISPOSITION`) down to `0` (`Keine_Bereitschaft`) for selected states, so an incident is still created but on-call duty is not raised:

| Label (set to value `OFF`) | Effect |
| --- | --- |
| `SNOW_onCALLDUTY_WARN` | Drops the service level to `0` when the service is `WARN` (state 1). |
| `SNOW_onCALLDUTY_CRIT` | Drops the service level to `0` when the service is `CRIT` (state 2). |
| `SNOW_onCALLDUTY_ALL` | Drops the service level to `0` for both `WARN` and `CRIT`. |

Labels are read from the notification context as `SERVICELABEL_<key>` and matched case-sensitively. Host notifications are unaffected.

Debug and error information is written to `~/var/log/snow_notify.log`.

## Package contents

| Path | Purpose |
| --- | --- |
| `src/notifications/servicenow_custom_api_notify` | Notification script executed by Checkmk. |
| `src/servicenow_custom_api_notify/rulesets/servicenow_custom_api_notify.py` | WATO notification parameter form (API URL, user, password, proxy). |

## Installation

1. Install the MKP on the Checkmk site.
2. Create a new notification rule and select *ServiceNow Notify (custom API)* as the plugin.
3. Configure API URL (with trailing slash), basic auth credentials, and optional proxy.
4. Assign Checkmk contact groups following the `SNOW_<NN>_<name>` scheme so that the script can pick the right assignment group, or set the `SNOW_RESP_GRP` custom host/service attributes to override.

## Configuration

| Parameter | Type | Meaning |
| --- | --- | --- |
| `api_url` | String | Base URL of the ServiceNow integration endpoint (the script appends `checkmk/incident/create` or `checkmk/incident/close`). |
| `api_user` | String | HTTP Basic user. |
| `api_password` | Password | HTTP Basic password. |
| `proxy` | String | Optional HTTPS proxy. |

## Known limitations

- The ruleset uses the mixed legacy/new form-spec notification API (`recompose` + `notification_parameter_registry`) and will need adjustments if that compatibility shim is removed in a later Checkmk release.
- Payload field names are in German (`QUELLE`, `ZIEL`, `KURZBESCHREIBUNG`, ...) because they target a specific customer middleware, adjust the script if your ServiceNow bridge expects different keys.
- `DISPOSITION` only distinguishes two service levels (`0` and `10`); other values fall back to `N/A`.
- Only `PROBLEM` and `RECOVERY` notification types are handled; everything else exits silently.

## Changelog

- 2.1.2: renamed from `service_now_notify` to `servicenow_custom_api_notify` (package, notification script, ruleset). No functional change. See *Migrating* above.
