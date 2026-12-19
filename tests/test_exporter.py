from __future__ import annotations

import importlib.util
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import tokenize
import unittest
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = next(path for path in ROOT.glob("*.py") if path.is_file())
SPEC = importlib.util.spec_from_file_location(
    "gif_frame_array_exporter_for_tests", SCRIPT
)
exporter = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = exporter
assert SPEC.loader is not None
SPEC.loader.exec_module(exporter)


def make_rgba(size: tuple[int, int], boxes: list[tuple[tuple[int, int, int, int], tuple[int, int, int, int]]]) -> Image.Image:
    frame = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(frame)
    for box, color in boxes:
        draw.rectangle(box, fill=color)
    return frame


def save_transparent_gif(
    path: Path,
    frames: list[Image.Image],
    durations: list[int],
    loop: int = 0,
    disposal: int | list[int] = 2,
    optimize: bool = False,
) -> None:
    frames[0].save(
        path,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        disposal=disposal,
        loop=loop,
        transparency=0,
        optimize=optimize,
    )


def duplicate_first_gif_frame(path: Path) -> None:
    raw = path.read_bytes()
    marker = b"\x21\xf9\x04"
    positions: list[int] = []
    start = 0
    while True:
        position = raw.find(marker, start)
        if position < 0:
            break
        positions.append(position)
        start = position + 1
    if len(positions) != 2 or not raw.endswith(b"\x3b"):
        raise AssertionError("Expected a two-frame GIF with a trailer.")
    first_block = raw[positions[0] : positions[1]]
    path.write_bytes(
        raw[: positions[0]] + first_block + first_block + raw[positions[1] :]
    )


def read_composited(path: Path) -> tuple[list[Image.Image], list[int], int]:
    frames: list[Image.Image] = []
    durations: list[int] = []
    with Image.open(path) as image:
        loop = int(image.info.get("loop", 0) or 0)
        for index in range(image.n_frames):
            image.seek(index)
            frames.append(image.convert("RGBA").copy())
            durations.append(int(image.info.get("duration", 0) or 0))
    return frames, durations, loop


def read_manifest(result: exporter.ExportResult) -> dict:
    path = result.destination / f"{result.source.stem}_frames.json"
    return json.loads(path.read_text(encoding="utf-8"))


def walk_transparent_frames() -> list[Image.Image]:
    return [
        make_rgba((20, 16), [((4, 3, 9, 8), (220, 40, 80, 255))]),
        make_rgba((20, 16), [((5, 3, 10, 8), (220, 60, 80, 255))]),
        make_rgba((20, 16), [((6, 3, 11, 8), (220, 80, 80, 255))]),
    ]


class ExporterTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = Path(tempfile.mkdtemp(prefix="gif-exporter-test-"))
        self.addCleanup(shutil.rmtree, self.temp, True)

    def test_transparent_frame_array_and_optimized_gif(self) -> None:
        source = self.temp / "walk.gif"
        frames = walk_transparent_frames()
        durations = [70, 110, 90]
        save_transparent_gif(source, frames, durations, loop=3)
        source_frames, _, _ = read_composited(source)
        result = exporter.export_gif(
            source,
            self.temp / "out",
            exporter.ExportOptions("png", True, False),
        )
        self.assertEqual(result.status, "success")
        self.assertEqual(result.optimization_status, "cropped")
        self.assertEqual((result.width, result.height), (8, 6))
        self.assertEqual(result.frame_count, 3)
        self.assertEqual(result.saved_percent, 85.0)
        self.assertEqual(result.destination.name, "walk_frames")
        self.assertIsNotNone(result.optimized_gif)
        self.assertEqual(result.frame_source, "source_gif")
        manifest = read_manifest(result)
        self.assertEqual(manifest["schema"], "gif-frame-array/v1")
        self.assertEqual(manifest["generator"]["author"], "Datanya")
        self.assertEqual(manifest["generator"]["name"], "GIF Frame Array Exporter")
        self.assertEqual(manifest["source"]["frame_count"], 3)
        self.assertEqual(manifest["source"]["duration_ms"], 270)
        self.assertTrue(manifest["source"]["has_transparency"])
        self.assertFalse(manifest["source"]["all_transparent"])
        self.assertEqual(manifest["export"], {
            "format": "png",
            "width": 8,
            "height": 6,
            "frame_count": 3,
            "pipeline": "direct",
            "frame_source": "source_gif",
        })
        optimization = manifest["optimization"]
        self.assertTrue(optimization["requested"])
        self.assertTrue(optimization["applied"])
        self.assertEqual(optimization["status"], "cropped")
        self.assertEqual(optimization["reason"], "transparent_padding_removed")
        self.assertEqual(optimization["detected_bbox"], [4, 3, 12, 9])
        self.assertEqual(optimization["output_bbox"], [4, 3, 12, 9])
        self.assertEqual(optimization["saved_pixels_per_frame"], 272)
        self.assertEqual(optimization["optimized_gif"], "walk_optimized.gif")
        self.assertEqual(optimization["optimized_gif_frame_count"], 3)
        self.assertFalse(optimization["optimized_gif_frames_merged"])
        self.assertEqual(optimization["optimized_gif_duration_ms"], 270)
        self.assertEqual(
            optimization["optimized_gif_bytes"],
            result.optimized_gif.stat().st_size,
        )
        expected_files = {
            "walk_frame_0001.png",
            "walk_frame_0002.png",
            "walk_frame_0003.png",
            "walk_frames.json",
            "walk_optimized.gif",
        }
        self.assertEqual(
            {path.name for path in result.destination.iterdir()},
            expected_files,
        )
        self.assertEqual(len(manifest["frames"]), 3)
        bbox = (4, 3, 12, 9)
        for index, entry in enumerate(manifest["frames"]):
            self.assertEqual(entry["index"], index + 1)
            self.assertEqual(
                entry["file"], f"walk_frame_{index + 1:04d}.png"
            )
            self.assertEqual(entry["duration_ms"], durations[index])
            self.assertEqual((entry["width"], entry["height"]), (8, 6))
            self.assertEqual(entry["source_disposal"], 2)
            with Image.open(result.destination / entry["file"]) as exported:
                self.assertEqual(exported.mode, "RGBA")
                self.assertEqual(exported.size, (8, 6))
                expected = source_frames[index].crop(bbox)
                self.assertEqual(
                    exported.convert("RGBA").tobytes(), expected.tobytes()
                )
        with Image.open(result.optimized_gif) as optimized:
            self.assertEqual(optimized.size, (8, 6))
            self.assertEqual(optimized.n_frames, 3)
            self.assertEqual(optimized.info.get("loop"), 3)
            for index in range(optimized.n_frames):
                optimized.seek(index)
                self.assertEqual(optimized.info.get("duration"), durations[index])
                self.assertEqual(getattr(optimized, "disposal_method", None), 2)
                actual = optimized.convert("RGBA")
                expected = source_frames[index].crop(bbox)
                self.assertEqual(
                    actual.getchannel("A").tobytes(),
                    expected.getchannel("A").tobytes(),
                )
                actual_data = actual.tobytes()
                expected_data = expected.tobytes()
                for offset in range(0, len(actual_data), 4):
                    actual_pixel = actual_data[offset : offset + 4]
                    expected_pixel = expected_data[offset : offset + 4]
                    if expected_pixel[3] == 255:
                        difference = max(
                            abs(actual_pixel[channel] - expected_pixel[channel])
                            for channel in range(3)
                        )
                        self.assertLessEqual(difference, 4)

    def test_optimization_is_optional(self) -> None:
        source = self.temp / "walk.gif"
        save_transparent_gif(
            source, walk_transparent_frames(), [70, 110, 90], loop=3
        )
        source_frames, _, _ = read_composited(source)
        result = exporter.export_gif(
            source,
            self.temp / "out",
            exporter.ExportOptions("png", False, False),
        )
        self.assertEqual(result.status, "success")
        self.assertEqual(result.optimization_status, "disabled")
        self.assertEqual((result.width, result.height), (20, 16))
        self.assertEqual(result.saved_percent, 0.0)
        self.assertIsNone(result.optimized_gif)
        manifest = read_manifest(result)
        optimization = manifest["optimization"]
        self.assertFalse(optimization["requested"])
        self.assertFalse(optimization["applied"])
        self.assertEqual(optimization["status"], "disabled")
        self.assertEqual(optimization["reason"], "option_disabled")
        self.assertEqual(optimization["detected_bbox"], [4, 3, 12, 9])
        self.assertIsNone(optimization["output_bbox"])
        self.assertIsNone(optimization["optimized_gif"])
        self.assertIsNone(optimization["optimized_gif_frame_count"])
        names = {path.name for path in result.destination.iterdir()}
        self.assertNotIn("walk_optimized.gif", names)
        for entry, expected in zip(manifest["frames"], source_frames):
            with Image.open(result.destination / entry["file"]) as exported:
                self.assertEqual(exported.size, (20, 16))
                self.assertEqual(
                    exported.convert("RGBA").tobytes(), expected.tobytes()
                )

    def test_opaque_gif_is_not_cropped(self) -> None:
        source = self.temp / "opaque.gif"
        frames = []
        for index in range(2):
            frame = Image.new("RGB", (12, 10), (20 + index * 60, 80, 140))
            ImageDraw.Draw(frame).rectangle(
                (2, 2, 5, 5), fill=(250, 240, 30)
            )
            frames.append(frame)
        frames[0].save(
            source,
            format="GIF",
            save_all=True,
            append_images=frames[1:],
            duration=[40, 50],
            loop=0,
            optimize=False,
        )
        result = exporter.export_gif(
            source,
            self.temp / "out",
            exporter.ExportOptions("png", True, False),
        )
        self.assertEqual(result.status, "success")
        self.assertEqual(result.optimization_status, "not_applicable")
        self.assertEqual((result.width, result.height), (12, 10))
        self.assertEqual(result.saved_percent, 0.0)
        self.assertIsNone(result.optimized_gif)
        manifest = read_manifest(result)
        self.assertFalse(manifest["source"]["has_transparency"])
        self.assertFalse(manifest["source"]["all_transparent"])
        optimization = manifest["optimization"]
        self.assertTrue(optimization["requested"])
        self.assertFalse(optimization["applied"])
        self.assertEqual(optimization["status"], "not_applicable")
        self.assertEqual(optimization["reason"], "no_transparent_pixels")
        self.assertEqual(optimization["detected_bbox"], [0, 0, 12, 10])
        self.assertIsNone(optimization["output_bbox"])
        self.assertIsNone(optimization["optimized_gif"])
        self.assertFalse((result.destination / "opaque_optimized.gif").exists())

    def test_all_transparent_gif_skips_optimization(self) -> None:
        source = self.temp / "blank.gif"
        blank = Image.new("RGBA", (10, 8), (0, 0, 0, 0))
        save_transparent_gif(source, [blank], [120], loop=0)
        result = exporter.export_gif(
            source,
            self.temp / "out",
            exporter.ExportOptions("png", True, False),
        )
        self.assertEqual(result.status, "success")
        self.assertEqual(result.optimization_status, "skipped")
        self.assertEqual((result.width, result.height), (10, 8))
        self.assertIsNone(result.optimized_gif)
        manifest = read_manifest(result)
        self.assertTrue(manifest["source"]["has_transparency"])
        self.assertTrue(manifest["source"]["all_transparent"])
        optimization = manifest["optimization"]
        self.assertFalse(optimization["applied"])
        self.assertEqual(optimization["status"], "skipped")
        self.assertEqual(optimization["reason"], "all_frames_transparent")
        self.assertIsNone(optimization["detected_bbox"])
        self.assertIsNone(optimization["output_bbox"])
        self.assertIsNone(optimization["optimized_gif"])
        names = {path.name for path in result.destination.iterdir()}
        self.assertEqual(names, {"blank_frame_0001.png", "blank_frames.json"})
        with Image.open(result.destination / "blank_frame_0001.png") as exported:
            self.assertEqual(exported.mode, "RGBA")
            self.assertEqual(exported.getchannel("A").getextrema(), (0, 0))

    def test_transparent_gif_with_full_extent_keeps_canvas(self) -> None:
        source = self.temp / "wide.gif"
        frames = [
            make_rgba((12, 10), [((0, 0, 3, 2), (240, 30, 40, 255))]),
            make_rgba((12, 10), [((8, 7, 11, 9), (30, 60, 240, 255))]),
        ]
        save_transparent_gif(source, frames, [60, 90], loop=0)
        source_frames, _, _ = read_composited(source)
        result = exporter.export_gif(
            source,
            self.temp / "out",
            exporter.ExportOptions("png", True, False),
        )
        self.assertEqual(result.status, "success")
        self.assertEqual(result.optimization_status, "canvas_unchanged")
        self.assertEqual((result.width, result.height), (12, 10))
        self.assertEqual(result.saved_percent, 0.0)
        self.assertIsNotNone(result.optimized_gif)
        manifest = read_manifest(result)
        optimization = manifest["optimization"]
        self.assertTrue(optimization["applied"])
        self.assertEqual(optimization["status"], "canvas_unchanged")
        self.assertEqual(optimization["reason"], "no_canvas_margin_to_remove")
        self.assertEqual(optimization["detected_bbox"], [0, 0, 12, 10])
        self.assertEqual(optimization["output_bbox"], [0, 0, 12, 10])
        self.assertEqual(optimization["saved_pixels_per_frame"], 0)
        self.assertEqual(optimization["optimized_gif_frame_count"], 2)
        with Image.open(result.optimized_gif) as optimized:
            self.assertEqual(optimized.size, (12, 10))
            self.assertEqual(optimized.n_frames, 2)
            for index in range(2):
                optimized.seek(index)
                self.assertEqual(
                    optimized.convert("RGBA").getchannel("A").tobytes(),
                    source_frames[index].getchannel("A").tobytes(),
                )

    def test_partial_frames_are_composited_before_cropping(self) -> None:
        source = self.temp / "partial.gif"
        frames = [
            make_rgba((16, 12), [((2, 2, 4, 4), (230, 30, 40, 255))]),
            make_rgba((16, 12), [((8, 3, 10, 5), (30, 80, 230, 255))]),
        ]
        save_transparent_gif(
            source,
            frames,
            [80, 120],
            loop=2,
            disposal=[1, 1],
            optimize=True,
        )
        source_frames, _, _ = read_composited(source)
        self.assertEqual(
            source_frames[1].getchannel("A").getbbox(), (2, 2, 11, 6)
        )
        plain = exporter.export_gif(
            source,
            self.temp / "plain",
            exporter.ExportOptions("png", False, False),
        )
        plain_manifest = read_manifest(plain)
        for entry, expected in zip(plain_manifest["frames"], source_frames):
            with Image.open(plain.destination / entry["file"]) as exported:
                self.assertEqual(
                    exported.convert("RGBA").tobytes(), expected.tobytes()
                )
        optimized_result = exporter.export_gif(
            source,
            self.temp / "optimized",
            exporter.ExportOptions("png", True, False),
        )
        self.assertEqual(optimized_result.optimization_status, "cropped")
        self.assertEqual((optimized_result.width, optimized_result.height), (9, 4))
        manifest = read_manifest(optimized_result)
        self.assertEqual(manifest["optimization"]["detected_bbox"], [2, 2, 11, 6])
        second_path = optimized_result.destination / manifest["frames"][1]["file"]
        with Image.open(second_path) as second_frame:
            second = second_frame.convert("RGBA")
            self.assertEqual(second.getpixel((1, 1)), (230, 30, 40, 255))
            self.assertEqual(second.getpixel((7, 2)), (30, 80, 230, 255))
            self.assertEqual(second.getpixel((0, 3))[3], 0)
        with Image.open(optimized_result.optimized_gif) as optimized:
            self.assertEqual(optimized.n_frames, 2)
            self.assertEqual(optimized.info.get("loop"), 2)
            for index in range(2):
                optimized.seek(index)
                self.assertEqual(optimized.info.get("duration"), [80, 120][index])
                self.assertEqual(
                    optimized.convert("RGBA").getchannel("A").tobytes(),
                    source_frames[index].crop((2, 2, 11, 6)).getchannel("A").tobytes(),
                )

    def test_static_transparent_gif_and_identical_gif_frames(self) -> None:
        source = self.temp / "static.gif"
        static = make_rgba((12, 10), [((3, 2, 7, 6), (200, 30, 50, 255))])
        save_transparent_gif(source, [static], [0], loop=0)
        result = exporter.export_gif(
            source,
            self.temp / "out",
            exporter.ExportOptions("png", True, False),
        )
        self.assertEqual(result.status, "success")
        self.assertEqual(result.optimization_status, "cropped")
        self.assertEqual((result.width, result.height), (5, 5))
        self.assertEqual(result.frame_count, 1)
        self.assertIsNotNone(result.optimized_gif)
        with Image.open(result.optimized_gif) as optimized:
            self.assertEqual(optimized.n_frames, 1)
            self.assertEqual(optimized.size, (5, 5))
            rendered = optimized.convert("RGBA")
            self.assertEqual(rendered.getpixel((0, 0))[3], 255)
            self.assertEqual(rendered.getchannel("A").getextrema(), (255, 255))
        identical_frame = exporter._to_gif_frame(static.crop((3, 2, 8, 7)))
        identical_path = self.temp / "identical.gif"
        exporter._save_optimized_gif(
            [identical_frame, identical_frame.copy(), identical_frame.copy()],
            identical_path,
            [70, 80, 90],
            0,
        )
        with Image.open(identical_path) as optimized:
            self.assertEqual(optimized.n_frames, 1)
            self.assertEqual(optimized.info.get("duration"), 240)
            self.assertEqual(optimized.size, (5, 5))

    def test_optimize_first_exports_optimized_gif_frames(self) -> None:
        source = self.temp / "walk.gif"
        durations = [70, 110, 90]
        save_transparent_gif(
            source, walk_transparent_frames(), durations, loop=3
        )
        result = exporter.export_gif(
            source,
            self.temp / "out",
            exporter.ExportOptions("png", False, False, True),
        )
        self.assertEqual(result.status, "success")
        self.assertEqual(result.frame_source, "optimized_gif")
        self.assertEqual(result.optimization_status, "cropped")
        self.assertEqual(result.frame_count, 3)
        self.assertEqual((result.width, result.height), (8, 6))
        manifest = read_manifest(result)
        self.assertEqual(
            manifest["export"],
            {
                "format": "png",
                "width": 8,
                "height": 6,
                "frame_count": 3,
                "pipeline": "optimize_first",
                "frame_source": "optimized_gif",
            },
        )
        optimization = manifest["optimization"]
        self.assertTrue(optimization["requested"])
        self.assertTrue(optimization["applied"])
        self.assertEqual(optimization["optimized_gif_frame_count"], 3)
        self.assertFalse(optimization["optimized_gif_frames_merged"])
        self.assertEqual(optimization["optimized_gif_duration_ms"], 270)
        self.assertEqual(
            {path.name for path in result.destination.iterdir()},
            {
                "walk_frame_0001.png",
                "walk_frame_0002.png",
                "walk_frame_0003.png",
                "walk_frames.json",
                "walk_optimized.gif",
            },
        )
        with Image.open(result.optimized_gif) as optimized:
            self.assertEqual(optimized.info.get("loop"), 3)
            self.assertEqual(optimized.n_frames, len(manifest["frames"]))
            for index, entry in enumerate(manifest["frames"]):
                optimized.seek(index)
                expected = optimized.convert("RGBA")
                with Image.open(result.destination / entry["file"]) as exported:
                    self.assertEqual(
                        exported.convert("RGBA").tobytes(), expected.tobytes()
                    )
                self.assertEqual(
                    entry["duration_ms"], optimized.info.get("duration")
                )
                self.assertEqual(entry["source_disposal"], 2)
                self.assertEqual(entry["index"], index + 1)
                self.assertEqual((entry["width"], entry["height"]), (8, 6))
            self.assertEqual(
                sum(entry["duration_ms"] for entry in manifest["frames"]),
                optimization["optimized_gif_duration_ms"],
            )

    def test_optimize_first_merges_identical_frames_before_frame_export(self) -> None:
        source = self.temp / "duplicate.gif"
        frames = [
            make_rgba((20, 16), [((3, 3, 8, 8), (230, 50, 60, 255))]),
            make_rgba((20, 16), [((9, 6, 14, 11), (50, 80, 230, 255))]),
        ]
        save_transparent_gif(source, frames, [70, 90], loop=1)
        duplicate_first_gif_frame(source)
        input_frames, input_durations, _ = read_composited(source)
        self.assertEqual(len(input_frames), 3)
        self.assertEqual(input_durations, [70, 70, 90])
        direct = exporter.export_gif(
            source,
            self.temp / "direct",
            exporter.ExportOptions("png", True, False),
        )
        self.assertEqual(direct.frame_count, 3)
        self.assertEqual(direct.frame_source, "source_gif")
        direct_manifest = read_manifest(direct)
        self.assertEqual(direct_manifest["export"]["frame_count"], 3)
        self.assertEqual(direct_manifest["export"]["frame_source"], "source_gif")
        self.assertTrue(
            direct_manifest["optimization"]["optimized_gif_frames_merged"]
        )
        self.assertEqual(
            direct_manifest["optimization"]["optimized_gif_frame_count"], 2
        )
        result = exporter.export_gif(
            source,
            self.temp / "optimized",
            exporter.ExportOptions("png", False, False, True),
        )
        self.assertEqual(result.status, "success")
        self.assertEqual(result.frame_source, "optimized_gif")
        self.assertEqual(result.optimization_status, "cropped")
        self.assertEqual(result.frame_count, 2)
        self.assertEqual((result.width, result.height), (12, 9))
        manifest = read_manifest(result)
        self.assertEqual(manifest["source"]["frame_count"], 3)
        self.assertEqual(
            manifest["export"],
            {
                "format": "png",
                "width": 12,
                "height": 9,
                "frame_count": 2,
                "pipeline": "optimize_first",
                "frame_source": "optimized_gif",
            },
        )
        optimization = manifest["optimization"]
        self.assertTrue(optimization["applied"])
        self.assertTrue(optimization["optimized_gif_frames_merged"])
        self.assertEqual(optimization["optimized_gif_frame_count"], 2)
        self.assertEqual(optimization["optimized_gif_duration_ms"], 230)
        self.assertEqual(len(manifest["frames"]), 2)
        self.assertEqual(
            [entry["duration_ms"] for entry in manifest["frames"]],
            [140, 90],
        )
        self.assertEqual(
            [entry["source_disposal"] for entry in manifest["frames"]],
            [2, 2],
        )
        self.assertEqual(
            {path.name for path in result.destination.iterdir()},
            {
                "duplicate_frame_0001.png",
                "duplicate_frame_0002.png",
                "duplicate_frames.json",
                "duplicate_optimized.gif",
            },
        )
        with Image.open(result.optimized_gif) as optimized:
            self.assertEqual(optimized.n_frames, 2)
            self.assertEqual(optimized.info.get("loop"), 1)
            for index, entry in enumerate(manifest["frames"]):
                optimized.seek(index)
                expected = optimized.convert("RGBA")
                with Image.open(result.destination / entry["file"]) as exported:
                    self.assertEqual(
                        exported.convert("RGBA").tobytes(), expected.tobytes()
                    )

    def test_optimize_first_falls_back_when_optimization_cannot_apply(self) -> None:
        opaque = self.temp / "opaque.gif"
        opaque_frames = [
            Image.new("RGB", (10, 8), (30, 90, 150)),
            Image.new("RGB", (10, 8), (90, 150, 30)),
        ]
        opaque_frames[0].save(
            opaque,
            format="GIF",
            save_all=True,
            append_images=opaque_frames[1:],
            duration=[50, 60],
            loop=0,
        )
        opaque_result = exporter.export_gif(
            opaque,
            self.temp / "opaque_out",
            exporter.ExportOptions("png", False, False, True),
        )
        self.assertEqual(opaque_result.status, "success")
        self.assertEqual(opaque_result.optimization_status, "not_applicable")
        self.assertEqual(opaque_result.frame_source, "source_gif")
        self.assertEqual(opaque_result.frame_count, 2)
        self.assertIsNone(opaque_result.optimized_gif)
        opaque_manifest = read_manifest(opaque_result)
        self.assertEqual(opaque_manifest["export"]["pipeline"], "optimize_first")
        self.assertEqual(opaque_manifest["export"]["frame_source"], "source_gif")
        self.assertTrue(opaque_manifest["optimization"]["requested"])
        self.assertFalse(opaque_manifest["optimization"]["applied"])
        self.assertIsNone(opaque_manifest["optimization"]["optimized_gif"])
        blank = self.temp / "blank.gif"
        save_transparent_gif(
            blank, [Image.new("RGBA", (10, 8), (0, 0, 0, 0))], [120]
        )
        blank_result = exporter.export_gif(
            blank,
            self.temp / "blank_out",
            exporter.ExportOptions("png", False, False, True),
        )
        self.assertEqual(blank_result.status, "success")
        self.assertEqual(blank_result.optimization_status, "skipped")
        self.assertEqual(blank_result.frame_source, "source_gif")
        self.assertIsNone(blank_result.optimized_gif)
        blank_manifest = read_manifest(blank_result)
        self.assertEqual(blank_manifest["export"]["pipeline"], "optimize_first")
        self.assertEqual(blank_manifest["export"]["frame_source"], "source_gif")
        self.assertTrue(blank_manifest["optimization"]["requested"])
        self.assertFalse(blank_manifest["optimization"]["applied"])
        self.assertFalse((blank_result.destination / "blank_optimized.gif").exists())

    def test_batch_collisions_and_overwrite(self) -> None:
        first_dir = self.temp / "first"
        second_dir = self.temp / "second"
        first_dir.mkdir()
        second_dir.mkdir()
        first = first_dir / "dup.gif"
        second = second_dir / "dup.gif"
        save_transparent_gif(
            first,
            [make_rgba((8, 8), [((1, 1, 4, 4), (220, 40, 70, 255))])],
            [90],
        )
        save_transparent_gif(
            second,
            [make_rgba((9, 7), [((2, 1, 5, 4), (40, 90, 220, 255))])],
            [110],
        )
        output = self.temp / "out"
        outcome = exporter.run_batch(
            [first, second],
            output,
            exporter.ExportOptions("png", False, False),
        )
        self.assertFalse(outcome.cancelled)
        self.assertEqual(
            [result.destination.name for result in outcome.results],
            ["dup_frames", "dup_frames_2"],
        )
        marker = output / "dup_frames" / "keep.txt"
        marker.write_text("old", encoding="utf-8")
        third = exporter.export_gif(
            first,
            output,
            exporter.ExportOptions("png", False, False),
        )
        self.assertEqual(third.destination.name, "dup_frames_3")
        self.assertTrue(marker.exists())
        replaced = exporter.export_gif(
            first,
            output,
            exporter.ExportOptions("png", False, True),
        )
        self.assertEqual(replaced.destination.name, "dup_frames")
        self.assertFalse(marker.exists())
        self.assertEqual(
            {path.name for path in replaced.destination.iterdir()},
            {
                "dup_frame_0001.png",
                "dup_frames.json",
            },
        )
        self.assertEqual(read_manifest(replaced)["generator"]["author"], "Datanya")

    def test_png_webp_and_tiff_keep_transparency(self) -> None:
        source = self.temp / "formats.gif"
        save_transparent_gif(
            source, walk_transparent_frames(), [70, 110, 90], loop=3
        )
        source_frames, _, _ = read_composited(source)
        output = self.temp / "out"
        expected_extensions = {"png": "png", "webp": "webp", "tiff": "tiff"}
        for image_format in ("png", "webp", "tiff"):
            result = exporter.export_gif(
                source,
                output,
                exporter.ExportOptions(image_format, True, False),
            )
            self.assertEqual(result.status, "success", result.error)
            manifest = read_manifest(result)
            self.assertEqual(manifest["export"]["format"], image_format)
            extension = expected_extensions[image_format]
            self.assertTrue(
                manifest["frames"][0]["file"].endswith("." + extension)
            )
            for index, entry in enumerate(manifest["frames"]):
                with Image.open(result.destination / entry["file"]) as image:
                    self.assertEqual(image.size, (8, 6))
                    self.assertEqual(image.mode, "RGBA")
                    actual = image.convert("RGBA")
                    expected = source_frames[index].crop((4, 3, 12, 9))
                    self.assertEqual(actual.tobytes(), expected.tobytes())
            self.assertTrue(result.optimized_gif.exists())

    def test_directory_discovery_excludes_output_and_deduplicates(self) -> None:
        source_dir = self.temp / "source"
        nested = source_dir / "nested"
        old_output = source_dir / "GIF_Frame_Arrays"
        nested.mkdir(parents=True)
        old_output.mkdir()
        sample = self.temp / "sample.gif"
        save_transparent_gif(
            sample,
            [make_rgba((6, 6), [((1, 1, 3, 3), (10, 220, 40, 255))])],
            [80],
        )
        for target in (
            source_dir / "a.gif",
            source_dir / "B.GIF",
            nested / "c.gif",
            old_output / "old.gif",
        ):
            shutil.copyfile(sample, target)
        (source_dir / "notes.txt").write_text("not a gif", encoding="utf-8")
        found = exporter.discover_gifs(
            [source_dir, source_dir / "a.gif", source_dir],
            excluded_dirs=[old_output],
        )
        relative_names = {path.relative_to(source_dir).as_posix() for path in found}
        self.assertEqual(relative_names, {"a.gif", "B.GIF", "nested/c.gif"})
        self.assertEqual(len(found), 3)
        explicit = exporter.discover_gifs([source_dir / "a.gif"])
        self.assertEqual(explicit, [(source_dir / "a.gif").resolve()])
        shared_output = self.temp / "shared"
        generated = shared_output / "root_frames"
        generated_two = shared_output / "root_frames_2"
        generated.mkdir(parents=True)
        generated_two.mkdir()
        shutil.copyfile(sample, shared_output / "root.gif")
        shutil.copyfile(sample, generated / "root_optimized.gif")
        shutil.copyfile(sample, generated_two / "old_optimized.gif")
        shared_found = exporter.discover_gifs(
            [shared_output], output_root=shared_output
        )
        self.assertEqual(shared_found, [(shared_output / "root.gif").resolve()])
        parent_found = exporter.discover_gifs(
            [shared_output / "root.gif"], output_root=self.temp
        )
        self.assertEqual(parent_found, [(shared_output / "root.gif").resolve()])

    def test_bad_inputs_fail_individually_and_batch_continues(self) -> None:
        valid = self.temp / "valid.gif"
        save_transparent_gif(
            valid,
            [make_rgba((10, 10), [((2, 2, 5, 5), (40, 100, 240, 255))])],
            [60],
        )
        broken = self.temp / "broken.gif"
        broken.write_bytes(b"this is not a gif file")
        fake = self.temp / "fake.gif"
        Image.new("RGB", (4, 4), (10, 20, 30)).save(fake, format="PNG")
        output = self.temp / "out"
        outcome = exporter.run_batch(
            [broken, fake, valid],
            output,
            exporter.ExportOptions("png", True, False),
        )
        self.assertFalse(outcome.cancelled)
        self.assertEqual(
            [result.status for result in outcome.results],
            ["failed", "failed", "success"],
        )
        self.assertIn("not a readable GIF", outcome.results[0].error)
        self.assertIn("not a GIF image", outcome.results[1].error)
        self.assertEqual(outcome.results[2].destination.name, "valid_frames")
        self.assertEqual(
            sorted(path.name for path in output.iterdir()),
            ["valid_frames"],
        )

    def test_cancellation_cleans_partial_output(self) -> None:
        source = self.temp / "walk.gif"
        save_transparent_gif(
            source, walk_transparent_frames(), [70, 110, 90], loop=3
        )
        output = self.temp / "out"
        cancel_event = threading.Event()

        def on_event(event: str, data: dict) -> None:
            if event == "progress":
                cancel_event.set()

        outcome = exporter.run_batch(
            [source],
            output,
            exporter.ExportOptions("png", True, False),
            cancel_event=cancel_event,
            on_event=on_event,
        )
        self.assertTrue(outcome.cancelled)
        self.assertEqual(outcome.results, [])
        self.assertTrue(output.is_dir())
        self.assertEqual(list(output.iterdir()), [])
        pre_cancelled = threading.Event()
        pre_cancelled.set()
        second = self.temp / "out_pre"
        second_outcome = exporter.run_batch(
            [source],
            second,
            exporter.ExportOptions("png", False, False),
            cancel_event=pre_cancelled,
        )
        self.assertTrue(second_outcome.cancelled)
        self.assertEqual(second_outcome.results, [])
        self.assertEqual(list(second.iterdir()), [])

    def test_cli_exports_folder_and_reports_errors(self) -> None:
        input_dir = self.temp / "inputs"
        input_dir.mkdir()
        alpha = input_dir / "alpha.gif"
        save_transparent_gif(
            alpha, walk_transparent_frames(), [70, 110, 90], loop=3
        )
        opaque = input_dir / "opaque.gif"
        opaque_frames = []
        for index in range(2):
            frame = Image.new("RGB", (9, 7), (30 + index * 50, 100, 180))
            ImageDraw.Draw(frame).rectangle((1, 1, 3, 3), fill=(250, 220, 40))
            opaque_frames.append(frame)
        opaque_frames[0].save(
            opaque,
            format="GIF",
            save_all=True,
            append_images=opaque_frames[1:],
            duration=[50, 70],
            loop=0,
        )
        output = input_dir
        environment = os.environ.copy()
        environment["PYTHONIOENCODING"] = "utf-8"
        environment["PYTHONDONTWRITEBYTECODE"] = "1"

        def run_cli(*arguments: str | Path) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                [sys.executable, str(SCRIPT), *(str(item) for item in arguments)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=environment,
                timeout=90,
            )

        completed = run_cli(
            input_dir, "-o", output, "--optimize-transparent"
        )
        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("OK: alpha.gif", completed.stdout)
        self.assertIn("OK: opaque.gif", completed.stdout)
        self.assertIn("Finished: 2 exported, 0 failed.", completed.stdout)
        alpha_manifest_path = output / "alpha_frames" / "alpha_frames.json"
        opaque_manifest_path = output / "opaque_frames" / "opaque_frames.json"
        self.assertTrue(alpha_manifest_path.is_file())
        self.assertTrue(opaque_manifest_path.is_file())
        alpha_manifest = json.loads(alpha_manifest_path.read_text(encoding="utf-8"))
        opaque_manifest = json.loads(opaque_manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(alpha_manifest["optimization"]["status"], "cropped")
        self.assertEqual(
            opaque_manifest["optimization"]["status"], "not_applicable"
        )
        self.assertTrue((output / "alpha_frames" / "alpha_optimized.gif").is_file())
        repeated = run_cli(
            input_dir, "-o", output, "--optimize-transparent", "--overwrite"
        )
        self.assertEqual(repeated.returncode, 0, repeated.stderr)
        self.assertIn("Finished: 2 exported, 0 failed.", repeated.stdout)
        self.assertNotIn("_optimized.gif", repeated.stdout)
        optimize_first_output = self.temp / "cli_optimize_first"
        optimize_first = run_cli(
            alpha, "-o", optimize_first_output, "--optimize-first"
        )
        self.assertEqual(optimize_first.returncode, 0, optimize_first.stderr)
        self.assertIn("frames from optimized GIF", optimize_first.stdout)
        self.assertIn("Finished: 1 exported, 0 failed.", optimize_first.stdout)
        optimize_first_manifest = json.loads(
            (
                optimize_first_output / "alpha_frames" / "alpha_frames.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(
            optimize_first_manifest["export"]["pipeline"], "optimize_first"
        )
        self.assertEqual(
            optimize_first_manifest["export"]["frame_source"], "optimized_gif"
        )
        self.assertTrue(optimize_first_manifest["optimization"]["requested"])
        self.assertTrue(optimize_first_manifest["optimization"]["applied"])
        self.assertTrue(
            (optimize_first_output / "alpha_frames" / "alpha_optimized.gif").is_file()
        )
        version = run_cli("--version")
        self.assertEqual(version.returncode, 0)
        self.assertIn("by Datanya", version.stdout)
        missing_output = run_cli(alpha)
        self.assertEqual(missing_output.returncode, 2)
        self.assertIn("-o/--output", missing_output.stderr)

    def test_cli_supports_simplified_and_traditional_chinese(self) -> None:
        source = self.temp / "lang.gif"
        save_transparent_gif(
            source, walk_transparent_frames(), [70, 110, 90], loop=3
        )
        environment = os.environ.copy()
        environment["PYTHONIOENCODING"] = "utf-8"
        environment["PYTHONDONTWRITEBYTECODE"] = "1"

        def run_cli(*arguments: str | Path) -> subprocess.CompletedProcess[str]:
            return subprocess.run(
                [sys.executable, str(SCRIPT), *(str(item) for item in arguments)],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                env=environment,
                timeout=90,
            )

        simplified_output = self.temp / "simplified"
        simplified = run_cli(
            source,
            "-o",
            simplified_output,
            "--optimize-first",
            "--language",
            "zh-CN",
        )
        self.assertEqual(simplified.returncode, 0, simplified.stderr)
        self.assertIn("\u6b63\u5728\u5bfc\u51fa", simplified.stdout)
        self.assertIn("\u6210\u529f\uff1a", simplified.stdout)
        self.assertIn(
            "\u9010\u5e27\u6765\u81ea\u4f18\u5316\u540e\u7684 GIF",
            simplified.stdout,
        )
        self.assertIn(
            "\u5b8c\u6210\uff1a\u6210\u529f 1 \u4e2a\uff0c"
            "\u5931\u8d25 0 \u4e2a\u3002",
            simplified.stdout,
        )
        simplified_manifest = json.loads(
            (
                simplified_output / "lang_frames" / "lang_frames.json"
            ).read_text(encoding="utf-8")
        )
        self.assertEqual(
            simplified_manifest["export"]["pipeline"], "optimize_first"
        )
        self.assertEqual(
            simplified_manifest["export"]["frame_source"], "optimized_gif"
        )

        traditional_output = self.temp / "traditional"
        traditional = run_cli(
            source,
            "-o",
            traditional_output,
            "--optimize-first",
            "--language",
            "zh-TW",
        )
        self.assertEqual(traditional.returncode, 0, traditional.stderr)
        self.assertIn("\u6b63\u5728\u532f\u51fa", traditional.stdout)
        self.assertIn("\u6210\u529f\uff1a", traditional.stdout)
        self.assertIn(
            "\u9010\u5e40\u4f86\u81ea\u6700\u4f73\u5316\u5f8c\u7684 GIF",
            traditional.stdout,
        )
        self.assertIn(
            "\u5b8c\u6210\uff1a\u6210\u529f 1 \u500b\uff0c"
            "\u5931\u6557 0 \u500b\u3002",
            traditional.stdout,
        )

    def test_translation_catalogs_are_complete(self) -> None:
        self.assertEqual(
            exporter.SUPPORTED_LANGUAGES, ("en", "zh-CN", "zh-TW")
        )
        english = exporter.TRANSLATIONS["en"]
        placeholder = re.compile(r"\{([a-z_]+)\}")
        for language in exporter.SUPPORTED_LANGUAGES:
            table = exporter.TRANSLATIONS[language]
            self.assertEqual(set(table), set(english), language)
            self.assertTrue(all(value for value in table.values()), language)
            for key, value in table.items():
                self.assertEqual(
                    set(placeholder.findall(value)),
                    set(placeholder.findall(english[key])),
                    (language, key),
                )
        simplified = exporter.TRANSLATIONS["zh-CN"]
        traditional = exporter.TRANSLATIONS["zh-TW"]
        self.assertEqual(simplified["button.export"], "\u5bfc\u51fa\u9010\u5e27")
        self.assertEqual(traditional["button.export"], "\u532f\u51fa\u9010\u5e40")
        self.assertEqual(simplified["app.title"], "GIF \u9010\u5e27\u56fe\u50cf\u9635\u5217\u5bfc\u51fa\u5668")
        self.assertEqual(traditional["app.title"], "GIF \u9010\u5e40\u5716\u50cf\u9663\u5217\u532f\u51fa\u5668")
        self.assertEqual(exporter.LANGUAGE_LABELS["zh-CN"], "\u7b80\u4f53\u4e2d\u6587")
        self.assertEqual(exporter.LANGUAGE_LABELS["zh-TW"], "\u7e41\u9ad4\u4e2d\u6587")
        for key in english:
            if key != "log.result":
                self.assertNotEqual(simplified[key], english[key], key)
                self.assertNotEqual(traditional[key], english[key], key)
        self.assertNotEqual(simplified["button.export"], traditional["button.export"])
        self.assertEqual(
            exporter._text(
                exporter._strings("zh-CN"),
                "status.export_complete",
                successes=2,
            ),
            "\u5bfc\u51fa\u5b8c\u6210\uff1a\u5df2\u5bfc\u51fa 2 \u4e2a GIF\u3002",
        )
        launched: list[str] = []
        original_launch_gui = exporter.launch_gui

        def fake_launch_gui(language: str = exporter.DEFAULT_LANGUAGE) -> None:
            launched.append(language)

        exporter.launch_gui = fake_launch_gui
        try:
            self.assertEqual(exporter.main(["--language", "zh-TW"]), 0)
        finally:
            exporter.launch_gui = original_launch_gui
        self.assertEqual(launched, ["zh-TW"])

    def test_python_sources_are_english_and_comment_free(self) -> None:
        python_files = [
            path
            for path in ROOT.rglob("*.py")
            if "__pycache__" not in path.parts
        ]
        self.assertGreaterEqual(len(python_files), 2)
        for path in python_files:
            text = path.read_text(encoding="utf-8")
            self.assertTrue(text.isascii(), str(path))
            self.assertNotIn(chr(35), text, str(path))
            tokens = list(
                tokenize.generate_tokens(io.StringIO(text).readline)
            )
            comments = [
                token.string
                for token in tokens
                if token.type == tokenize.COMMENT
            ]
            self.assertEqual(comments, [], str(path))


if __name__ == "__main__":
    unittest.main()
