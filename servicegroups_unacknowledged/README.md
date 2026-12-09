# Service group view without acknowledged problems

<!-- compatibility-badges:start -->
![Checkmk min](https://img.shields.io/badge/Checkmk%20min-2.5.0-2f4f4f) ![packaged](https://img.shields.io/badge/packaged-2.5.0p18-blue)
<!-- compatibility-badges:end -->

Adds the view *Service groups (not acknowledged)* under *Monitor > Overview*. It looks like
the builtin *Service groups* view, but the WARN, CRIT and UNKNOWN counts leave out
acknowledged services.

The builtin view takes its counts from the Livestatus columns `num_services_warn`,
`num_services_crit` and `num_services_unknown` of the table `servicegroups`. These count
every service in the state, acknowledged or not, and Livestatus has no per state column for
unacknowledged services. This package counts them with one Livestatus query per page load
on the table `servicesbygroup` (`acknowledged = 0`).

## Columns

The package adds three columns for views with the data source *Service groups, merged* or
*Service groups*:

- *Number of not acknowledged services in state WARN (service group)*
- *Number of not acknowledged services in state CRIT (service group)*
- *Number of not acknowledged services in state UNKNOWN (service group)*

They can be used in own clones of the service group views.

## Setup

1. Install the MKP and enable it (*Setup > Extension packages*).
2. Open *Monitor > Overview > Service groups (not acknowledged)*.

Services in a scheduled downtime are still counted, like in the builtin view.

## Notes

The package is a GUI plugin built on Checkmk internals, not on an official plugin API.
It may need an update after a Checkmk major update. Checkmk 2.4 and older are not supported.
