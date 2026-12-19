# GIF to Frame Image Array Exporter and Transparent GIF Auto-Crop Optimizer

**by Datanya**

A single-file Python desktop and command-line tool that turns GIF animations into ordered frame-image arrays. An optional mode automatically detects real transparency, computes the union of visible pixels across every frame, removes transparent canvas padding, and writes an optimized animated GIF. It can also optimize first, then export the frames stored in that optimized GIF. The interface and runtime messages support English, Simplified Chinese, and Traditional Chinese.

## Functions

- **Ordered frame export:** every frame is fully composited to RGBA and saved as an individual image file.
- **Frame array manifest:** a JSON file records the ordered `frames` array with file names, widths, heights, durations, and disposal methods.
- **Optional transparent-GIF optimization:** detects actual transparent pixels, computes one union bounding box for all frames, crops the padding, and writes `<name>_optimized.gif`.
- **Optimize-first export:** run transparent-GIF optimization first, then decode the saved optimized GIF and export its actual frames, timing, colors, and merged frame count as the frame image array.
- **Three languages:** switch the interface and runtime messages between English, 简体中文, and 繁體中文.
- **Three frame formats:** lossless RGBA PNG by default, plus lossless RGBA WebP and LZW-compressed RGBA TIFF.
- **Batch friendly:** add individual GIFs or recursively scan folders, with automatic output-folder suffixes to prevent collisions.
- **Safe by default:** no silent overwriting, no partially saved GIF folders, per-file error isolation, and cancellation that removes the interrupted output.

## Requirements

- Python 3.10 or newer
- Pillow 10.0.0 or newer (`pip install -r requirements.txt`)
- Tkinter for the GUI (included with the standard Windows and macOS Python installers)

On Linux, install Tkinter through your package manager if it is not already available, for example `sudo apt install python3-tk`.

The project was validated with Python 3.13.5 and Pillow 12.1.0.

## Installation

```powershell
git clone "https://github.com/Datanya-mim/GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.git"
cd "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer"
python -m pip install -r requirements.txt
```

## Graphical interface

Run the script with no arguments:

```powershell
python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py"
```

1. Use **Add GIFs...** or **Add folder...** to queue source files. Folders are scanned recursively for `.gif` files.
2. Choose or keep the suggested **Output folder**.
3. Choose **PNG**, **WebP**, or **TIFF**.
4. Optionally enable **Auto-detect transparent GIFs and crop to the visible-pixel union (also writes an optimized GIF)**.
5. Optionally enable **Optimize first, then export frames from the optimized GIF (implies transparent optimization)** to run optimization first and export the frames decoded from the saved optimized GIF.
6. Choose **Export frames**. Progress, per-file results, and optimization details appear in the activity log.

In the GUI, **Overwrite existing output folders** is off by default. When it is off, a new `<name>_frames_2`, `<name>_frames_3`, and so on is created instead of replacing existing output.

Use the **Language** selector in the header to switch between **English**, **简体中文**, and **繁體中文** immediately. The interface, status messages, dialogs, and activity log update without losing queued files or export options.

## Command line

Pass one or more GIF files or folders together with an output folder. Running with no arguments, or with `--gui`, opens the GUI.

```powershell
python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs\walk.gif" -o "C:\GIFs\exported"

python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs" -o "C:\GIFs\exported" --optimize-transparent

python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs" -o "C:\GIFs\exported" --optimize-first

python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs" -o "C:\GIFs\exported" --language zh-CN

python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs" -o "C:\GIFs\exported" --format webp --overwrite
```

### Options

| Option | Description |
| --- | --- |
| `inputs` | One or more GIF files or folders. Folders are scanned recursively for files ending in `.gif`, case-insensitively. |
| `-o`, `--output OUTPUT` | Output root folder. Required for command-line export. |
| `-f`, `--format {png,webp,tiff}` | Frame image format. Default: `png`. |
| `--optimize-transparent` | Enable transparent-GIF auto-detection, union-bounds cropping, and optimized animated GIF output. Off by default. |
| `--optimize-first` | Optimize the animated GIF first, then export frames decoded from the optimized GIF. Implies `--optimize-transparent`. |
| `--language {en,zh-CN,zh-TW}` | Language for the GUI and runtime messages: English (`en`), Simplified Chinese (`zh-CN`), or Traditional Chinese (`zh-TW`). Default: `en`. Use it without input paths to open the GUI in that language. |
| `--overwrite` | Replace the matching `<name>_frames` folder. Without this flag, a numeric suffix is added. |
| `--gui` | Open the graphical interface. |
| `--version` | Print the version and author. |

