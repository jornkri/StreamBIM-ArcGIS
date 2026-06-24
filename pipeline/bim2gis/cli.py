import argparse
import math
import sys

from .georef import MapConversion

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="bim2gis",
                                description="IFC -> georeferert feature layer (ArcGIS Online)")
    p.add_argument("ifc", help="Sti til IFC-fil")
    p.add_argument("--crs", type=int, default=25833, help="EPSG-kode (default 25833)")
    p.add_argument("--dump-geojson", default=None, metavar="PATH",
                   help="Skriv GeoJSON for QA før publisering")
    p.add_argument("--guids", default=None, metavar="PATH",
                   help="Skriv utvalg av GUID-er for StreamBIM-verifisering")
    p.add_argument("--publish", action="store_true", help="Publiser til ArcGIS Online")
    p.add_argument("--title", default=None, help="Tittel på feature layer ved publisering")
    p.add_argument("--profile", default=None, help="ArcGIS-profilnavn for autentisering")
    # Manuell georeferering (fallback når IFC mangler IfcMapConversion)
    p.add_argument("--e0", type=float, default=None, help="Eastings-offset")
    p.add_argument("--n0", type=float, default=None, help="Northings-offset")
    p.add_argument("--rotation", type=float, default=0.0, help="Rotasjon i grader")
    p.add_argument("--h0", type=float, default=0.0, help="Høyde-offset (NN2000)")
    p.add_argument("--scale", type=float, default=1.0, help="Skala")
    return p

def manual_mc_from_args(args) -> MapConversion | None:
    if args.e0 is None or args.n0 is None:
        return None
    theta = math.radians(args.rotation)
    return MapConversion(
        eastings=args.e0, northings=args.n0, orthogonal_height=args.h0,
        x_axis_abscissa=math.cos(theta), x_axis_ordinate=math.sin(theta),
        scale=args.scale, epsg=args.crs,
    )

def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    from .ifc_source import extract_features
    from . import assemble

    gdf = extract_features(args.ifc, manual_mc=manual_mc_from_args(args))
    print(f"Trakk ut {len(gdf)} features fra {args.ifc}")

    if args.dump_geojson:
        assemble.dump_geojson(gdf, args.dump_geojson)
        print(f"Skrev GeoJSON: {args.dump_geojson}")
    if args.guids:
        assemble.write_guids(gdf, args.guids)
        print(f"Skrev GUID-utvalg: {args.guids}")
    if args.publish:
        from . import publish
        title = args.title or f"BIM {args.ifc}"
        gis = publish.connect(args.profile)
        result = publish.publish_layer(gdf, title=title, gis=gis)
        print(f"Publisert: {result['item_id']} -> {result['url']}")
    return 0

if __name__ == "__main__":
    sys.exit(main())
