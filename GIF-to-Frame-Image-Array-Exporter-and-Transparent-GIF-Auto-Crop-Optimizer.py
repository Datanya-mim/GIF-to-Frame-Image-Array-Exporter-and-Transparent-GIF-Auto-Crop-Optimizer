from __future__ import annotations

import argparse
import ctypes
import json
import os
import shutil
import sys
import tempfile
import threading
from dataclasses import dataclass
from pathlib import Path
from queue import Empty, Queue
from typing import Callable, Sequence

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

from PIL import Image, UnidentifiedImageError

APP_NAME = "GIF Frame Array Exporter"
AUTHOR = "Datanya"
VERSION = "1.2.0"
__version__ = VERSION
MANIFEST_SCHEMA = "gif-frame-array/v1"
DEFAULT_DURATION_MS = 100

FORMAT_SPECS = {
    "png": {"pillow": "PNG", "extension": "png"},
    "webp": {"pillow": "WEBP", "extension": "webp"},
    "tiff": {"pillow": "TIFF", "extension": "tiff"},
}

SUPPORTED_LANGUAGES = ("en", "zh-CN", "zh-TW")
DEFAULT_LANGUAGE = "en"
LANGUAGE_LABELS = {
    "en": "English",
    "zh-CN": "\u7b80\u4f53\u4e2d\u6587",
    "zh-TW": "\u7e41\u9ad4\u4e2d\u6587",
}