The CLI prints one result line per GIF and a final summary. Exit codes are `0` when every GIF succeeds, `1` when any GIF fails, and `2` for usage or batch-level errors. A corrupt or non-GIF file is reported as failed while the remaining files in the batch continue.

When folder inputs are scanned, existing export folders (`<name>_frames`, numbered `<name>_frames_N`, and `.gif-export-*` temporary folders) under the selected output root are ignored. The output root can therefore be the input folder itself, a parent of it, or a subfolder of it without re-importing generated optimized GIFs.

## Output layout

For an input named `walk.gif`:

```text
OUTPUT/
└── walk_frames/
    ├── walk_frame_0001.png
    ├── walk_frame_0002.png
    ├── walk_frame_0003.png
    ├── walk_frames.json
    └── walk_optimized.gif
```

`walk_optimized.gif` exists only when the optimization option is enabled and transparent pixels are detected with at least one non-transparent pixel. Frame numbering starts at `0001` and expands beyond four digits when needed. All per-GIF outputs live together in their `<name>_frames` folder.

With optimize-first enabled and applied, every `walk_frame_*.png` (or WebP/TIFF) is decoded from `walk_optimized.gif`, so the frame images match the optimized GIF. Consecutive identical frames merged during GIF encoding produce one exported image with the combined duration. Direct mode, which is the default, exports frames from the original GIF instead.

Export is transactional per GIF: files are written into a temporary folder, and the folder is renamed into place only after every frame, the optional optimized GIF, and the manifest have succeeded. A failed or cancelled GIF leaves no partial destination folder. If an overwrite target exists, it is removed only when the new export is ready to be moved into place.

## Frame array manifest

Each `<name>_frames.json` file uses `"schema": "gif-frame-array/v1"`. It contains:

| Field | Meaning |
| --- | --- |
| `generator.name`, `generator.version`, `generator.author` | Tool identity. The author is always `Datanya`. |
| `source.file` | Original GIF file name. |
| `source.width`, `source.height` | Original logical GIF canvas size. |
| `source.frame_count` | Number of decoded source frames. |
| `source.loop` | Source loop count, where `0` means loop forever. |
| `source.duration_ms` | Sum of source frame durations. |
| `source.has_transparency` | `true` if any composed frame contains a pixel with alpha below 255. |
| `source.all_transparent` | `true` if no composed frame contains a non-transparent pixel. |
| `export.format` | Lowercase frame image format: `png`, `webp`, or `tiff`. |
| `export.width`, `export.height` | Size of every exported image in the array. |
| `export.frame_count` | Number of exported frame images. |
| `export.pipeline` | `direct` for the default pipeline, or `optimize_first` when optimize-first was requested. |
| `export.frame_source` | `source_gif` when frames were decoded from the original GIF, or `optimized_gif` when they were decoded from the optimized GIF. |
| `optimization.requested` | Whether transparent optimization was requested directly or through optimize-first. |
| `optimization.applied` | Whether the union bounding box was used to crop the frame array. |
| `optimization.status` | One of `disabled`, `not_applicable`, `skipped`, `cropped`, or `canvas_unchanged`. |
| `optimization.reason` | Stable machine-readable explanation of the status. |
| `optimization.detected_bbox` | Union bounding box `[left, top, right, bottom]` of alpha above zero, or `null` when every frame is fully transparent. The right and bottom coordinates are exclusive. |
| `optimization.output_bbox` | Bounding box actually applied to exported frames, or `null` when no crop was applied. |
| `optimization.saved_pixels_per_frame` | Canvas area removed from each frame, `source area - exported area`; zero unless cropping was applied. |
| `optimization.saved_percent` | Percentage of canvas area removed per frame, rounded to four decimals. This is an area metric, not a file-size metric. |
| `optimization.optimized_gif` | File name of the optimized animated GIF, or `null`. |
| `optimization.optimized_gif_bytes` | Byte size of the optimized GIF, or `null`. |
| `optimization.optimized_gif_frame_count` | Actual frame count stored in the optimized GIF after Pillow encodes it, or `null`. |
| `optimization.optimized_gif_frames_merged` | `true` when consecutive identical visual frames were merged by the encoder. |
| `optimization.optimized_gif_duration_ms` | Sum of durations actually stored in the optimized GIF, or `null`. |
| `frames` | Ordered array with one object per exported image. |
| `frames[].index` | One-based position in the array. |
| `frames[].file` | Frame image file name relative to its `<name>_frames` folder. |
| `frames[].duration_ms` | Frame duration in milliseconds from the GIF actually used as the frame source. |
| `frames[].width`, `frames[].height` | Exported frame size. |
| `frames[].source_disposal` | Disposal method of that frame in the GIF actually used as the frame source. |

