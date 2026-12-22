#!/usr/bin/env python3
"""Measure colors and geometry in a screenshot with Pillow."""

import argparse
from io import BytesIO
from itertools import groupby
import json
import math


def coordinates(count):
    def parse(value):
        try:
            values = tuple(map(int, value.split(",")))
        except ValueError:
            values = ()
        if len(values) != count:
            raise argparse.ArgumentTypeError(f"expected {count} comma-separated integers")
        return values

    return parse


def parse_scale(value):
    try:
        scale = float(value)
    except ValueError:
        scale = 0
    if not math.isfinite(scale) or scale <= 0:
        raise argparse.ArgumentTypeError("scale must be a finite positive number")
    return scale


def parse_args(parser):
    parser.add_argument("image", help="path to a screenshot")
    parser.add_argument(
        "--scale", type=parse_scale, default=1.0, metavar="N",
        help="image pixels per layout unit (default: 1)",
    )
    parser.add_argument(
        "--contrast", type=coordinates(4), action="append", default=[],
        metavar="X1,Y1,X2,Y2", help="sample two pixels and calculate their contrast ratio",
    )
    parser.add_argument(
        "--box", type=coordinates(4), action="append", default=[],
        metavar="X,Y,WIDTH,HEIGHT", help="measure a box and compare it with the previous box",
    )
    parser.add_argument(
        "--row", type=int, action="append", default=[], metavar="Y",
        help="scan a row for runs of identical pixels",
    )
    parser.add_argument(
        "--column", type=int, action="append", default=[], metavar="X",
        help="scan a column for runs of identical pixels",
    )
    return parser.parse_args()


def validate_requests(args, width, height):
    if not math.isfinite(max(width, height) / args.scale):
        raise ValueError("scale is too small for this image")
    for index, (x1, y1, x2, y2) in enumerate(args.contrast, 1):
        if not (0 <= x1 < width and 0 <= x2 < width and 0 <= y1 < height and 0 <= y2 < height):
            raise ValueError(f"--contrast #{index} has a point outside the image")
    for index, (x, y, box_width, box_height) in enumerate(args.box, 1):
        if box_width <= 0 or box_height <= 0:
            raise ValueError(f"--box #{index} requires a positive width and height")
        if not (0 <= x < x + box_width <= width and 0 <= y < y + box_height <= height):
            raise ValueError(f"--box #{index} extends outside the image")
    for axis, requests, limit in (("row", args.row, height), ("column", args.column, width)):
        for index, coordinate in enumerate(requests, 1):
            if not 0 <= coordinate < limit:
                raise ValueError(f"--{axis} #{index} is outside the image")


def srgb_pixels(image):
    # Convert all colors to 8-bit sRGB and retain the original alpha channel.
    profile_data = image.info.get("icc_profile")
    if profile_data is None:
        if image.mode in {"CMYK", "LAB", "HSV", "F", "I"} or image.mode.startswith("I;"):
            raise ValueError("this image mode requires a supported embedded ICC profile")
        color_space = "declared_srgb" if "srgb" in image.info else "assumed_srgb"
        return image.convert("RGBA"), color_space
    try:
        from PIL import ImageCms
    except ImportError:
        raise ValueError("Pillow color management is required for embedded ICC profiles") from None

    try:
        source = ImageCms.getOpenProfile(BytesIO(profile_data))
        source_mode = {"RGB": "RGB", "GRAY": "L", "CMYK": "CMYK", "Lab": "LAB"}[
            source.profile.xcolor_space.strip()
        ]
        alpha = None
        if image.getbands()[-1] in {"A", "a"} or "transparency" in image.info:
            alpha = image.convert("RGBA").getchannel("A")
        colors = ImageCms.profileToProfile(
            image.convert(source_mode),
            source,
            ImageCms.createProfile("sRGB"),
            renderingIntent=ImageCms.Intent.RELATIVE_COLORIMETRIC,
            outputMode="RGB",
        )
        colors.putalpha(255 if alpha is None else alpha)
        return colors, "converted_to_srgb"
    except (ImportError, KeyError, OSError, ValueError, ImageCms.PyCMSError):
        raise ValueError("could not convert the embedded ICC profile to sRGB") from None


