#!/usr/bin/env python3
"""Service group painters and view that count problems without acknowledged services"""

from collections.abc import Sequence

from cmk.ccc.user import UserId
from cmk.gui import sites
from cmk.gui.hooks import request_memoize
from cmk.gui.i18n import _, _l
from cmk.gui.logged_in import LoggedInUser
from cmk.gui.painter.v0.base import Cell, Painter
from cmk.gui.painter.v0.registry import painter_registry
from cmk.gui.type_defs import ColumnName, ColumnSpec, DynamicIconName, Row, VisualLinkSpec
from cmk.gui.view_utils import CellSpec
from cmk.gui.views.store import multisite_builtin_views

_STATES = {1: "WARN", 2: "CRIT", 3: "UNKNOWN"}
_SHORT = {1: "W", 2: "C", 3: "U"}


@request_memoize()
def _unacknowledged_counts() -> dict[tuple[str, int], int]:
    """Return {(service group, state): count} of not acknowledged problems over all sites."""
    query = (
        "GET servicesbygroup\n"
        "Columns: servicegroup_name state\n"
        "Filter: state > 0\n"
        "Filter: acknowledged = 0\n"
        "Stats: state >= 0\n"
    )
    counts: dict[tuple[str, int], int] = {}
    for group, state, count in sites.live().query(query):
        counts[(group, state)] = counts.get((group, state), 0) + count
    return counts


def _make_painter(state: int) -> type[Painter]:
    """Build the painter class for one service state."""

    class _Painter(Painter):
        @property
        def ident(self) -> str:
            return f"sg_num_services_{_STATES[state].lower()}_unack"

        def title(self, cell: Cell) -> str:
            return _("Number of not acknowledged services in state %s (service group)") % _STATES[state]

        def short_title(self, cell: Cell) -> str:
            return _SHORT[state]

        @property
        def columns(self) -> Sequence[ColumnName]:
            return ["servicegroup_name"]

        def render(self, row: Row, cell: Cell, user: LoggedInUser) -> CellSpec:
            count = _unacknowledged_counts().get((row["servicegroup_name"], state), 0)
            if count > 0:
                return f"count svcstate state{state}", str(count)
            return "count svcstate", "0"

    _Painter.__name__ = f"PainterSgNumServices{_STATES[state].capitalize()}Unack"
    return _Painter


for _state in _STATES:
    painter_registry.register(_make_painter(_state))

multisite_builtin_views["svcgroups_unack"] = {
    "browser_reload": 30,
    "column_headers": "pergroup",
    "datasource": "merged_servicegroups",
    "description": _l("Service groups with problem counts that leave out acknowledged services"),
    "group_painters": [],
    "hidden": False,
    "hidebutton": False,
    "layout": "boxed",
    "mustsearch": False,
    "name": "svcgroups_unack",
    "num_columns": 3,
    "owner": UserId.builtin(),
    "painters": [
        ColumnSpec(name="sg_name", link_spec=VisualLinkSpec(type_name="views", name="servicegroup")),
        ColumnSpec(name="sg_alias"),
        ColumnSpec(name="sg_num_services_ok"),
        ColumnSpec(name="sg_num_services_warn_unack"),
        ColumnSpec(name="sg_num_services_crit_unack"),
        ColumnSpec(name="sg_num_services_unknown_unack"),
        ColumnSpec(name="sg_num_services_pending"),
    ],
    "public": True,
    "sorters": [],
    "title": _l("Service groups (not acknowledged)"),
    "topic": "overview",
    "icon": DynamicIconName("servicegroups"),
    "sort_index": 71,
    "user_sortable": True,
    "single_infos": [],
    "context": {"servicegroupnameregex": {}},
    "link_from": {},
    "add_context_to_title": True,
    "is_show_more": False,
    "packaged": False,
    "main_menu_search_terms": [],
}