The `frames` array is the authoritative frame order. File names also carry the same zero-padded one-based index.

## Transparent-GIF optimization

The option is **off by default** and can be enabled independently for each export:

1. Decode every frame as a fully composited RGBA image.
2. Detect real transparency from the composed pixels: a GIF is transparent when any pixel has alpha below 255.
3. For every fully transparent frame, skip its bounding box. For all other frames, union the bounding box of pixels with alpha above zero.
4. Crop every frame to that single union bounding box so frame alignment never changes.
5. Save the cropped RGBA frames in the requested image format.
6. When a transparent GIF has a usable bounding box, also write `<name>_optimized.gif` with the cropped canvas, original frame durations, and original loop count.

The union is computed across all frames. A frame with a small visible area is not cropped to its own box, because doing so would shift or clip the animation relative to other frames.

| Status | Applied | Frame array | Optimized GIF | Reason |
| --- | --- | --- | --- | --- |
| `disabled` | `false` | Original canvas | Not written | `option_disabled` |
| `not_applicable` | `false` | Original canvas | Not written | `no_transparent_pixels` |
| `skipped` | `false` | Original canvas, fully transparent | Not written | `all_frames_transparent` |
| `cropped` | `true` | Cropped to the union box | Written | `transparent_padding_removed` |
| `canvas_unchanged` | `true` | Union box equals the full canvas, so dimensions do not change | Written | `no_canvas_margin_to_remove` |

When `canvas_unchanged` is reported, the transparent GIF was detected and processed, but its visible pixels already reach all four sides of the union box. The frame canvas therefore cannot be reduced. The optimized GIF is still written for a consistent result whenever optimization applies.

### Optimize-first export

Enable optimize-first with `--optimize-first` or the GUI option. When transparent optimization applies, export runs in two stages:

1. Build and save `<name>_optimized.gif` from the source GIF. This performs transparency detection, union-bounds cropping, palette encoding, and timing and loop preservation.
2. Reopen the saved optimized GIF and decode its frames to the selected image format. Those decoded frames form the exported frame array and its `frames` manifest entries.

The frame image set therefore reflects the optimized GIF: cropped dimensions, palette colors, actual frame count, per-frame timing, and disposal. If consecutive identical frames were merged during optimization, fewer frame images are written and the merged frame uses the combined duration. The manifest records `export.pipeline: "optimize_first"` and `export.frame_source: "optimized_gif"`.

If optimization does not apply because the GIF is opaque or all frames are fully transparent, no optimized GIF is written and the exporter falls back to the original GIF for the frame array. The manifest then records `export.pipeline: "optimize_first"` with `export.frame_source: "source_gif"`.

### GIF re-encoding notes

