#!/usr/bin/env python3

"""
Kuhn & Rueß GmbH
Consulting and Development
https://kuhn-ruess.de
"""
import json

from cmk.agent_based.v2 import (
    AgentSection,
    CheckPlugin,
    Metric,
    Result,
    Service,
    State,
)


def parse_cmdb_syncer_data_quality(string_table):
    """
    Parse the checks into a dict by name, or keep the API error
    """
    try:
        parsed = json.loads(string_table[0][0])
    except (IndexError, ValueError):
        return None
    if isinstance(parsed, dict):
        return {'error': parsed.get('message', 'API error')}
    return {'checks': {check['name']: check for check in parsed if check.get('name')}}


def discover_cmdb_syncer_data_quality(section):
    """
    One service per check
    """
    for name in section.get('checks', {}):
        yield Service(item=name)


def _limits_text(check):
    """
    The limits of a check in one line
    """
    parts = []
    if check.get('minimum') is not None:
        parts.append(f"min {check['minimum']}")
    if check.get('maximum') is not None:
        parts.append(f"max {check['maximum']}")
    if check.get('max_change_percent') is not None:
        parts.append(f"change {check['max_change_percent']:g}% from {check.get('last_good_value')}")
    return ', '.join(parts) or 'none'


def check_cmdb_syncer_data_quality(item, section):
    """
    State of the last gate run of one check
    """
    if 'error' in section:
        yield Result(state=State.CRIT, summary=section['error'])
        return
    check = section['checks'].get(item)
    if check is None:
        return

    state = check.get('state')
    if state is None:
        yield Result(state=State.OK, summary="Not run by the Data Quality Gate yet")
    elif state == 'ok':
        yield Result(state=State.OK, summary=f"Value: {check.get('value')}")
    elif state == 'failed':
        yield Result(state=State.CRIT, summary=f"Failed: {check.get('message')}")
    else:
        yield Result(state=State.CRIT, summary=f"Error: {check.get('message')}")

    if check.get('value') is not None:
        yield Metric('cmdb_syncer_data_quality_value', check['value'])
    yield Result(state=State.OK, notice=f"Limits: {_limits_text(check)}")
    if check.get('search'):
        yield Result(state=State.OK, notice=f"Search: {check['search']}")
    if check.get('kind') == 'entries':
        yield Result(state=State.OK, notice=f"Sum of the entries of {check.get('attribute')}")
    if check.get('last_run'):
        yield Result(state=State.OK, notice=f"Last gate run (UTC): {check['last_run']}")


agent_section_cmdb_syncer_data_quality = AgentSection(
    name = "cmdb_syncer_data_quality",
    parse_function = parse_cmdb_syncer_data_quality,
)


check_plugin_cmdb_syncer_data_quality = CheckPlugin(
    name = "cmdb_syncer_data_quality",
    sections = ["cmdb_syncer_data_quality"],
    service_name = "Data Quality %s",
    discovery_function = discover_cmdb_syncer_data_quality,
    check_function = check_cmdb_syncer_data_quality,
)
