import math
import pytest
from bim2gis.cli import build_parser, manual_mc_from_args

def test_parser_defaults():
    args = build_parser().parse_args(["model.ifc"])
    assert args.ifc == "model.ifc"
    assert args.crs == 25833
    assert args.publish is False
    assert args.dump_geojson is None

def test_manual_mc_none_without_e0():
    args = build_parser().parse_args(["model.ifc"])
    assert manual_mc_from_args(args) is None

def test_manual_mc_converts_rotation_degrees():
    args = build_parser().parse_args(
        ["model.ifc", "--e0", "600000", "--n0", "6700000", "--rotation", "90"]
    )
    mc = manual_mc_from_args(args)
    assert mc.eastings == 600000.0
    assert math.isclose(mc.x_axis_abscissa, 0.0, abs_tol=1e-9)
    assert math.isclose(mc.x_axis_ordinate, 1.0, abs_tol=1e-9)
    assert mc.epsg == 25833