- Exported frame images are composed RGBA frames, not raw GIF disposal patches. Semi-transparency and transparent interior holes are preserved in the frame image files.
- Optimized animated GIFs are re-encoded with a per-frame palette of up to 255 opaque colors plus one transparent index, and with disposal method `2` so each cropped frame is independent. Pillow may merge consecutive visually identical frames and add their durations; the manifest reports the actual optimized frame count, merge flag, total duration, and byte size. Optimize-first mode exports those merged frames as such.
- GIF timing has centisecond precision. Direct-mode frame files retain the decoded millisecond durations of the source, while optimize-first frame files retain the durations actually stored in the optimized GIF.
- In direct mode, the optimized GIF is palette-based and can differ slightly in color from the RGBA frame files; treat those frame files as the color-accurate reference. In optimize-first mode, the exported frame files are decoded from the optimized GIF and therefore match it.
- The option only removes transparent canvas margins. It does not resize the animation, redraw interpolated frames, or remove opaque backgrounds. An opaque GIF is never cropped by this option.

## Tests

The repository includes a standard-library `unittest` suite that builds synthetic GIFs and verifies frame-pixel fidelity, alpha masks, optional cropping, optimize-first frame export and merged-frame handling, opaque and fully transparent fallback, partial frames with disposal, optimized-GIF timing and loop counts, collisions and overwrites, all three image formats, cancellation cleanup, and CLI behavior.

```powershell
python -m unittest discover -s tests -v
```

All 19 tests pass with the validated environment.

## Author

Created and maintained by **Datanya**.

## License

[MIT License](LICENSE) © 2026 Datanya

---

# 中文说明

GIF转逐帧图像文件阵列导出及透明底GIF自动检测裁剪空间最优化，嗯兑就叫这个

**作者：** Datanya

这是一个单文件 Python 桌面与命令行工具，用于把 GIF 动画导出为有序的逐帧图像文件阵列。可选功能会自动检测 GIF 是否真正包含透明像素，计算全部帧可见像素的并集外接框，裁去透明画布留白，并另外输出优化后的动态 GIF。也可以先完成优化，再从优化后的 GIF 中导出逐帧图片集。界面和运行提示支持英文、简体中文和繁体中文。

## 功能

- **逐帧有序导出：** 先把每一帧完整合成为 RGBA 图像，再保存为单独的图像文件，不会把 GIF 的局部更新块误当成完整帧。
- **帧文件阵列清单：** 同时生成 JSON 文件，其中 `frames` 数组按播放顺序记录每帧文件名、尺寸、持续时间和处置方式。
- **可选的透明底 GIF 自动检测与裁剪：** 逐帧合成后检测真实透明像素，对全部帧的非透明区域求并集外接框，统一裁剪，并写出 `<名称>_optimized.gif`。
- **先优化后导出逐帧：** 先执行透明底 GIF 优化并保存优化后的 GIF，再解码该 GIF，把其中的实际帧、时长、颜色和合并后的帧数导出为逐帧图片集。
- **三种语言：** 可在英文、简体中文和繁体中文之间切换界面和运行提示。
- **三种逐帧图像格式：** 默认使用无损 RGBA PNG，也可选择无损 RGBA WebP 或 LZW 压缩的 RGBA TIFF。
- **批量处理：** 界面可一次添加多个 GIF 或递归扫描文件夹；同名 GIF 会自动使用不同后缀的输出文件夹，避免互相覆盖。
- **安全写入：** 默认不覆盖已有结果；每个 GIF 先在临时目录完成导出，再整体移动到最终位置；单个文件损坏不影响其他文件；取消时会清理未完成的临时结果。

## 环境与安装

需要 Python 3.10 或更高版本，以及 Pillow 10.0.0 或更高版本。图形界面还需要 Tkinter，Windows 和 macOS 的官方 Python 安装包通常已自带；Linux 可安装 `python3-tk`。

本项目使用 Python 3.13.5 和 Pillow 12.1.0 完成验证。

```powershell
git clone "https://github.com/Datanya-mim/GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.git"
cd "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer"
python -m pip install -r requirements.txt
```

## 图形界面用法

不带参数运行脚本即可打开界面：

```powershell
python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py"
```

