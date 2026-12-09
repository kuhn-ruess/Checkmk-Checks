#!/usr/bin/env python3
# -*- encoding: utf-8; py-indent-offset: 4 -*-

"""
Kuhn & Rueß GmbH
Consulting and Development
https://kuhn-ruess.de
"""

from cmk.rulesets.v1 import Help, Label, Message, Title
from cmk.rulesets.v1.form_specs import (
    BooleanChoice,
    DefaultValue,
    DictElement,
    Dictionary,
    Integer,
    List,
    Password,
    Proxy,
    SingleChoice,
    SingleChoiceElement,
    String,
    validators,
)
from cmk.rulesets.v1.rule_specs import (
    NotificationParameters,
    Topic,
)


def _optional_text(title, help_text):
    return DictElement(
        parameter_form=String(title=Title(title), help_text=Help(help_text)),
        required=False,
    )


def _level(title):
    return DictElement(
        parameter_form=SingleChoice(
            title=Title(title),
            elements=[
                SingleChoiceElement(name="high", title=Title("1 (High)")),
                SingleChoiceElement(name="medium", title=Title("2 (Medium)")),
                SingleChoiceElement(name="low", title=Title("3 (Low)")),
            ],
            prefill=DefaultValue("medium"),
        ),
        required=False,
    )


def _name_value_list(title, help_text, value_form):
    return DictElement(
        parameter_form=List(
            title=Title(title),
            help_text=Help(help_text),
            element_template=Dictionary(
                elements={
                    "name": DictElement(
                        parameter_form=String(
                            title=Title("Name"),
                            custom_validate=(
                                validators.MatchRegex(
                                    r"^[A-Za-z0-9!#$%&'*+.^_`|~-]+$",
                                    Message("Only letters, digits and !#$%&'*+.^_`|~- are allowed"),
                                ),
                            ),
                        ),
                        required=True,
                    ),
                    "value": DictElement(parameter_form=value_form, required=True),
                },
            ),
            add_element_label=Label("Add entry"),
        ),
        required=False,
    )


def _parameters_service_now_notify():
    return Dictionary(
        title=Title("ServiceNow"),
        help_text=Help(
            "Creates an incident in ServiceNow with the Table API (table incident) on "
            "PROBLEM notifications and resolves it on RECOVERY. Incidents are matched by "
            "their correlation ID site|host|service."
        ),
        elements={
            "url": DictElement(
                parameter_form=String(
                    title=Title("Instance URL"),
                    help_text=Help("Base URL of the instance, for example https://example.service-now.com"),
                    custom_validate=(validators.LengthInRange(min_value=1),),
                ),
                required=True,
            ),
            "user": DictElement(
                parameter_form=String(
                    title=Title("User"),
                    help_text=Help("User for HTTP basic authentication, needs read and write access to the incident table"),
                    custom_validate=(validators.LengthInRange(min_value=1),),
                ),
                required=True,
            ),
            "password": DictElement(
                parameter_form=Password(title=Title("Password")),
                required=True,
            ),
            "proxy_url": DictElement(
                parameter_form=Proxy(title=Title("HTTP proxy")),
                required=False,
            ),
            "timeout": DictElement(
                parameter_form=Integer(
                    title=Title("Timeout"),
                    help_text=Help("Timeout of every request to ServiceNow in seconds"),
                    unit_symbol="s",
                    prefill=DefaultValue(10),
                    custom_validate=(validators.NumberInRange(min_value=1, max_value=300),),
                ),
                required=False,
            ),
            "headers": _name_value_list(
                "Additional HTTP headers",
                "Headers sent with every request to ServiceNow, for example an API key required by "
                "a gateway in front of the instance. The values are stored like passwords and never "
                "written to the log.",
                Password(title=Title("Value")),
            ),
            "caller": _optional_text("Caller", "Value for caller_id: sys_id or user name of the caller"),
            "assignment_group": _optional_text(
                "Assignment group", "Value for assignment_group: sys_id or name of the group"),
            "category": _optional_text("Category", "Value for category, for example software"),
            "subcategory": _optional_text("Subcategory", "Value for subcategory"),
            "impact": _level("Impact"),
            "urgency": _level("Urgency"),
            "cmdb_ci_from_host": DictElement(
                parameter_form=BooleanChoice(
                    title=Title("Configuration item"),
                    label=Label("Set cmdb_ci to the Checkmk host name"),
                ),
                required=False,
            ),
            "fields": _name_value_list(
                "Additional incident fields",
                "Further fields of the incident table, for example contact_type or a custom u_ field. "
                "They override the fields above.",
                String(title=Title("Value")),
            ),
            "resolve_state": DictElement(
                parameter_form=SingleChoice(
                    title=Title("State on recovery"),
                    elements=[
                        SingleChoiceElement(name="resolved", title=Title("Resolved (6)")),
                        SingleChoiceElement(name="closed", title=Title("Closed (7)")),
                    ],
                    prefill=DefaultValue("resolved"),
                ),
                required=False,
            ),
            "close_code": DictElement(
                parameter_form=String(
                    title=Title("Resolution code"),
                    help_text=Help(
                        "Value for close_code. Must be one of the resolution codes of the instance. "
                        "Older releases use for example 'Solved (Permanently)'."
                    ),
                    prefill=DefaultValue("Solution provided"),
                ),
                required=False,
            ),
            "close_notes": DictElement(
                parameter_form=String(
                    title=Title("Resolution notes"),
                    help_text=Help("Text for close_notes, the Checkmk state and output are added"),
                    prefill=DefaultValue("Recovered in Checkmk"),
                ),
                required=False,
            ),
            "work_notes": DictElement(
                parameter_form=BooleanChoice(
                    title=Title("Work notes for acknowledgements and downtimes"),
                    label=Label("Add a work note with user and comment to the open incident"),
                    help_text=Help(
                        "Adds a work note to the open incident when the problem is acknowledged "
                        "or a downtime starts, ends or is cancelled. Acknowledgements by the "
                        "user ServiceNow or with a comment starting with 'ServiceNow incident' "
                        "count as written back from ServiceNow and get no work note. With write "
                        "back mode Acknowledge, acknowledgements never get a work note."
                    ),
                    prefill=DefaultValue(True),
                ),
                required=True,
            ),
            "write_back": DictElement(
                parameter_form=SingleChoice(
                    title=Title("Write incident number back"),
                    help_text=Help(
                        "Writes the number of a created incident back to Checkmk as "
                        "'ServiceNow incident <number>'. Acknowledge: the host or service problem "
                        "is acknowledged (sticky, persistent, without notification) with author "
                        "ServiceNow, Event Console events are acknowledged with the number as "
                        "comment. In this mode acknowledgements get no work note. Comment: a "
                        "comment with author ServiceNow is added, Event Console events get the "
                        "number as comment and stay open."
                    ),
                    elements=[
                        SingleChoiceElement(name="acknowledge", title=Title("Acknowledge the problem")),
                        SingleChoiceElement(name="comment", title=Title("Add a comment")),
                        SingleChoiceElement(name="off", title=Title("Do not write back")),
                    ],
                    prefill=DefaultValue("acknowledge"),
                ),
                required=True,
            ),
        },
    )


rule_spec_service_now_notify = NotificationParameters(
    title=Title("ServiceNow (Table API)"),
    topic=Topic.NOTIFICATIONS,
    parameter_form=_parameters_service_now_notify,
    name="service_now_notify",
)