TRANSLATIONS = {
    "en": {
        "app.title": "GIF Frame Array Exporter",
        "header.credit": "by {author}  |  v{version}",
        "subtitle": "Export every frame as an ordered image file array, with optional transparent-GIF auto-cropping.",
        "language.label": "Language",
        "source.title": "1  Source GIFs ({count})",
        "tree.file": "GIF file",
        "tree.folder": "Folder",
        "button.add_files": "Add GIFs...",
        "button.add_folder": "Add folder...",
        "button.remove": "Remove selected",
        "button.clear": "Clear list",
        "output.title": "2  Output",
        "output.folder": "Output folder",
        "button.browse": "Browse...",
        "options.title": "3  Export options",
        "options.format": "Image format",
        "options.overwrite": "Overwrite existing output folders",
        "options.optimize": "Auto-detect transparent GIFs and crop to the visible-pixel union (also writes an optimized GIF)",
        "options.optimize_first": "Optimize first, then export frames from the optimized GIF (implies transparent optimization)",
        "options.hint": "Crops only when real transparency is detected; timing and loop count are preserved.",
        "button.cancel": "Cancel",
        "button.export": "Export frames",
        "log.title": "Activity log",
        "status.ready": "Ready. Add GIF files or a folder to begin.",
        "dialog.select_gifs": "Select GIF files",
        "dialog.gif_files": "GIF files",
        "dialog.all_files": "All files",
        "dialog.no_gif_selected": "No GIF files were selected.",
        "dialog.select_gif_folder": "Select a folder containing GIFs",
        "dialog.no_gif_found": "No GIF files were found in that folder.",
        "dialog.select_output": "Select output folder",
        "dialog.add_first": "Add at least one GIF file first.",
        "dialog.close_running": "An export is in progress. Cancel it and quit?",
        "dialog.folder_error": "Unable to read that folder.\n\n{message}",
        "dialog.cancelled": "Export cancelled. Completed GIFs were kept; the interrupted GIF was not saved.",
        "dialog.finished_errors": "Export finished with errors.\n\nExported: {successes}\nFailed: {failures}\n\nSee the activity log for details.",
        "dialog.export_complete": "Export complete.\n\n{successes} GIF(s) exported to:\n{output}",
        "dialog.batch_error": "Export could not start.\n\n{message}",
        "status.preparing": "Preparing export...",
        "status.exporting": "Exporting {index}/{total}: {name}",
        "status.exporting_percent": "Exporting {index}/{total}: {name} ({percent}%)",
        "status.cancelling": "Cancelling...",
        "status.cancelling_exit": "Cancelling before exit...",
        "status.export_complete": "Export complete: {successes} GIF(s) exported.",
        "status.export_failed": "Export failed.",
        "status.cancelled": "Cancelled: {successes} of {total} GIF(s) exported.",
        "status.finished_errors": "Finished with errors: {successes} exported, {failures} failed.",
        "log.export_started": "Export started: {count} GIF(s) -> {output}",
        "log.cancel_requested": "Cancellation requested; stopping after the current step.",
        "log.cancel_acknowledged": "Cancellation acknowledged.",
        "log.error": "ERROR: {message}",
        "log.result": "[{index}/{total}] {message}",
        "log.cancelled": "Cancelled: {successes} exported, {failures} failed, {not_started} not started.",
        "log.finished_errors": "Finished with errors: {successes} exported, {failures} failed. Output: {output}",
        "log.export_complete": "Export complete: {successes} GIF(s) exported to {output}",
        "result.detail_separator": ", ",
        "result.ok": "OK: {source} -> {destination} ({frames} frames, {width}x{height}{detail})",
        "result.failed": "FAILED: {source}: {error}",
        "result.saved_area": ", saved {percent}% area",
        "result.from_optimized": ", frames from optimized GIF",
        "optimization.label.disabled": "optimization off",
        "optimization.label.not_applicable": "no transparency detected",
        "optimization.label.skipped": "all frames transparent",
        "optimization.label.cropped": "transparent padding cropped",
        "optimization.label.canvas_unchanged": "canvas unchanged",
        "cli.exporting": "[{index}/{total}] {source}: exporting...",
        "cli.finished": "Finished: {successes} exported, {failures} failed. Output: {output}",
        "cli.no_gifs": "No GIF files were found in the supplied inputs.",
        "cli.error": "Error: {message}",
        "cli.gui_error": "Unable to start the graphical interface: {message}",
    },
    "zh-CN": {
        "app.title": "GIF \u9010\u5e27\u56fe\u50cf\u9635\u5217\u5bfc\u51fa\u5668",
        "header.credit": "\u4f5c\u8005 {author}  |  v{version}",
        "subtitle": "\u5c06\u6bcf\u4e00\u5e27\u5bfc\u51fa\u4e3a\u6709\u5e8f\u7684\u56fe\u50cf\u6587\u4ef6\u9635\u5217\uff0c\u5e76\u53ef\u9009\u81ea\u52a8\u88c1\u526a\u900f\u660e GIF\u3002",
        "language.label": "\u754c\u9762\u8bed\u8a00",
        "source.title": "1  \u6e90 GIF\uff08{count}\uff09",
        "tree.file": "GIF \u6587\u4ef6",
        "tree.folder": "\u6587\u4ef6\u5939",
        "button.add_files": "\u6dfb\u52a0 GIF...",
        "button.add_folder": "\u6dfb\u52a0\u6587\u4ef6\u5939...",
        "button.remove": "\u79fb\u9664\u6240\u9009",
        "button.clear": "\u6e05\u7a7a\u5217\u8868",
        "output.title": "2  \u8f93\u51fa",
        "output.folder": "\u8f93\u51fa\u6587\u4ef6\u5939",
        "button.browse": "\u6d4f\u89c8...",
        "options.title": "3  \u5bfc\u51fa\u9009\u9879",
        "options.format": "\u56fe\u50cf\u683c\u5f0f",
        "options.overwrite": "\u8986\u76d6\u5df2\u6709\u8f93\u51fa\u6587\u4ef6\u5939",
        "options.optimize": "\u81ea\u52a8\u68c0\u6d4b\u900f\u660e GIF \u5e76\u88c1\u526a\u5230\u53ef\u89c1\u50cf\u7d20\u5e76\u96c6\uff08\u540c\u65f6\u5199\u51fa\u4f18\u5316\u540e\u7684 GIF\uff09",
        "options.optimize_first": "\u5148\u4f18\u5316\uff0c\u518d\u4ece\u4f18\u5316\u540e\u7684 GIF \u5bfc\u51fa\u9010\u5e27\u56fe\u50cf\uff08\u9690\u542b\u542f\u7528\u900f\u660e\u4f18\u5316\uff09",
        "options.hint": "\u4ec5\u5728\u68c0\u6d4b\u5230\u771f\u5b9e\u900f\u660e\u50cf\u7d20\u65f6\u88c1\u526a\uff1b\u4fdd\u7559\u5e27\u65f6\u957f\u4e0e\u5faa\u73af\u6b21\u6570\u3002",
        "button.cancel": "\u53d6\u6d88",
        "button.export": "\u5bfc\u51fa\u9010\u5e27",
        "log.title": "\u6d3b\u52a8\u65e5\u5fd7",
        "status.ready": "\u5c31\u7eea\u3002\u8bf7\u6dfb\u52a0 GIF \u6587\u4ef6\u6216\u6587\u4ef6\u5939\u5f00\u59cb\u3002",
        "dialog.select_gifs": "\u9009\u62e9 GIF \u6587\u4ef6",
        "dialog.gif_files": "GIF \u6587\u4ef6",
        "dialog.all_files": "\u6240\u6709\u6587\u4ef6",
        "dialog.no_gif_selected": "\u672a\u9009\u62e9 GIF \u6587\u4ef6\u3002",
        "dialog.select_gif_folder": "\u9009\u62e9\u5305\u542b GIF \u7684\u6587\u4ef6\u5939",
        "dialog.no_gif_found": "\u8be5\u6587\u4ef6\u5939\u4e2d\u672a\u627e\u5230 GIF \u6587\u4ef6\u3002",
        "dialog.select_output": "\u9009\u62e9\u8f93\u51fa\u6587\u4ef6\u5939",
        "dialog.add_first": "\u8bf7\u5148\u6dfb\u52a0\u81f3\u5c11\u4e00\u4e2a GIF \u6587\u4ef6\u3002",
        "dialog.close_running": "\u6b63\u5728\u5bfc\u51fa\u3002\u662f\u5426\u53d6\u6d88\u5e76\u9000\u51fa\uff1f",
        "dialog.folder_error": "\u65e0\u6cd5\u8bfb\u53d6\u8be5\u6587\u4ef6\u5939\u3002\n\n{message}",
        "dialog.cancelled": "\u5df2\u53d6\u6d88\u5bfc\u51fa\u3002\u5df2\u5b8c\u6210\u7684 GIF \u5df2\u4fdd\u7559\uff1b\u88ab\u6253\u65ad\u7684 GIF \u672a\u4fdd\u5b58\u3002",
        "dialog.finished_errors": "\u5bfc\u51fa\u7ed3\u675f\uff0c\u4f46\u5b58\u5728\u9519\u8bef\u3002\n\n\u6210\u529f\uff1a{successes}\n\u5931\u8d25\uff1a{failures}\n\n\u8be6\u60c5\u8bf7\u67e5\u770b\u6d3b\u52a8\u65e5\u5fd7\u3002",
        "dialog.export_complete": "\u5bfc\u51fa\u5b8c\u6210\u3002\n\n\u5df2\u5bfc\u51fa {successes} \u4e2a GIF \u5230\uff1a\n{output}",
        "dialog.batch_error": "\u65e0\u6cd5\u5f00\u59cb\u5bfc\u51fa\u3002\n\n{message}",
        "status.preparing": "\u6b63\u5728\u51c6\u5907\u5bfc\u51fa...",
        "status.exporting": "\u6b63\u5728\u5bfc\u51fa {index}/{total}\uff1a{name}",
        "status.exporting_percent": "\u6b63\u5728\u5bfc\u51fa {index}/{total}\uff1a{name}\uff08{percent}%\uff09",
        "status.cancelling": "\u6b63\u5728\u53d6\u6d88...",
        "status.cancelling_exit": "\u6b63\u5728\u53d6\u6d88\u5e76\u9000\u51fa...",
        "status.export_complete": "\u5bfc\u51fa\u5b8c\u6210\uff1a\u5df2\u5bfc\u51fa {successes} \u4e2a GIF\u3002",
        "status.export_failed": "\u5bfc\u51fa\u5931\u8d25\u3002",
        "status.cancelled": "\u5df2\u53d6\u6d88\uff1a{total} \u4e2a GIF \u4e2d\u5df2\u5bfc\u51fa {successes} \u4e2a\u3002",
        "status.finished_errors": "\u5bfc\u51fa\u7ed3\u675f\u4f46\u6709\u9519\u8bef\uff1a\u6210\u529f {successes} \u4e2a\uff0c\u5931\u8d25 {failures} \u4e2a\u3002",
        "log.export_started": "\u5bfc\u51fa\u5f00\u59cb\uff1a{count} \u4e2a GIF -> {output}",
        "log.cancel_requested": "\u5df2\u8bf7\u6c42\u53d6\u6d88\uff1b\u5c06\u5728\u5f53\u524d\u6b65\u9aa4\u5b8c\u6210\u540e\u505c\u6b62\u3002",
        "log.cancel_acknowledged": "\u5df2\u786e\u8ba4\u53d6\u6d88\u3002",
        "log.error": "\u9519\u8bef\uff1a{message}",
        "log.result": "[{index}/{total}] {message}",
        "log.cancelled": "\u5df2\u53d6\u6d88\uff1a\u6210\u529f {successes} \u4e2a\uff0c\u5931\u8d25 {failures} \u4e2a\uff0c\u672a\u5f00\u59cb {not_started} \u4e2a\u3002",
        "log.finished_errors": "\u5bfc\u51fa\u7ed3\u675f\u4f46\u6709\u9519\u8bef\uff1a\u6210\u529f {successes} \u4e2a\uff0c\u5931\u8d25 {failures} \u4e2a\u3002\u8f93\u51fa\uff1a{output}",
        "log.export_complete": "\u5bfc\u51fa\u5b8c\u6210\uff1a\u5df2\u5bfc\u51fa {successes} \u4e2a GIF \u5230 {output}",
        "result.detail_separator": "\uff0c",
        "result.ok": "\u6210\u529f\uff1a{source} -> {destination}\uff08{frames} \u5e27\uff0c{width}x{height}{detail}\uff09",
        "result.failed": "\u5931\u8d25\uff1a{source}\uff1a{error}",
        "result.saved_area": "\uff0c\u8282\u7701 {percent}% \u9762\u79ef",
        "result.from_optimized": "\uff0c\u9010\u5e27\u6765\u81ea\u4f18\u5316\u540e\u7684 GIF",
        "optimization.label.disabled": "\u672a\u542f\u7528\u4f18\u5316",
        "optimization.label.not_applicable": "\u672a\u68c0\u6d4b\u5230\u900f\u660e\u50cf\u7d20",
        "optimization.label.skipped": "\u6240\u6709\u5e27\u5747\u900f\u660e",
        "optimization.label.cropped": "\u5df2\u88c1\u526a\u900f\u660e\u7559\u767d",
        "optimization.label.canvas_unchanged": "\u753b\u5e03\u5c3a\u5bf8\u4e0d\u53d8",
        "cli.exporting": "[{index}/{total}] {source}\uff1a\u6b63\u5728\u5bfc\u51fa...",
        "cli.finished": "\u5b8c\u6210\uff1a\u6210\u529f {successes} \u4e2a\uff0c\u5931\u8d25 {failures} \u4e2a\u3002\u8f93\u51fa\uff1a{output}",
        "cli.no_gifs": "\u63d0\u4f9b\u7684\u8f93\u5165\u4e2d\u672a\u627e\u5230 GIF \u6587\u4ef6\u3002",
        "cli.error": "\u9519\u8bef\uff1a{message}",
        "cli.gui_error": "\u65e0\u6cd5\u542f\u52a8\u56fe\u5f62\u754c\u9762\uff1a{message}",
    },
    "zh-TW": {
        "app.title": "GIF \u9010\u5e40\u5716\u50cf\u9663\u5217\u532f\u51fa\u5668",
        "header.credit": "\u4f5c\u8005 {author}  |  v{version}",
        "subtitle": "\u5c07\u6bcf\u4e00\u5e40\u532f\u51fa\u70ba\u6709\u5e8f\u7684\u5716\u50cf\u6a94\u6848\u9663\u5217\uff0c\u4e26\u53ef\u9078\u81ea\u52d5\u88c1\u526a\u900f\u660e GIF\u3002",
        "language.label": "\u4ecb\u9762\u8a9e\u8a00",
        "source.title": "1  \u4f86\u6e90 GIF\uff08{count}\uff09",
        "tree.file": "GIF \u6a94\u6848",
        "tree.folder": "\u8cc7\u6599\u593e",
        "button.add_files": "\u52a0\u5165 GIF...",
        "button.add_folder": "\u52a0\u5165\u8cc7\u6599\u593e...",
        "button.remove": "\u79fb\u9664\u9078\u53d6",
        "button.clear": "\u6e05\u9664\u6e05\u55ae",
        "output.title": "2  \u8f38\u51fa",
        "output.folder": "\u8f38\u51fa\u8cc7\u6599\u593e",
        "button.browse": "\u700f\u89bd...",
        "options.title": "3  \u532f\u51fa\u9078\u9805",
        "options.format": "\u5716\u50cf\u683c\u5f0f",
        "options.overwrite": "\u8986\u5beb\u65e2\u6709\u8f38\u51fa\u8cc7\u6599\u593e",
        "options.optimize": "\u81ea\u52d5\u5075\u6e2c\u900f\u660e GIF \u4e26\u88c1\u526a\u81f3\u53ef\u898b\u50cf\u7d20\u806f\u96c6\uff08\u540c\u6642\u5beb\u51fa\u6700\u4f73\u5316\u5f8c\u7684 GIF\uff09",
        "options.optimize_first": "\u5148\u6700\u4f73\u5316\uff0c\u518d\u5f9e\u6700\u4f73\u5316\u5f8c\u7684 GIF \u532f\u51fa\u9010\u5e40\u5716\u50cf\uff08\u96b1\u542b\u555f\u7528\u900f\u660e\u6700\u4f73\u5316\uff09",
        "options.hint": "\u50c5\u5728\u5075\u6e2c\u5230\u771f\u5be6\u900f\u660e\u50cf\u7d20\u6642\u88c1\u526a\uff1b\u4fdd\u7559\u5e40\u6642\u9577\u8207\u5faa\u74b0\u6b21\u6578\u3002",
        "button.cancel": "\u53d6\u6d88",
        "button.export": "\u532f\u51fa\u9010\u5e40",
        "log.title": "\u6d3b\u52d5\u65e5\u8a8c",
        "status.ready": "\u5c31\u7dd2\u3002\u8acb\u52a0\u5165 GIF \u6a94\u6848\u6216\u8cc7\u6599\u593e\u958b\u59cb\u3002",
        "dialog.select_gifs": "\u9078\u53d6 GIF \u6a94\u6848",
        "dialog.gif_files": "GIF \u6a94\u6848",
        "dialog.all_files": "\u6240\u6709\u6a94\u6848",
        "dialog.no_gif_selected": "\u672a\u9078\u53d6 GIF \u6a94\u6848\u3002",
        "dialog.select_gif_folder": "\u9078\u53d6\u5305\u542b GIF \u7684\u8cc7\u6599\u593e",
        "dialog.no_gif_found": "\u8a72\u8cc7\u6599\u593e\u4e2d\u627e\u4e0d\u5230 GIF \u6a94\u6848\u3002",
        "dialog.select_output": "\u9078\u64c7\u8f38\u51fa\u8cc7\u6599\u593e",
        "dialog.add_first": "\u8acb\u5148\u52a0\u5165\u81f3\u5c11\u4e00\u500b GIF \u6a94\u6848\u3002",
        "dialog.close_running": "\u6b63\u5728\u532f\u51fa\u3002\u662f\u5426\u53d6\u6d88\u4e26\u7d50\u675f\uff1f",
        "dialog.folder_error": "\u7121\u6cd5\u8b80\u53d6\u8a72\u8cc7\u6599\u593e\u3002\n\n{message}",
        "dialog.cancelled": "\u5df2\u53d6\u6d88\u532f\u51fa\u3002\u5df2\u5b8c\u6210\u7684 GIF \u5df2\u4fdd\u7559\uff1b\u88ab\u6253\u65b7\u7684 GIF \u672a\u5132\u5b58\u3002",
        "dialog.finished_errors": "\u532f\u51fa\u7d50\u675f\uff0c\u4f46\u5b58\u5728\u932f\u8aa4\u3002\n\n\u6210\u529f\uff1a{successes}\n\u5931\u6557\uff1a{failures}\n\n\u8a73\u60c5\u8acb\u67e5\u770b\u6d3b\u52d5\u65e5\u8a8c\u3002",
        "dialog.export_complete": "\u532f\u51fa\u5b8c\u6210\u3002\n\n\u5df2\u532f\u51fa {successes} \u500b GIF \u5230\uff1a\n{output}",
        "dialog.batch_error": "\u7121\u6cd5\u958b\u59cb\u532f\u51fa\u3002\n\n{message}",
        "status.preparing": "\u6b63\u5728\u6e96\u5099\u532f\u51fa...",
        "status.exporting": "\u6b63\u5728\u532f\u51fa {index}/{total}\uff1a{name}",
        "status.exporting_percent": "\u6b63\u5728\u532f\u51fa {index}/{total}\uff1a{name}\uff08{percent}%\uff09",
        "status.cancelling": "\u6b63\u5728\u53d6\u6d88...",
        "status.cancelling_exit": "\u6b63\u5728\u53d6\u6d88\u4e26\u7d50\u675f...",
        "status.export_complete": "\u532f\u51fa\u5b8c\u6210\uff1a\u5df2\u532f\u51fa {successes} \u500b GIF\u3002",
        "status.export_failed": "\u532f\u51fa\u5931\u6557\u3002",
        "status.cancelled": "\u5df2\u53d6\u6d88\uff1a{total} \u500b GIF \u4e2d\u5df2\u532f\u51fa {successes} \u500b\u3002",
        "status.finished_errors": "\u532f\u51fa\u7d50\u675f\u4f46\u6709\u932f\u8aa4\uff1a\u6210\u529f {successes} \u500b\uff0c\u5931\u6557 {failures} \u500b\u3002",
        "log.export_started": "\u532f\u51fa\u958b\u59cb\uff1a{count} \u500b GIF -> {output}",
        "log.cancel_requested": "\u5df2\u8981\u6c42\u53d6\u6d88\uff1b\u5c07\u5728\u76ee\u524d\u6b65\u9a5f\u5b8c\u6210\u5f8c\u505c\u6b62\u3002",
        "log.cancel_acknowledged": "\u5df2\u78ba\u8a8d\u53d6\u6d88\u3002",
        "log.error": "\u932f\u8aa4\uff1a{message}",
        "log.result": "[{index}/{total}] {message}",
        "log.cancelled": "\u5df2\u53d6\u6d88\uff1a\u6210\u529f {successes} \u500b\uff0c\u5931\u6557 {failures} \u500b\uff0c\u672a\u958b\u59cb {not_started} \u500b\u3002",
        "log.finished_errors": "\u532f\u51fa\u7d50\u675f\u4f46\u6709\u932f\u8aa4\uff1a\u6210\u529f {successes} \u500b\uff0c\u5931\u6557 {failures} \u500b\u3002\u8f38\u51fa\uff1a{output}",
        "log.export_complete": "\u532f\u51fa\u5b8c\u6210\uff1a\u5df2\u532f\u51fa {successes} \u500b GIF \u5230 {output}",
        "result.detail_separator": "\uff0c",
        "result.ok": "\u6210\u529f\uff1a{source} -> {destination}\uff08{frames} \u5e40\uff0c{width}x{height}{detail}\uff09",
        "result.failed": "\u5931\u6557\uff1a{source}\uff1a{error}",
        "result.saved_area": "\uff0c\u7bc0\u7701 {percent}% \u9762\u7a4d",
        "result.from_optimized": "\uff0c\u9010\u5e40\u4f86\u81ea\u6700\u4f73\u5316\u5f8c\u7684 GIF",
        "optimization.label.disabled": "\u672a\u555f\u7528\u6700\u4f73\u5316",
        "optimization.label.not_applicable": "\u672a\u5075\u6e2c\u5230\u900f\u660e\u50cf\u7d20",
        "optimization.label.skipped": "\u6240\u6709\u5e40\u5747\u900f\u660e",
        "optimization.label.cropped": "\u5df2\u88c1\u526a\u900f\u660e\u7559\u767d",
        "optimization.label.canvas_unchanged": "\u756b\u5e03\u5c3a\u5bf8\u4e0d\u8b8a",
        "cli.exporting": "[{index}/{total}] {source}\uff1a\u6b63\u5728\u532f\u51fa...",
        "cli.finished": "\u5b8c\u6210\uff1a\u6210\u529f {successes} \u500b\uff0c\u5931\u6557 {failures} \u500b\u3002\u8f38\u51fa\uff1a{output}",
        "cli.no_gifs": "\u63d0\u4f9b\u7684\u8f38\u5165\u4e2d\u627e\u4e0d\u5230 GIF \u6a94\u6848\u3002",
        "cli.error": "\u932f\u8aa4\uff1a{message}",
        "cli.gui_error": "\u7121\u6cd5\u555f\u52d5\u5716\u5f62\u4ecb\u9762\uff1a{message}",
    },
}