1. 点击 **Add GIFs...** 添加一个或多个 GIF，或点击 **Add folder...** 递归扫描文件夹内的 `.gif` 文件。
2. 确认或更改 **Output folder**，首次添加文件时界面会自动建议输出目录。
3. 选择 **PNG**、**WebP** 或 **TIFF**。
4. 如需启用透明底自动检测和裁剪空间最优化，勾选 **Auto-detect transparent GIFs and crop to the visible-pixel union (also writes an optimized GIF)**。该选项默认关闭。
5. 如需先优化再导出优化后 GIF 的帧，勾选 **Optimize first, then export frames from the optimized GIF (implies transparent optimization)**。该选项同样会启用透明底优化。
6. 点击 **Export frames** 开始导出。进度、每个文件的处理结果和优化信息会显示在活动日志中。

**Overwrite existing output folders** 默认不勾选。未勾选时不会覆盖已有结果，而是自动创建 `<名称>_frames_2`、`<名称>_frames_3` 等新目录。取消导出时，已经完成的 GIF 会保留，被打断的 GIF 不会留下半成品目录。

使用标题栏右侧的 **Language** 选择器，可立即在 **English**、**简体中文** 和 **繁體中文** 之间切换。界面、状态信息、对话框和活动日志会同步更新，已添加的文件和导出选项不会丢失。

## 命令行用法

命令行需要提供一个或多个 GIF 文件或文件夹，并使用 `-o` 或 `--output` 指定输出根目录。不带参数或使用 `--gui` 会打开图形界面。

```powershell
python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs\walk.gif" -o "C:\GIFs\exported"

python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs" -o "C:\GIFs\exported" --optimize-transparent

python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs" -o "C:\GIFs\exported" --optimize-first

python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs" -o "C:\GIFs\exported" --language zh-CN

python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs" -o "C:\GIFs\exported" --format webp --overwrite
```

| 参数 | 说明 |
| --- | --- |
| `inputs` | 一个或多个 GIF 文件或文件夹。文件夹会被递归扫描，扩展名 `.gif` 不区分大小写。 |
| `-o`、`--output OUTPUT` | 输出根目录，命令行导出时必填。 |
| `-f`、`--format {png,webp,tiff}` | 逐帧图像格式，默认 `png`。 |
| `--optimize-transparent` | 启用透明底 GIF 自动检测、并集外接框裁剪，并输出优化后的动态 GIF。默认关闭。 |
| `--optimize-first` | 先优化动态 GIF，再从优化后的 GIF 解码并导出逐帧图像。隐含启用 `--optimize-transparent`。 |
| `--language {en,zh-CN,zh-TW}` | 界面和运行提示的语言：英文（`en`）、简体中文（`zh-CN`）或繁体中文（`zh-TW`）。默认 `en`。不提供输入路径时，可用该参数以指定语言打开图形界面。 |
| `--overwrite` | 覆盖已存在的同名 `<名称>_frames` 目录；不指定时会自动添加序号后缀。 |
| `--gui` | 打开图形界面。 |
| `--version` | 显示版本和作者。 |

命令行会逐个文件输出结果并给出最终汇总。全部成功时退出码为 `0`，存在失败文件时为 `1`，用法或批处理级错误为 `2`。损坏文件或非 GIF 文件只会记为失败，其余文件继续处理。

扫描文件夹输入时，所选输出根目录下已经存在的导出文件夹（`<名称>_frames`、带序号的 `<名称>_frames_N` 以及 `.gif-export-*` 临时目录）会被忽略。因此输出根目录可以与输入文件夹相同，也可以是它的父目录或子目录，而不会把上次生成的优化 GIF 再次当作输入。文件夹输入只收集扩展名为 `.gif` 的文件；显式传入的单个文件会按 GIF 内容进行校验。

## 输出结构

以输入 `walk.gif` 为例：

```text
输出根目录/
└── walk_frames/
    ├── walk_frame_0001.png
    ├── walk_frame_0002.png
    ├── walk_frame_0003.png
    ├── walk_frames.json
    └── walk_optimized.gif
```

只有启用透明底优化、检测到透明像素，并且存在至少一个非透明像素时，才会生成 `walk_optimized.gif`。帧序号从 `0001` 开始，帧数超过 9999 时会自动扩展位数。

启用“先优化后导出”且优化实际生效时，每一张 `walk_frame_*.png`（或 WebP、TIFF）都是从 `walk_optimized.gif` 解码得到的，因此逐帧图片与优化 GIF 一致。连续且完全相同的帧在 GIF 编码阶段合并后，只会导出一张图片，并使用合并后的持续时长。默认的直接导出模式则从原始 GIF 导出逐帧图片。

