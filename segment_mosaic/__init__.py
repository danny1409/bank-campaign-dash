"""Python package for the SegmentMosaic custom Dash component.

The JavaScript bundle (segment_mosaic.min.js) is built from component_src/
with `npm run build`. The Python class in SegmentMosaic.py is generated from
the React propTypes by `dash-generate-components`.
"""
import json
import os as _os

from ._imports_ import *  # noqa: F401,F403
from ._imports_ import __all__

_basepath = _os.path.dirname(__file__)
with open(_os.path.join(_basepath, "package.json")) as _f:
    package = json.load(_f)

package_name = package["name"].replace(" ", "_").replace("-", "_")
__version__ = package["version"]

_js_dist = [
    {
        "relative_package_path": "segment_mosaic.min.js",
        "namespace": package_name,
    }
]
_css_dist = []

for _component in __all__:
    setattr(locals()[_component], "_js_dist", _js_dist)
    setattr(locals()[_component], "_css_dist", _css_dist)
