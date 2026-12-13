# AUTO GENERATED FILE - DO NOT EDIT

import typing  # noqa: F401
from typing_extensions import TypedDict, NotRequired, Literal # noqa: F401
from dash.development.base_component import Component, _explicitize_args
try:
    from dash.types import NumberType  # noqa: F401
except ImportError:
    # Backwards compatibility for dash<=4.1.0
    if typing.TYPE_CHECKING:
        raise
    NumberType = typing.Union[  # noqa: F401
        typing.SupportsFloat, typing.SupportsInt, typing.SupportsComplex
    ]

ComponentSingleType = typing.Union[str, int, float, Component, None]
ComponentType = typing.Union[
    ComponentSingleType,
    typing.Sequence[ComponentSingleType],
]


class SegmentMosaic(Component):
    """A SegmentMosaic component.
SegmentMosaic is a variable-width (Marimekko-style) bar chart drawn with D3.

Each column is one category of a segmenting attribute.
 - Column WIDTH  = share of all contacted clients in that segment (volume).
 - Column HEIGHT = conversion rate of the segment (positive outcomes / contacts).
 - Column AREA   = width x height, i.e. proportional to the number of
                   conversions the segment produced.
A dashed line marks the overall conversion rate; columns above it are
coloured with the accent hue, columns below it in neutral grey.

Clicking a column selects that segment (clicking it again clears it) and
writes the category to the `selected` prop so Dash callbacks can filter
other charts.

Keyword arguments:

- id (string; optional):
    The ID used to identify this component in Dash callbacks.

- attributeLabel (string; default 'segment'):
    Name of the segmenting attribute, shown in the axis title.

- data (list of dicts; optional):
    One record per category: {category, n, positives}. n = number of
    rows in the category, positives = rows with the positive outcome.

    `data` is a list of dicts with keys:

    - category (string | number; optional)

    - n (number; optional)

    - positives (number; optional)

- height (number; default 380):
    Height of the chart in pixels.

- outcomeLabel (string; default 'Subscription'):
    Name of the positive outcome, shown in the axis title and tooltip.

- selected (string | number; optional):
    The currently selected category (set by clicking a column), or
    None."""
    _children_props: typing.List[str] = []
    _base_nodes = ['children']
    _namespace = 'segment_mosaic'
    _type = 'SegmentMosaic'
    Data = TypedDict(
        "Data",
            {
            "category": NotRequired[typing.Union[str, NumberType]],
            "n": NotRequired[NumberType],
            "positives": NotRequired[NumberType]
        }
    )


    def __init__(
        self,
        id: typing.Optional[typing.Union[str, dict]] = None,
        data: typing.Optional[typing.Sequence["Data"]] = None,
        selected: typing.Optional[typing.Union[str, NumberType]] = None,
        height: typing.Optional[NumberType] = None,
        attributeLabel: typing.Optional[str] = None,
        outcomeLabel: typing.Optional[str] = None,
        **kwargs
    ):
        self._prop_names = ['id', 'attributeLabel', 'data', 'height', 'outcomeLabel', 'selected']
        self._valid_wildcard_attributes =            []
        self.available_properties = ['id', 'attributeLabel', 'data', 'height', 'outcomeLabel', 'selected']
        self.available_wildcard_properties =            []
        _explicit_args = kwargs.pop('_explicit_args')
        _locals = locals()
        _locals.update(kwargs)  # For wildcard attrs and excess named props
        args = {k: _locals[k] for k in _explicit_args}

        super(SegmentMosaic, self).__init__(**args)

setattr(SegmentMosaic, "__init__", _explicitize_args(SegmentMosaic.__init__))