每个 GIF 的导出是事务式的：所有帧、可选优化 GIF 和清单先写入临时目录，全部成功后才整体重命名为最终目录。失败或取消的 GIF 不会留下半成品。显式启用 `--overwrite` 时，也只有在新结果准备完成时才替换旧目录。

## 帧数组清单

每个 `<名称>_frames.json` 使用 `"schema": "gif-frame-array/v1"`，主要字段如下：

| 字段 | 含义 |
| --- | --- |
| `generator.name`、`generator.version`、`generator.author` | 工具名称、版本和作者，作者固定为 `Datanya`。 |
| `source.file`、`source.width`、`source.height`、`source.frame_count` | 源 GIF 文件名、原始画布宽高和实际解码帧数。 |
| `source.loop`、`source.duration_ms` | 循环次数（`0` 表示无限循环）以及源帧持续时间总和。 |
| `source.has_transparency`、`source.all_transparent` | 是否存在真实透明像素，以及是否所有帧都完全透明。 |
| `export.format`、`export.width`、`export.height`、`export.frame_count` | 逐帧图像格式、导出后每帧尺寸和帧数。 |
| `export.pipeline` | `direct` 表示默认直接导出流程；`optimize_first` 表示请求先优化后导出。 |
| `export.frame_source` | `source_gif` 表示帧来自原始 GIF；`optimized_gif` 表示帧来自优化后的 GIF。 |
| `optimization.requested`、`optimization.applied` | 是否直接或通过 optimize-first 请求了透明优化，以及是否实际使用并集外接框裁剪了帧阵列。 |
| `optimization.status`、`optimization.reason` | 优化状态和稳定的原因标识。 |
| `optimization.detected_bbox` | 所有帧中 alpha 大于 0 的像素并集外接框 `[左, 上, 右, 下]`，右、下坐标不含；全部透明时为 `null`。 |
| `optimization.output_bbox` | 实际应用到导出帧的裁剪框，未裁剪时为 `null`。 |
| `optimization.saved_pixels_per_frame`、`optimization.saved_percent` | 每帧减少的像素面积及减少的画布面积百分比。该指标是面积，不是文件体积。 |
| `optimization.optimized_gif`、`optimization.optimized_gif_bytes` | 优化 GIF 的文件名和字节数；未生成时为 `null`。 |
| `optimization.optimized_gif_frame_count`、`optimization.optimized_gif_frames_merged`、`optimization.optimized_gif_duration_ms` | 优化 GIF 实际存入的帧数、合并标记和实际总时长。 |
| `frames` | 按顺序排列的帧数组，每项对应一张导出的图像文件。 |
| `frames[].index`、`frames[].file` | 从 1 开始的帧序号，以及相对于 `<名称>_frames` 目录的文件名。 |
| `frames[].duration_ms`、`frames[].width`、`frames[].height` | 实际作为帧来源的 GIF 中该帧的持续时间和导出尺寸。 |
| `frames[].source_disposal` | 实际作为帧来源的 GIF 中该帧的处置方式。 |

`frames` 数组就是权威的帧顺序，文件名内也包含相同的补零序号。

## 透明底 GIF 自动检测与裁剪空间最优化

该功能默认关闭，每次导出时可独立开启：

1. 将每一帧解码并合成为完整的 RGBA 图像。
2. 根据合成后的真实像素判断透明度：任一像素 alpha 小于 255 即认为存在透明区域，而不是只看 GIF 是否有透明色标记。
3. 完全透明的帧不贡献外接框；其余每帧计算 alpha 大于 0 的像素外接框，再对全部帧取并集。
4. 所有帧统一裁剪到同一个并集外接框，保持帧与帧之间的相对位置不变。
5. 以所选格式保存裁剪后的 RGBA 逐帧图像。
6. 只要检测到透明像素且存在可见外接框，就另外写出 `<名称>_optimized.gif`，保留源帧时长与循环次数。