def _strings(language: str | None) -> dict[str, str]:
    if language in TRANSLATIONS:
        return TRANSLATIONS[language]
    return TRANSLATIONS[DEFAULT_LANGUAGE]


def _text(strings: dict[str, str], key: str, **values: object) -> str:
    template = strings.get(key, TRANSLATIONS[DEFAULT_LANGUAGE].get(key, key))
    return template.format(**values) if values else template


EventCallback = Callable[[str, dict], None]
ProgressCallback = Callable[[int, int], None]


class ExportCancelled(Exception):
    pass


@dataclass(frozen=True)
class ExportOptions:
    image_format: str = "png"
    optimize_transparent: bool = False
    overwrite: bool = False
    optimize_first: bool = False


@dataclass
class ExportResult:
    source: Path
    status: str
    destination: Path | None = None
    frame_count: int = 0
    width: int = 0
    height: int = 0
    optimization_status: str = ""
    saved_percent: float = 0.0
    optimized_gif: Path | None = None
    frame_source: str = "source_gif"
    error: str = ""


@dataclass
class BatchOutcome:
    results: list[ExportResult]
    cancelled: bool


def _format_error(error: Exception) -> str:
    message = str(error).strip()
    return message if message else type(error).__name__


def _check_cancelled(cancel_event: threading.Event | None) -> None:
    if cancel_event is not None and cancel_event.is_set():
        raise ExportCancelled("Export cancelled.")


def _nonnegative_int(value: object, default: int) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    return max(0, number)


def _emit(callback: EventCallback | None, event: str, data: dict) -> None:
    if callback is not None:
        callback(event, data)


def _is_within(path: Path, parent: Path) -> bool:
    try:
        path.resolve().relative_to(parent.resolve())
    except ValueError:
        return False
    return True


def _is_generated_output_name(name: str) -> bool:
    if name.startswith(".gif-export-") or name.endswith("_frames"):
        return True
    if "_frames_" in name:
        _, _, suffix = name.rpartition("_frames_")
        return bool(suffix) and suffix.isdigit()
    return False