def relative_luminance(rgba):
    linear_channels = []
    for channel in rgba[:3]:
        value = channel / 255
        if value <= 0.04045:
            linear_channels.append(value / 12.92)
        else:
            linear_channels.append(((value + 0.055) / 1.055) ** 2.4)
    red, green, blue = linear_channels
    return 0.2126 * red + 0.7152 * green + 0.0722 * blue


def measure_contrast(pixels, request):
    x1, y1, x2, y2 = request
    samples = [
        {"point_px": point, "rgba_srgb": pixels[point]}
        for point in ((x1, y1), (x2, y2))
    ]
    if any(sample["rgba_srgb"][3] != 255 for sample in samples):
        return {"samples": samples, "ratio": None, "reason": "nonopaque_sample"}
    darker, lighter = sorted(relative_luminance(sample["rgba_srgb"]) for sample in samples)
    return {"samples": samples, "ratio": (lighter + 0.05) / (darker + 0.05)}


def with_units(measurements, scale):
    return {
        "image_px": measurements,
        "layout_units": {name: value / scale for name, value in measurements.items()},
    }


def measure_box(index, box, scale):
    x, y, width, height = box
    return {"index": index, **with_units(
        {"x": x, "y": y, "width": width, "height": height}, scale
    )}


def compare_boxes(index, first, second, scale):
    left1, top1, width1, height1 = first
    left2, top2, width2, height2 = second
    right1, bottom1 = left1 + width1, top1 + height1
    right2, bottom2 = left2 + width2, top2 + height2
    gaps = {
        "x": max(left1, left2) - min(right1, right2),
        "y": max(top1, top2) - min(bottom1, bottom2),
    }
    deltas = {
        "left": left2 - left1, "top": top2 - top1,
        "right": right2 - right1, "bottom": bottom2 - bottom1,
    }
    return {
        "from_box": index,
        "to_box": index + 1,
        "signed_gap": with_units(gaps, scale),
        "edge_delta": with_units(deltas, scale),
    }


def scan_line(colors, axis, coordinate, scale):
    if axis == "row":
        line = ((x, coordinate) for x in range(colors.width))
    else:
        line = ((coordinate, y) for y in range(colors.height))
    pixels = colors.load()
    start, runs = 0, []
    for color, matching_points in groupby(line, key=lambda point: pixels[point]):
        length = sum(1 for _ in matching_points)
        end = start + length
        runs.append({"rgba_srgb": color, **with_units(
            {"start": start, "end_exclusive": end, "length": length}, scale
        )})
        start = end
    return {"axis": axis, "coordinate_px": coordinate, "runs": runs}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    args = parse_args(parser)
    try:
        from PIL import Image
    except ImportError:
        parser.error("Pillow is required")

    try:
        with Image.open(args.image) as image:
            width, height = image.size
            validate_requests(args, width, height)
            colors, color_space = srgb_pixels(image)
    except ValueError as error:
        parser.error(str(error))
    except (OSError, Image.DecompressionBombError):
        parser.error("could not open or decode the image")

    pixels = colors.load()
    result = {
        "image": {"width_px": width, "height_px": height, "color_space": color_space},
        "scale": {"image_px_per_layout_unit": args.scale},
        "contrast": [measure_contrast(pixels, request) for request in args.contrast],
        "boxes": [measure_box(i, box, args.scale) for i, box in enumerate(args.box, 1)],
        "box_pairs": [
            compare_boxes(i, first, second, args.scale)
            for i, (first, second) in enumerate(zip(args.box, args.box[1:]), 1)
        ],
        "scans": [
            scan_line(colors, axis, coordinate, args.scale)
            for axis, requests in (("row", args.row), ("column", args.column))
            for coordinate in requests
        ],
    }
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