这里必须使用全部帧的并集，而不是单独裁剪每一帧，否则不同帧的可见区域大小和位置不同，独立裁剪会导致动画抖动或错位。

| 状态 | 是否应用裁剪框 | 逐帧图像 | 优化 GIF | 原因标识 |
| --- | --- | --- | --- | --- |
| `disabled` | 否 | 保持原画布 | 不生成 | `option_disabled` |
| `not_applicable` | 否 | 保持原画布 | 不生成 | `no_transparent_pixels` |
| `skipped` | 否 | 保持原画布，全透明 | 不生成 | `all_frames_transparent` |
| `cropped` | 是 | 裁剪到并集外接框 | 生成 | `transparent_padding_removed` |
| `canvas_unchanged` | 是 | 并集框等于完整画布，尺寸不变 | 生成 | `no_canvas_margin_to_remove` |

当状态为 `canvas_unchanged` 时，说明它确实是带透明区域的 GIF，并且优化流程已执行，但可见像素已经延伸到上下左右四边，画布没有可裁掉的留白；此时仍会写出优化 GIF，使“启用优化且有透明像素”时的行为保持一致。完全不透明的 GIF 不会被该选项裁剪。

### 先优化后导出逐帧

通过 `--optimize-first` 或图形界面选项启用。透明优化实际生效时，导出分为两个阶段：

1. 从源 GIF 构建并保存 `<名称>_optimized.gif`，完成透明像素检测、并集外接框裁剪、调色板编码，以及时长和循环次数保留。
2. 重新打开刚保存的优化 GIF，将其中的帧解码为所选图像格式。这些解码后的帧构成导出的帧数组和 `frames` 清单条目。

因此，逐帧图片集会反映优化 GIF 的实际结果：裁剪后的尺寸、调色板颜色、实际帧数、每帧时长和处置方式。若连续且完全相同的帧在优化时被合并，则导出的图片数量会减少，合并帧使用相加后的持续时间。清单会记录 `export.pipeline: "optimize_first"` 和 `export.frame_source: "optimized_gif"`。

若 GIF 完全不透明，或所有帧都完全透明，导致优化不适用，则不会生成优化 GIF，导出会回退到从原始 GIF 提取逐帧图片。此时清单记录 `export.pipeline: "optimize_first"` 和 `export.frame_source: "source_gif"`。

### GIF 重编码说明

- 逐帧图像文件保存的是完整合成后的 RGBA 画面，并非 GIF 的局部更新块；半透明像素、内部透明孔洞都会保留在逐帧图像中。
- 优化后的动态 GIF 使用每帧最多 255 种不透明颜色加 1 个透明索引的调色板，并统一使用处置方式 `2`，使每个裁剪后的帧彼此独立。Pillow 可能把连续且视觉完全相同的帧合并，并把时长相加；清单会如实记录优化 GIF 的实际帧数、是否发生合并、实际总时长和字节数。启用先优化后导出时，导出的就是这些合并后的帧。
- GIF 时间精度为百分之一秒。直接导出模式的逐帧图像和清单保留源 GIF 解码得到的毫秒时长；先优化后导出模式保留优化 GIF 实际存入的时长。
- 直接导出模式下，优化 GIF 是调色板图像，颜色可能与无损 RGBA 逐帧图像略有差异，请以逐帧图像作为颜色准确的参考。先优化后导出模式下，逐帧图像由优化 GIF 解码得到，因此与优化 GIF 一致。
- 该选项只裁去透明画布的边缘留白，不会缩放动画、生成补间帧或移除不透明背景；完全不透明的 GIF 不会被裁剪。

## 测试

仓库包含基于标准库 `unittest` 的测试，会动态生成 GIF 并验证逐帧像素、透明蒙版、可选裁剪、先优化后导出、合并帧处理、不透明与全透明 GIF 的回退、含局部更新帧和不同处置方式的合成结果、优化 GIF 的时长和循环次数、重名与覆盖、三种图像格式、取消清理、命令行行为。

```powershell
python -m unittest discover -s tests -v
```

在已验证环境中 19 项测试全部通过。

## 作者

本项目由 **Datanya** 创建和维护。

## 许可证

[MIT License](LICENSE) © 2026 Datanya