def discover_gifs(
    inputs: Sequence[str | os.PathLike[str]],
    excluded_dirs: Sequence[str | os.PathLike[str]] = (),
    output_root: str | os.PathLike[str] | None = None,
) -> list[Path]:
    excluded = [Path(item).expanduser().resolve() for item in excluded_dirs]
    if output_root is not None:
        root_path = Path(output_root).expanduser()
        if root_path.is_dir():
            for child in root_path.iterdir():
                if child.is_dir() and _is_generated_output_name(child.name):
                    excluded.append(child.resolve())
    found: list[Path] = []
    seen: set[str] = set()

    def add_file(path: Path) -> None:
        resolved = path.expanduser().resolve()
        if any(_is_within(resolved, excluded_path) for excluded_path in excluded):
            return
        key = os.path.normcase(str(resolved))
        if key not in seen:
            seen.add(key)
            found.append(resolved)

    for raw in inputs:
        item = Path(raw).expanduser()
        if not item.exists():
            raise FileNotFoundError(f"Input path does not exist: {raw}")
        if item.is_file():
            add_file(item)
        elif item.is_dir():
            for current, directory_names, file_names in os.walk(item):
                current_path = Path(current)
                directory_names[:] = sorted(
                    name
                    for name in directory_names
                    if not any(
                        _is_within(current_path / name, excluded_path)
                        for excluded_path in excluded
                    )
                )
                for name in sorted(file_names):
                    if name.lower().endswith(".gif"):
                        add_file(current_path / name)
        else:
            raise ValueError(f"Unsupported input path: {raw}")
    return found


def _inspect_gif(
    source: Path,
    cancel_event: threading.Event | None = None,
    progress_callback: ProgressCallback | None = None,
    progress_multiplier: int = 2,
) -> dict:
    frames: list[dict] = []
    union_bbox: list[int] | None = None
    has_transparency = False
    try:
        with Image.open(source) as image:
            if image.format != "GIF":
                raise ValueError("Input is not a GIF image.")
            frame_count = int(getattr(image, "n_frames", 1))
            if frame_count < 1:
                raise ValueError("GIF contains no frames.")
            width, height = image.size
            if width <= 0 or height <= 0:
                raise ValueError("GIF has invalid dimensions.")
            loop = _nonnegative_int(image.info.get("loop", 0), 0)
            for index in range(frame_count):
                _check_cancelled(cancel_event)
                image.seek(index)
                frame = image.convert("RGBA")
                alpha = frame.getchannel("A")
                minimum_alpha, maximum_alpha = alpha.getextrema()
                if minimum_alpha < 255:
                    has_transparency = True
                frame_bbox = alpha.getbbox() if maximum_alpha > 0 else None
                if frame_bbox is not None:
                    if union_bbox is None:
                        union_bbox = list(frame_bbox)
                    else:
                        union_bbox[0] = min(union_bbox[0], frame_bbox[0])
                        union_bbox[1] = min(union_bbox[1], frame_bbox[1])
                        union_bbox[2] = max(union_bbox[2], frame_bbox[2])
                        union_bbox[3] = max(union_bbox[3], frame_bbox[3])
                duration = _nonnegative_int(
                    image.info.get("duration", DEFAULT_DURATION_MS),
                    DEFAULT_DURATION_MS,
                )
                disposal = _nonnegative_int(
                    getattr(image, "disposal_method", image.info.get("disposal", 2)),
                    2,
                )
                frames.append(
                    {
                        "duration_ms": duration,
                        "source_disposal": disposal,
                    }
                )
                if progress_callback is not None:
                    progress_callback(index + 1, frame_count * progress_multiplier)
    except UnidentifiedImageError as error:
        raise ValueError("Input is not a readable GIF image.") from error
    return {
        "width": width,
        "height": height,
        "frame_count": frame_count,
        "loop": loop,
        "frames": frames,
        "has_transparency": has_transparency,
        "all_transparent": union_bbox is None,
        "detected_bbox": union_bbox,
    }


def _optimization_plan(info: dict, optimize_transparent: bool) -> dict:
    width = info["width"]
    height = info["height"]
    bbox = info["detected_bbox"]
    plan = {
        "requested": optimize_transparent,
        "applied": False,
        "status": "disabled",
        "reason": "option_disabled",
        "detected_bbox": list(bbox) if bbox is not None else None,
        "output_bbox": None,
        "saved_pixels_per_frame": 0,
        "saved_percent": 0.0,
        "optimized_gif": None,
        "optimized_gif_bytes": None,
        "optimized_gif_frame_count": None,
        "optimized_gif_frames_merged": False,
        "optimized_gif_duration_ms": None,
    }
    if not optimize_transparent:
        return plan
    if not info["has_transparency"]:
        plan["status"] = "not_applicable"
        plan["reason"] = "no_transparent_pixels"
        return plan
    if bbox is None:
        plan["status"] = "skipped"
        plan["reason"] = "all_frames_transparent"
        return plan
    output_width = bbox[2] - bbox[0]
    output_height = bbox[3] - bbox[1]
    cropped = (output_width, output_height) != (width, height)
    plan["applied"] = True
    plan["output_bbox"] = list(bbox)
    plan["status"] = "cropped" if cropped else "canvas_unchanged"
    plan["reason"] = (
        "transparent_padding_removed"
        if cropped
        else "no_canvas_margin_to_remove"
    )
    saved_pixels = width * height - output_width * output_height
    plan["saved_pixels_per_frame"] = saved_pixels
    plan["saved_percent"] = round(saved_pixels * 100.0 / (width * height), 4)
    return plan


def _save_frame(frame: Image.Image, path: Path, image_format: str) -> None:
    if image_format == "png":
        frame.save(path, format="PNG")
    elif image_format == "webp":
        frame.save(path, format="WEBP", lossless=True, quality=100, method=4, exact=True)
    elif image_format == "tiff":
        frame.save(path, format="TIFF", compression="tiff_lzw")
    else:
        raise ValueError(f"Unsupported image format: {image_format}.")


def _to_gif_frame(frame: Image.Image) -> Image.Image:
    quantized = frame.convert("RGB").quantize(
        colors=255,
        method=Image.Quantize.MEDIANCUT,
        dither=Image.Dither.NONE,
    )
    palette = list(quantized.getpalette() or [])
    palette = [0, 0, 0] + palette[:765]
    palette.extend([0] * (768 - len(palette)))
    indices = quantized.point([min(value + 1, 255) for value in range(256)])
    indices.putpalette(palette)
    alpha = frame.getchannel("A")
    transparent_mask = alpha.point(
        [255 if value < 128 else 0 for value in range(256)]
    )
    indices.paste(0, mask=transparent_mask)
    return indices


def _save_optimized_gif(
    frames: list[Image.Image],
    path: Path,
    durations: list[int],
    loop: int,
) -> None:
    first_rgba = frames[0].convert("RGBA").tobytes()
    all_identical = all(
        frame.convert("RGBA").tobytes() == first_rgba for frame in frames[1:]
    )
    disposal: int | list[int] = (
        2 if len(frames) == 1 or all_identical else [2] * len(frames)
    )
    frames[0].save(
        path,
        format="GIF",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        disposal=disposal,
        loop=loop,
        background=0,
        transparency=0,
        optimize=False,
    )


def _destination_for(output_root: Path, stem: str, overwrite: bool) -> Path:
    candidate = output_root / f"{stem}_frames"
    if overwrite:
        return candidate
    suffix = 2
    while candidate.exists():
        candidate = output_root / f"{stem}_frames_{suffix}"
        suffix += 1
    return candidate


def _remove_existing(path: Path) -> None:
    is_junction = getattr(path, "is_junction", lambda: False)()
    if path.is_dir() and not path.is_symlink() and not is_junction:
        shutil.rmtree(path)
    elif path.exists() or path.is_symlink():
        path.unlink()


