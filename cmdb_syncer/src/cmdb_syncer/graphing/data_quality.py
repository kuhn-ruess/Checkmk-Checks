#!/usr/bin/env python3

"""
Kuhn & Rueß GmbH
Consulting and Development
https://kuhn-ruess.de
"""

from cmk.graphing.v1 import Title
from cmk.graphing.v1.metrics import Color, DecimalNotation, Metric, StrictPrecision, Unit

metric_cmdb_syncer_data_quality_value = Metric(
    name = "cmdb_syncer_data_quality_value",
    title = Title("Data Quality Check value"),
    unit = Unit(DecimalNotation(""), StrictPrecision(0)),
    color = Color.BLUE,
)