def export_gif(
    source: str | os.PathLike[str],
    output_root: str | os.PathLike[str],
    options: ExportOptions,
    cancel_event: threading.Event | None = None,
    progress_callback: ProgressCallback | None = None,
) -> ExportResult:
    source_path = Path(source)
    output_path = Path(output_root)
    image_format = options.image_format.lower()
    if image_format not in FORMAT_SPECS:
        raise ValueError(f"Unsupported image format: {image_format}.")
    if not source_path.is_file():
        raise FileNotFoundError(f"Input file does not exist: {source_path}")
    output_path.mkdir(parents=True, exist_ok=True)
    optimize_requested = options.optimize_transparent or options.optimize_first
    unit_multiplier = 3 if options.optimize_first else 2
    info = _inspect_gif(
        source_path,
        cancel_event,
        progress_callback,
        progress_multiplier=unit_multiplier,
    )
    optimization = _optimization_plan(info, optimize_requested)
    apply_bbox = bool(optimization["applied"])
    bbox = tuple(optimization["output_bbox"]) if apply_bbox else None
    export_width = bbox[2] - bbox[0] if bbox is not None else info["width"]
    export_height = bbox[3] - bbox[1] if bbox is not None else info["height"]
    frame_count = info["frame_count"]
    durations = [entry["duration_ms"] for entry in info["frames"]]
    total_units = frame_count * unit_multiplier
    number_width = max(4, len(str(frame_count)))
    extension = FORMAT_SPECS[image_format]["extension"]
    temp_dir = Path(
        tempfile.mkdtemp(prefix=".gif-export-", dir=str(output_path.resolve()))
    )
    finalized = False
    try:
        frame_entries: list[dict] = []
        optimized_name: str | None = None
        frame_source = "source_gif"
        export_frame_count = frame_count
        if options.optimize_first and apply_bbox:
            optimized_name = f"{source_path.stem}_optimized.gif"
            optimized_temp = temp_dir / optimized_name
            gif_frames: list[Image.Image] = []
            with Image.open(source_path) as image:
                for index in range(frame_count):
                    _check_cancelled(cancel_event)
                    image.seek(index)
                    frame = image.convert("RGBA")
                    if bbox is not None:
                        frame = frame.crop(bbox)
                    gif_frames.append(_to_gif_frame(frame))
                    if progress_callback is not None:
                        progress_callback(
                            frame_count + index + 1, total_units
                        )
            _save_optimized_gif(gif_frames, optimized_temp, durations, info["loop"])
            frame_source = "optimized_gif"
            with Image.open(optimized_temp) as optimized_image:
                optimized_frame_count = int(
                    getattr(optimized_image, "n_frames", 1)
                )
                if optimized_frame_count < 1:
                    raise ValueError("Optimized GIF contains no frames.")
                export_frame_count = optimized_frame_count
                number_width = max(4, len(str(export_frame_count)))
                optimized_duration = 0
                for index in range(export_frame_count):
                    _check_cancelled(cancel_event)
                    optimized_image.seek(index)
                    frame = optimized_image.convert("RGBA")
                    frame_name = (
                        f"{source_path.stem}_frame_"
                        f"{index + 1:0{number_width}d}.{extension}"
                    )
                    _save_frame(frame, temp_dir / frame_name, image_format)
                    duration = _nonnegative_int(
                        optimized_image.info.get("duration", 0), 0
                    )
                    optimized_duration += duration
                    disposal = _nonnegative_int(
                        getattr(optimized_image, "disposal_method", 2), 2
                    )
                    frame_entries.append(
                        {
                            "index": index + 1,
                            "file": frame_name,
                            "duration_ms": duration,
                            "width": export_width,
                            "height": export_height,
                            "source_disposal": disposal,
                        }
                    )
                    if progress_callback is not None:
                        export_units = int(
                            round(
                                (index + 1)
                                * frame_count
                                / optimized_frame_count
                            )
                        )
                        progress_callback(
                            min(
                                frame_count * 2 + export_units,
                                total_units,
                            ),
                            total_units,
                        )
            optimization["optimized_gif"] = optimized_name
            optimization["optimized_gif_bytes"] = optimized_temp.stat().st_size
            optimization["optimized_gif_frame_count"] = optimized_frame_count
            optimization["optimized_gif_frames_merged"] = (
                optimized_frame_count < frame_count
            )
            optimization["optimized_gif_duration_ms"] = optimized_duration
        else:
            gif_frames = []
            second_pass_base = frame_count * 2 if options.optimize_first else frame_count
            with Image.open(source_path) as image:
                for index in range(frame_count):
                    _check_cancelled(cancel_event)
                    image.seek(index)
                    frame = image.convert("RGBA")
                    if bbox is not None:
                        frame = frame.crop(bbox)
                    frame_name = (
                        f"{source_path.stem}_frame_"
                        f"{index + 1:0{number_width}d}.{extension}"
                    )
                    _save_frame(frame, temp_dir / frame_name, image_format)
                    frame_entries.append(
                        {
                            "index": index + 1,
                            "file": frame_name,
                            "duration_ms": durations[index],
                            "width": export_width,
                            "height": export_height,
                            "source_disposal": info["frames"][index][
                                "source_disposal"
                            ],
                        }
                    )
                    if apply_bbox:
                        gif_frames.append(_to_gif_frame(frame))
                    if progress_callback is not None:
                        progress_callback(
                            second_pass_base + index + 1, total_units
                        )
            if apply_bbox:
                optimized_name = f"{source_path.stem}_optimized.gif"
                optimized_temp = temp_dir / optimized_name
                _save_optimized_gif(
                    gif_frames, optimized_temp, durations, info["loop"]
                )
                with Image.open(optimized_temp) as optimized_image:
                    optimized_frame_count = int(
                        getattr(optimized_image, "n_frames", 1)
                    )
                    optimized_duration = 0
                    for index in range(optimized_frame_count):
                        optimized_image.seek(index)
                        optimized_duration += _nonnegative_int(
                            optimized_image.info.get("duration", 0), 0
                        )
                optimization["optimized_gif"] = optimized_name
                optimization["optimized_gif_bytes"] = optimized_temp.stat().st_size
                optimization["optimized_gif_frame_count"] = optimized_frame_count
                optimization["optimized_gif_frames_merged"] = (
                    optimized_frame_count < frame_count
                )
                optimization["optimized_gif_duration_ms"] = optimized_duration
        manifest = {
            "schema": MANIFEST_SCHEMA,
            "generator": {
                "name": APP_NAME,
                "version": VERSION,
                "author": AUTHOR,
            },
            "source": {
                "file": source_path.name,
                "width": info["width"],
                "height": info["height"],
                "frame_count": frame_count,
                "loop": info["loop"],
                "duration_ms": sum(durations),
                "has_transparency": info["has_transparency"],
                "all_transparent": info["all_transparent"],
            },
            "export": {
                "format": image_format,
                "width": export_width,
                "height": export_height,
                "frame_count": export_frame_count,
                "pipeline": "optimize_first" if options.optimize_first else "direct",
                "frame_source": frame_source,
            },
            "optimization": optimization,
            "frames": frame_entries,
        }
        manifest_path = temp_dir / f"{source_path.stem}_frames.json"
        manifest_path.write_text(
            json.dumps(manifest, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        destination = _destination_for(output_path, source_path.stem, options.overwrite)
        if options.overwrite:
            _remove_existing(destination)
        temp_dir.rename(destination)
        finalized = True
    finally:
        if not finalized and temp_dir.exists():
            shutil.rmtree(temp_dir, ignore_errors=True)
    return ExportResult(
        source=source_path,
        status="success",
        destination=destination,
        frame_count=export_frame_count,
        width=export_width,
        height=export_height,
        optimization_status=optimization["status"],
        saved_percent=float(optimization["saved_percent"]),
        optimized_gif=destination / optimized_name if optimized_name else None,
        frame_source=frame_source,
    )


def run_batch(
    inputs: Sequence[str | os.PathLike[str]],
    output_dir: str | os.PathLike[str],
    options: ExportOptions,
    cancel_event: threading.Event | None = None,
    on_event: EventCallback | None = None,
) -> BatchOutcome:
    sources = [Path(item) for item in inputs]
    output_path = Path(output_dir)
    if not sources:
        return BatchOutcome(results=[], cancelled=False)
    output_path.mkdir(parents=True, exist_ok=True)
    results: list[ExportResult] = []
    total = len(sources)
    for index, source in enumerate(sources, start=1):
        if cancel_event is not None and cancel_event.is_set():
            _emit(
                on_event,
                "cancelled",
                {"completed": len(results), "total": total},
            )
            return BatchOutcome(results=results, cancelled=True)
        _emit(
            on_event,
            "start",
            {"index": index, "total": total, "source": source},
        )

        def report_progress(done: int, units: int) -> None:
            fraction = done / units if units else 1.0
            _emit(
                on_event,
                "progress",
                {
                    "index": index,
                    "total": total,
                    "source": source,
                    "percent": int(fraction * 100),
                    "overall": (index - 1 + fraction) / total,
                },
            )

        try:
            result = export_gif(
                source,
                output_path,
                options,
                cancel_event=cancel_event,
                progress_callback=report_progress,
            )
        except ExportCancelled:
            _emit(
                on_event,
                "cancelled",
                {"completed": len(results), "total": total},
            )
            return BatchOutcome(results=results, cancelled=True)
        except Exception as error:
            result = ExportResult(
                source=source,
                status="failed",
                error=_format_error(error),
            )
        results.append(result)
        _emit(
            on_event,
            "finished",
            {"index": index, "total": total, "result": result},
        )
    return BatchOutcome(results=results, cancelled=False)


def _describe_result(
    result: ExportResult, strings: dict[str, str] | None = None
) -> str:
    active = strings or TRANSLATIONS[DEFAULT_LANGUAGE]
    if result.status != "success":
        return _text(
            active,
            "result.failed",
            source=result.source.name,
            error=result.error,
        )
    label = _text(
        active,
        f"optimization.label.{result.optimization_status}",
    )
    detail = _text(active, "result.detail_separator") + label
    if result.optimization_status == "cropped":
        detail += _text(
            active,
            "result.saved_area",
            percent=f"{result.saved_percent:.2f}",
        )
    if result.frame_source == "optimized_gif":
        detail += _text(active, "result.from_optimized")
    return _text(
        active,
        "result.ok",
        source=result.source.name,
        destination=result.destination.name,
        frames=result.frame_count,
        width=result.width,
        height=result.height,
        detail=detail,
    )


def _print_cli_event(
    event: str, data: dict, strings: dict[str, str] | None = None
) -> None:
    active = strings or TRANSLATIONS[DEFAULT_LANGUAGE]
    if event == "start":
        print(
            _text(
                active,
                "cli.exporting",
                index=data["index"],
                total=data["total"],
                source=data["source"].name,
            ),
            flush=True,
        )
    elif event == "finished":
        print(
            f"[{data['index']}/{data['total']}] "
            f"{_describe_result(data['result'], active)}",
            flush=True,
        )


def _enable_dpi_awareness() -> None:
    if os.name != "nt":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class ExporterApp:
    def __init__(self, root: tk.Tk, language: str = DEFAULT_LANGUAGE) -> None:
        self.root = root
        self.language = language if language in TRANSLATIONS else DEFAULT_LANGUAGE
        self._strings = _strings(self.language)
        self.root.title(f"{self._text('app.title')} by {AUTHOR}")
        self.root.configure(background="gray96")
        self._paths: dict[str, Path] = {}
        self._seen: set[str] = set()
        self._row_counter = 0
        self._running = False
        self._closing = False
        self._destroyed = False
        self._events: Queue[tuple[str, dict]] = Queue()
        self._cancel_event = threading.Event()
        self._log_entries: list[tuple[str, dict]] = []
        self._status_spec: tuple[str, dict] = ("status.ready", {})
        self.output_var = tk.StringVar()
        self.format_var = tk.StringVar(value="PNG")
        self.overwrite_var = tk.BooleanVar(value=False)
        self.optimize_var = tk.BooleanVar(value=False)
        self.optimize_first_var = tk.BooleanVar(value=False)
        self.status_var = tk.StringVar(value=self._text("status.ready"))
        self.language_var = tk.StringVar(value=LANGUAGE_LABELS[self.language])
        self._build_style()
        self._build_ui()
        self._set_busy(False)
        self._center_window()
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)
        self.root.after(80, self._poll_events)

    def _build_style(self) -> None:
        style = ttk.Style(self.root)
        if "clam" in style.theme_names():
            style.theme_use("clam")
        style.configure(
            ".",
            font=("Segoe UI", 10),
            background="gray96",
            foreground="gray15",
        )
        style.configure("TFrame", background="gray96")
        style.configure(
            "Title.TLabel",
            font=("Segoe UI Semibold", 19),
            foreground="navy",
            background="gray96",
        )
        style.configure(
            "Subtitle.TLabel",
            font=("Segoe UI", 10),
            foreground="gray35",
            background="gray96",
        )
        style.configure(
            "Credit.TLabel",
            font=("Segoe UI Semibold", 10),
            foreground="navy",
            background="gray96",
        )
        style.configure(
            "Status.TLabel",
            font=("Segoe UI", 10),
            foreground="gray15",
            background="gray96",
        )
        style.configure(
            "Hint.TLabel",
            font=("Segoe UI", 9),
            foreground="gray40",
            background="gray96",
        )
        style.configure(
            "TLabelframe",
            background="gray96",
            bordercolor="gainsboro",
            lightcolor="gray96",
            darkcolor="gray96",
            relief="solid",
        )
        style.configure(
            "TLabelframe.Label",
            background="gray96",
            foreground="navy",
            font=("Segoe UI Semibold", 10),
        )
        style.configure("TButton", padding=(10, 5), font=("Segoe UI", 10))
        style.configure(
            "Accent.TButton",
            background="navy",
            foreground="white",
            font=("Segoe UI Semibold", 10),
            padding=(16, 7),
            borderwidth=0,
        )
        style.map(
            "Accent.TButton",
            background=[
                ("disabled", "gray70"),
                ("pressed", "midnightblue"),
                ("active", "royalblue"),
            ],
            foreground=[("disabled", "gray90"), ("active", "white")],
        )
        style.configure("TCheckbutton", background="gray96", foreground="gray15")
        style.configure(
            "Treeview",
            rowheight=26,
            background="white",
            fieldbackground="white",
            foreground="gray15",
            bordercolor="gainsboro",
        )
        style.configure(
            "Treeview.Heading",
            font=("Segoe UI Semibold", 9),
            background="gainsboro",
            foreground="gray15",
            relief="flat",
        )
        style.map(
            "Treeview",
            background=[("selected", "royalblue")],
            foreground=[("selected", "white")],
        )
        style.configure(
            "Horizontal.TProgressbar",
            background="royalblue",
            troughcolor="gainsboro",
            bordercolor="gray96",
            lightcolor="royalblue",
            darkcolor="royalblue",
        )

    def _build_ui(self) -> None:
        self.root.rowconfigure(0, weight=1)
        self.root.columnconfigure(0, weight=1)
        outer = ttk.Frame(self.root, padding=(22, 12, 22, 12))
        self.main_frame = outer
        outer.grid(row=0, column=0, sticky="nsew")
        outer.columnconfigure(0, weight=1)
        outer.rowconfigure(2, weight=3, minsize=190)
        outer.rowconfigure(7, weight=2, minsize=92)

        header = ttk.Frame(outer)
        header.grid(row=0, column=0, sticky="ew")
        ttk.Label(
            header, text=self._text("app.title"), style="Title.TLabel"
        ).pack(side="left")
        ttk.Label(
            header,
            text=self._text(
                "header.credit", author=AUTHOR, version=VERSION
            ),
            style="Credit.TLabel",
        ).pack(side="right", anchor="s", pady=(8, 2))
        self.language_combo = ttk.Combobox(
            header,
            textvariable=self.language_var,
            values=tuple(
                LANGUAGE_LABELS[code] for code in SUPPORTED_LANGUAGES
            ),
            state="readonly",
            width=10,
        )
        self.language_combo.pack(side="right", padx=(0, 12), pady=(10, 2))
        self.language_combo.bind("<<ComboboxSelected>>", self._change_language)
        ttk.Label(
            header,
            text=self._text("language.label"),
            style="Credit.TLabel",
        ).pack(side="right", padx=(0, 6), pady=(10, 2))
        ttk.Label(
            outer,
            text=self._text("subtitle"),
            style="Subtitle.TLabel",
        ).grid(row=1, column=0, sticky="ew", pady=(0, 8))

        self.source_frame = ttk.LabelFrame(
            outer,
            text=self._text("source.title", count=len(self._paths)),
            padding=8,
        )
        self.source_frame.grid(row=2, column=0, sticky="nsew")
        tree_holder = ttk.Frame(self.source_frame)
        tree_holder.pack(fill="both", expand=True)
        self.tree = ttk.Treeview(
            tree_holder,
            columns=("file", "folder"),
            show="headings",
            selectmode="extended",
            height=4,
        )
        self.tree.heading("file", text=self._text("tree.file"), anchor="w")
        self.tree.heading(
            "folder", text=self._text("tree.folder"), anchor="w"
        )
        self.tree.column("file", width=270, minwidth=160, stretch=False, anchor="w")
        self.tree.column("folder", width=620, minwidth=220, stretch=True, anchor="w")
        tree_scroll = ttk.Scrollbar(
            tree_holder, orient="vertical", command=self.tree.yview
        )
        self.tree.configure(yscrollcommand=tree_scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        tree_scroll.pack(side="right", fill="y")
        for row_id, path in self._paths.items():
            self.tree.insert(
                "", "end", iid=row_id, values=(path.name, str(path.parent))
            )

        source_buttons = ttk.Frame(self.source_frame)
        source_buttons.pack(fill="x", pady=(8, 0))
        self.add_files_button = ttk.Button(
            source_buttons,
            text=self._text("button.add_files"),
            command=self._add_files,
        )
        self.add_files_button.pack(side="left", padx=(0, 6))
        self.add_folder_button = ttk.Button(
            source_buttons,
            text=self._text("button.add_folder"),
            command=self._add_folder,
        )
        self.add_folder_button.pack(side="left")
        self.clear_button = ttk.Button(
            source_buttons,
            text=self._text("button.clear"),
            command=self._clear_sources,
        )
        self.clear_button.pack(side="right")
        self.remove_button = ttk.Button(
            source_buttons,
            text=self._text("button.remove"),
            command=self._remove_selected,
        )
        self.remove_button.pack(side="right", padx=(0, 6))

        output_frame = ttk.LabelFrame(
            outer, text=self._text("output.title"), padding=8
        )
        output_frame.grid(row=3, column=0, sticky="ew", pady=(8, 0))
        output_row = ttk.Frame(output_frame)
        output_row.pack(fill="x")
        ttk.Label(
            output_row, text=self._text("output.folder")
        ).pack(side="left", padx=(0, 8))
        self.output_entry = ttk.Entry(output_row, textvariable=self.output_var)
        self.output_entry.pack(side="left", fill="x", expand=True)
        self.browse_button = ttk.Button(
            output_row,
            text=self._text("button.browse"),
            command=self._choose_output,
        )
        self.browse_button.pack(side="left", padx=(8, 0))

        options_frame = ttk.LabelFrame(
            outer, text=self._text("options.title"), padding=8
        )
        options_frame.grid(row=4, column=0, sticky="ew", pady=(8, 0))
        format_row = ttk.Frame(options_frame)
        format_row.pack(fill="x")
        ttk.Label(
            format_row, text=self._text("options.format")
        ).pack(side="left")
        self.format_combo = ttk.Combobox(
            format_row,
            textvariable=self.format_var,
            values=("PNG", "WebP", "TIFF"),
            state="readonly",
            width=9,
        )
        self.format_combo.pack(side="left", padx=(8, 24))
        self.overwrite_check = ttk.Checkbutton(
            format_row,
            text=self._text("options.overwrite"),
            variable=self.overwrite_var,
        )
        self.overwrite_check.pack(side="left")
        optimize_row = ttk.Frame(options_frame)
        optimize_row.pack(fill="x", pady=(6, 0))
        self.optimize_check = ttk.Checkbutton(
            optimize_row,
            text=self._text("options.optimize"),
            variable=self.optimize_var,
        )
        self.optimize_check.pack(side="left")
        ttk.Label(
            options_frame,
            text=self._text("options.hint"),
            style="Hint.TLabel",
        ).pack(fill="x", pady=(4, 0), padx=(22, 0))
        self.optimize_first_check = ttk.Checkbutton(
            options_frame,
            text=self._text("options.optimize_first"),
            variable=self.optimize_first_var,
        )
        self.optimize_first_check.pack(anchor="w", pady=(6, 0))

        actions = ttk.Frame(outer)
        actions.grid(row=5, column=0, sticky="ew", pady=(10, 0))
        ttk.Label(
            actions, textvariable=self.status_var, style="Status.TLabel"
        ).pack(side="left", fill="x", expand=True, padx=(0, 12))
        self.cancel_button = ttk.Button(
            actions,
            text=self._text("button.cancel"),
            command=self._request_cancel,
        )
        self.cancel_button.pack(side="right")
        self.export_button = ttk.Button(
            actions,
            text=self._text("button.export"),
            style="Accent.TButton",
            command=self._start_export,
        )
        self.export_button.pack(side="right", padx=(0, 8))

        self.progress = ttk.Progressbar(
            outer,
            mode="determinate",
            maximum=1000,
            value=0,
            style="Horizontal.TProgressbar",
        )
        self.progress.grid(row=6, column=0, sticky="ew", pady=(6, 0))

        log_frame = ttk.LabelFrame(
            outer, text=self._text("log.title"), padding=6
        )
        log_frame.grid(row=7, column=0, sticky="nsew", pady=(8, 0))
        self.log_text = tk.Text(
            log_frame,
            height=4,
            wrap="word",
            font=("Consolas", 9),
            background="white",
            foreground="gray15",
            relief="flat",
            borderwidth=0,
            highlightthickness=1,
            highlightbackground="gainsboro",
            highlightcolor="royalblue",
            state="disabled",
            padx=8,
            pady=6,
        )
        log_scroll = ttk.Scrollbar(
            log_frame, orient="vertical", command=self.log_text.yview
        )
        self.log_text.configure(yscrollcommand=log_scroll.set)
        self.log_text.pack(side="left", fill="both", expand=True)
        log_scroll.pack(side="right", fill="y")
        self._editable_widgets = (
            self.add_files_button,
            self.add_folder_button,
            self.remove_button,
            self.clear_button,
            self.output_entry,
            self.browse_button,
            self.overwrite_check,
            self.optimize_check,
            self.optimize_first_check,
        )

    def _center_window(self) -> None:
        self.root.update_idletasks()
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        requested_width = self.root.winfo_reqwidth()
        requested_height = self.root.winfo_reqheight()
        max_width = max(700, int(screen_width * 0.94))
        max_height = max(600, int(screen_height * 0.92))
        width = min(max(1040, requested_width + 20), max_width)
        height = min(max(780, requested_height + 20), max_height)
        left = max(0, (screen_width - width) // 2)
        top = max(0, (screen_height - height) // 2)
        self.root.geometry(f"{width}x{height}+{left}+{top}")
        self.root.minsize(
            min(960, width),
            min(max(640, requested_height + 8), height),
        )

    def _text(self, key: str, **values: object) -> str:
        return _text(self._strings, key, **values)

    def _set_status(self, key: str, **values: object) -> None:
        self._status_spec = (key, dict(values))
        self.status_var.set(self._text(key, **values))

    def _change_language(self, _event: object = None) -> None:
        if self._running:
            self.language_var.set(LANGUAGE_LABELS[self.language])
            return
        selected = self.language_var.get()
        language = next(
            (
                code
                for code, label in LANGUAGE_LABELS.items()
                if label == selected
            ),
            self.language,
        )
        if language == self.language:
            return
        self.language = language
        self._strings = _strings(language)
        self._rebuild_ui()

    def _rebuild_ui(self) -> None:
        self.root.title(f"{self._text('app.title')} by {AUTHOR}")
        self.main_frame.destroy()
        self._build_ui()
        self.language_var.set(LANGUAGE_LABELS[self.language])
        self._update_source_title()
        self._render_log()
        status_key, status_values = self._status_spec
        self.status_var.set(self._text(status_key, **status_values))
        self._set_busy(self._running)
        self._center_window()

    def _set_busy(self, busy: bool) -> None:
        self._running = busy
        editable_state = "disabled" if busy else "normal"
        for widget in self._editable_widgets:
            widget.configure(state=editable_state)
        self.format_combo.configure(state="disabled" if busy else "readonly")
        self.language_combo.configure(
            state="disabled" if busy else "readonly"
        )
        self.export_button.configure(state="disabled" if busy else "normal")
        self.cancel_button.configure(state="normal" if busy else "disabled")

    def _render_log_entry(self, entry: tuple[str, dict]) -> str:
        key, values = entry
        if key == "log.result":
            message = _describe_result(values["result"], self._strings)
            return self._text(
                "log.result",
                index=values["index"],
                total=values["total"],
                message=message,
            )
        return self._text(key, **values)

    def _render_log(self) -> None:
        self.log_text.configure(state="normal")
        self.log_text.delete("1.0", "end")
        for entry in self._log_entries:
            self.log_text.insert("end", self._render_log_entry(entry) + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _log(self, key: str, **values: object) -> None:
        entry = (key, dict(values))
        self._log_entries.append(entry)
        self.log_text.configure(state="normal")
        self.log_text.insert("end", self._render_log_entry(entry) + "\n")
        self.log_text.see("end")
        self.log_text.configure(state="disabled")

    def _update_source_title(self) -> None:
        self.source_frame.configure(
            text=self._text("source.title", count=len(self._paths))
        )

    def _add_sources(
        self, paths: Sequence[Path], base_dir: Path | None = None
    ) -> int:
        added: list[Path] = []
        for raw_path in paths:
            path = Path(raw_path).expanduser().resolve()
            key = os.path.normcase(str(path))
            if key in self._seen:
                continue
            self._seen.add(key)
            self._row_counter += 1
            row_id = f"source_{self._row_counter}"
            self._paths[row_id] = path
            self.tree.insert(
                "", "end", iid=row_id, values=(path.name, str(path.parent))
            )
            added.append(path)
        if added:
            self._update_source_title()
            if not self.output_var.get().strip():
                root_dir = base_dir.resolve() if base_dir is not None else added[0].parent
                self.output_var.set(str(root_dir / "GIF_Frame_Arrays"))
        return len(added)

    def _add_files(self) -> None:
        selected = filedialog.askopenfilenames(
            parent=self.root,
            title=self._text("dialog.select_gifs"),
            filetypes=[
                (self._text("dialog.gif_files"), "*.gif"),
                (self._text("dialog.all_files"), "*.*"),
            ],
        )
        if not selected:
            return
        paths = [
            Path(item)
            for item in selected
            if Path(item).suffix.lower() == ".gif"
        ]
        if not paths:
            messagebox.showinfo(
                self._text("app.title"),
                self._text("dialog.no_gif_selected"),
                parent=self.root,
            )
            return
        self._add_sources(paths)

    def _add_folder(self) -> None:
        folder = filedialog.askdirectory(
            parent=self.root,
            title=self._text("dialog.select_gif_folder"),
        )
        if not folder:
            return
        folder_path = Path(folder).resolve()
        excluded = [folder_path / "GIF_Frame_Arrays"]
        current_output = self._output_path()
        try:
            paths = discover_gifs(
                [folder_path],
                excluded_dirs=excluded,
                output_root=current_output,
            )
        except Exception as error:
            messagebox.showerror(
                self._text("app.title"),
                self._text(
                    "dialog.folder_error", message=_format_error(error)
                ),
                parent=self.root,
            )
            return
        if not paths:
            messagebox.showinfo(
                self._text("app.title"),
                self._text("dialog.no_gif_found"),
                parent=self.root,
            )
            return
        self._add_sources(paths, base_dir=folder_path)

    def _remove_selected(self) -> None:
        for row_id in list(self.tree.selection()):
            path = self._paths.pop(row_id, None)
            if path is not None:
                self._seen.discard(os.path.normcase(str(path)))
            self.tree.delete(row_id)
        self._update_source_title()

    def _clear_sources(self) -> None:
        for row_id in list(self._paths):
            self.tree.delete(row_id)
        self._paths.clear()
        self._seen.clear()
        self._update_source_title()

    def _output_path(self) -> Path | None:
        raw = self.output_var.get().strip().strip('"').strip("'")
        if not raw:
            return None
        return Path(os.path.expandvars(raw)).expanduser()

    def _choose_output(self) -> None:
        current = self._output_path()
        if current is not None and current.is_dir():
            initial = current
        elif self._paths:
            initial = next(iter(self._paths.values())).parent
        else:
            initial = Path.home()
        selected = filedialog.askdirectory(
            parent=self.root,
            title=self._text("dialog.select_output"),
            initialdir=str(initial),
        )
        if selected:
            self.output_var.set(selected)

    def _start_export(self) -> None:
        if self._running:
            return
        paths = list(self._paths.values())
        if not paths:
            messagebox.showinfo(
                self._text("app.title"),
                self._text("dialog.add_first"),
                parent=self.root,
            )
            return
        output_path = self._output_path()
        if output_path is None:
            output_path = paths[0].parent / "GIF_Frame_Arrays"
            self.output_var.set(str(output_path))
        options = ExportOptions(
            image_format=self.format_var.get().lower(),
            optimize_transparent=bool(self.optimize_var.get()),
            overwrite=bool(self.overwrite_var.get()),
            optimize_first=bool(self.optimize_first_var.get()),
        )
        self._log_entries.clear()
        self._render_log()
        self._log(
            "log.export_started", count=len(paths), output=output_path
        )
        self.progress.configure(maximum=1000, value=0)
        self._set_status("status.preparing")
        self._cancel_event = threading.Event()
        self._set_busy(True)
        worker = threading.Thread(
            target=self._run_worker,
            args=(paths, output_path, options, self._cancel_event),
            daemon=True,
        )
        worker.start()

    def _run_worker(
        self,
        paths: list[Path],
        output_path: Path,
        options: ExportOptions,
        cancel_event: threading.Event,
    ) -> None:
        try:
            outcome = run_batch(
                paths,
                output_path,
                options,
                cancel_event=cancel_event,
                on_event=lambda event, data: self._events.put((event, data)),
            )
            self._events.put(
                (
                    "batch_done",
                    {
                        "outcome": outcome,
                        "output": output_path,
                        "total": len(paths),
                    },
                )
            )
        except Exception as error:
            self._events.put(("batch_error", {"message": _format_error(error)}))

    def _request_cancel(self) -> None:
        if not self._running or self._cancel_event.is_set():
            return
        self._cancel_event.set()
        self.cancel_button.configure(state="disabled")
        self._set_status("status.cancelling")
        self._log("log.cancel_requested")

    def _close_window(self) -> None:
        self._destroyed = True
        self.root.destroy()

    def _poll_events(self) -> None:
        while True:
            try:
                event, data = self._events.get_nowait()
            except Empty:
                break
            self._handle_event(event, data)
            if self._destroyed:
                return
        if not self._destroyed:
            self.root.after(80, self._poll_events)

    def _handle_event(self, event: str, data: dict) -> None:
        if event == "start":
            self._set_status(
                "status.exporting",
                index=data["index"],
                total=data["total"],
                name=data["source"].name,
            )
        elif event == "progress":
            self.progress.configure(value=int(data["overall"] * 1000))
            self._set_status(
                "status.exporting_percent",
                index=data["index"],
                total=data["total"],
                name=data["source"].name,
                percent=data["percent"],
            )
        elif event == "finished":
            self._log(
                "log.result",
                index=data["index"],
                total=data["total"],
                result=data["result"],
            )
        elif event == "cancelled":
            self._log("log.cancel_acknowledged")
        elif event == "batch_done":
            self._finish_batch(data)
        elif event == "batch_error":
            self._set_busy(False)
            self._log("log.error", message=data["message"])
            self._set_status("status.export_failed")
            if self._closing:
                self._close_window()
                return
            messagebox.showerror(
                self._text("app.title"),
                self._text("dialog.batch_error", message=data["message"]),
                parent=self.root,
            )

    def _finish_batch(self, data: dict) -> None:
        outcome: BatchOutcome = data["outcome"]
        output_path: Path = data["output"]
        total = int(data["total"])
        self._set_busy(False)
        successes = sum(
            1 for result in outcome.results if result.status == "success"
        )
        failures = sum(
            1 for result in outcome.results if result.status == "failed"
        )
        if self._closing:
            self._close_window()
            return
        if outcome.cancelled:
            self._set_status(
                "status.cancelled", successes=successes, total=total
            )
            self._log(
                "log.cancelled",
                successes=successes,
                failures=failures,
                not_started=total - len(outcome.results),
            )
            messagebox.showinfo(
                self._text("app.title"),
                self._text("dialog.cancelled"),
                parent=self.root,
            )
        elif failures:
            self._set_status(
                "status.finished_errors",
                successes=successes,
                failures=failures,
            )
            self._log(
                "log.finished_errors",
                successes=successes,
                failures=failures,
                output=output_path,
            )
            messagebox.showwarning(
                self._text("app.title"),
                self._text(
                    "dialog.finished_errors",
                    successes=successes,
                    failures=failures,
                ),
                parent=self.root,
            )
        else:
            self.progress.configure(value=1000)
            self._set_status("status.export_complete", successes=successes)
            self._log(
                "log.export_complete",
                successes=successes,
                output=output_path,
            )
            messagebox.showinfo(
                self._text("app.title"),
                self._text(
                    "dialog.export_complete",
                    successes=successes,
                    output=output_path,
                ),
                parent=self.root,
            )

    def _on_close(self) -> None:
        if not self._running:
            self._close_window()
            return
        should_close = messagebox.askyesno(
            self._text("app.title"),
            self._text("dialog.close_running"),
            parent=self.root,
        )
        if not should_close:
            return
        self._closing = True
        self._cancel_event.set()
        self._set_status("status.cancelling_exit")
        self.root.withdraw()


def launch_gui(language: str = DEFAULT_LANGUAGE) -> None:
    _enable_dpi_awareness()
    root = tk.Tk()
    ExporterApp(root, language)
    root.mainloop()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog=APP_NAME,
        description=(
            "Export GIF frames as an ordered image file array. Optionally "
            "auto-detect transparent GIFs, crop to the union of visible pixels, "
            "write an optimized animated GIF, and export frames from it."
        ),
        epilog="Run without arguments to open the graphical interface.",
    )
    parser.add_argument(
        "inputs",
        nargs="*",
        help="GIF files or folders to scan for GIF files.",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output folder for the exported frame folders.",
    )
    parser.add_argument(
        "-f",
        "--format",
        choices=tuple(FORMAT_SPECS),
        default="png",
        help="Frame image format (default: png).",
    )
    parser.add_argument(
        "--optimize-transparent",
        action="store_true",
        help=(
            "Auto-detect transparent GIFs, crop frames to their visible union, "
            "and write an optimized animated GIF."
        ),
    )
    parser.add_argument(
        "--optimize-first",
        action="store_true",
        help=(
            "Optimize the animated GIF first, then export the frames decoded "
            "from the optimized GIF. Implies --optimize-transparent."
        ),
    )
    parser.add_argument(
        "--language",
        choices=SUPPORTED_LANGUAGES,
        default=None,
        help=(
            "Language for the GUI and runtime messages: en, zh-CN, or zh-TW "
            "(default: en)."
        ),
    )
    parser.add_argument(
        "--overwrite",
        action="store_true",
        help="Replace an existing matching output folder instead of adding a suffix.",
    )
    parser.add_argument(
        "--gui",
        action="store_true",
        help="Open the graphical interface.",
    )
    parser.add_argument(
        "--version",
        action="version",
        version=f"{APP_NAME} {VERSION} by {AUTHOR}",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    language = args.language or DEFAULT_LANGUAGE
    strings = _strings(language)
    if args.gui and args.inputs:
        parser.error("--gui cannot be combined with input paths.")
    if args.gui or not args.inputs:
        if not args.gui and (
            args.output is not None
            or args.optimize_transparent
            or args.optimize_first
            or args.overwrite
            or args.format != "png"
        ):
            parser.error(
                "No input GIFs were provided. Add input paths for command-line "
                "export, or run without arguments for the graphical interface."
            )
        try:
            launch_gui(language)
        except tk.TclError as error:
            print(
                _text(strings, "cli.gui_error", message=error),
                file=sys.stderr,
            )
            return 2
        return 0
    if args.output is None:
        parser.error("the following arguments are required: -o/--output")
    output_path = args.output.expanduser()
    try:
        sources = discover_gifs(args.inputs, output_root=output_path)
        if not sources:
            print(_text(strings, "cli.no_gifs"), file=sys.stderr)
            return 2
        options = ExportOptions(
            image_format=args.format,
            optimize_transparent=args.optimize_transparent,
            overwrite=args.overwrite,
            optimize_first=args.optimize_first,
        )
        outcome = run_batch(
            sources,
            output_path,
            options,
            on_event=lambda event, data: _print_cli_event(event, data, strings),
        )
    except Exception as error:
        print(
            _text(strings, "cli.error", message=_format_error(error)),
            file=sys.stderr,
        )
        return 2
    successes = sum(
        1 for result in outcome.results if result.status == "success"
    )
    failures = sum(
        1 for result in outcome.results if result.status == "failed"
    )
    if outcome.cancelled:
        print(
            _text(
                strings,
                "log.cancelled",
                successes=successes,
                failures=failures,
                not_started=len(sources) - len(outcome.results),
            )
        )
        return 1
    print(
        _text(
            strings,
            "cli.finished",
            successes=successes,
            failures=failures,
            output=output_path,
        )
    )
    return 0 if failures == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
