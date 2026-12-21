# GIF to Frame Image Array Exporter and Transparent GIF Auto-Crop Optimizer

**by Datanya**

A Python desktop and command-line tool that exports GIF animations as ordered frame-image arrays. It can also detect transparent GIFs, crop every frame to the union of visible pixels, and write an optimized animated GIF. In optimize-first mode, the exported frames are decoded from that optimized GIF. The GUI and runtime messages are available in English, Simplified Chinese, and Traditional Chinese.

## Functions

- **Ordered frame export:** composite every frame to RGBA and save it as an individual image file. PNG is the default; WebP and TIFF are also supported.
- **Frame array manifest:** write a JSON manifest with the ordered `frames` array, frame sizes, durations, disposal methods, and optimization details.
- **Transparent-GIF optimization:** detect real transparency, compute one union bounding box across all frames, crop transparent padding, and write `<name>_optimized.gif`.
- **Optimize-first export:** create the optimized GIF first, then export the frames decoded from it, including its palette colors, timing, and merged frame count.
- **Batch input:** add individual GIFs or scan folders recursively; colliding output folders get numeric suffixes automatically.
- **Safe writes:** existing results are not overwritten by default; failed or cancelled exports leave no half-written folder.
- **Languages:** English, Simplified Chinese, and Traditional Chinese for the GUI and runtime messages.

## Requirements

- Python 3.10 or newer
- Pillow 10.0.0 or newer (`pip install -r requirements.txt`)
- Tkinter for the GUI (included with the standard Windows and macOS Python installers; on Linux, install `python3-tk`)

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

1. Use **Add GIFs...** or **Add folder...** to queue input files. Folders are scanned recursively for `.gif` files.
2. Choose or keep the suggested **Output folder**, and select **PNG**, **WebP**, or **TIFF**.
3. Optionally enable **Auto-detect transparent GIFs and crop to the visible-pixel union (also writes an optimized GIF)**.
4. Optionally enable **Optimize first, then export frames from the optimized GIF (implies transparent optimization)**.
5. Click **Export frames**. Progress, per-file results, and optimization details appear in the activity log.

**Overwrite existing output folders** is off by default. When it is off, a new `<name>_frames_2`, `<name>_frames_3`, and so on is created instead of replacing existing output.

Use the **Language** selector in the header to switch between English, 简体中文, and 繁體中文. The interface, status messages, dialogs, and activity log update immediately; queued files and export options are kept.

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
| `inputs` | GIF files or folders. Folders are scanned recursively for `.gif` files, case-insensitively. |
| `-o`, `--output OUTPUT` | Output root folder. Required for command-line export. |
| `-f`, `--format {png,webp,tiff}` | Frame image format. Default: `png`. |
| `--optimize-transparent` | Detect transparent GIFs, crop to the visible-pixel union, and write an optimized animated GIF. Off by default. |
| `--optimize-first` | Optimize the GIF first, then export frames decoded from the optimized GIF. Implies `--optimize-transparent`. |
| `--language {en,zh-CN,zh-TW}` | Language for the GUI and runtime messages: English (`en`), Simplified Chinese (`zh-CN`), or Traditional Chinese (`zh-TW`). Default: `en`. Without input paths, opens the GUI in that language. |
| `--overwrite` | Replace the existing matching `<name>_frames` folder instead of adding a numeric suffix. |
| `--gui` | Open the graphical interface. |
| `--version` | Print the version and author. |
| `-h`, `--help` | Show the help message and exit. |

The CLI prints one result line per GIF and a final summary. Exit codes: `0` when every GIF succeeds, `1` when any GIF fails, and `2` for usage or batch-level errors. A corrupt file is reported as failed while the remaining files continue.

When folder inputs are scanned, existing export folders (`<name>_frames`, numbered `<name>_frames_N`, and `.gif-export-*` temporary folders) under the output root are ignored. The output root can therefore be the input folder, a parent, or a subfolder without re-importing generated GIFs.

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

`walk_optimized.gif` is written only when optimization is enabled, transparent pixels are detected, and at least one non-transparent pixel exists. Frame numbers start at `0001` and widen past four digits when needed. All outputs for one GIF live in its `<name>_frames` folder.

With optimize-first enabled and applied, every `walk_frame_*.png` (or WebP/TIFF) is decoded from `walk_optimized.gif`, so the frame files match the optimized GIF. Identical consecutive frames merged by the GIF encoder produce one exported image with the combined duration. Direct mode, the default, exports frames from the original GIF.

Exports are transactional per GIF: frames, the optional optimized GIF, and the manifest are written to a temporary folder, which is renamed into place only after everything succeeds. A failed or cancelled GIF leaves no partial destination folder. An existing overwrite target is removed only when the new export is ready.

## Frame array manifest

Each `<name>_frames.json` uses `"schema": "gif-frame-array/v1"`. Field groups:

| Fields | Meaning |
| --- | --- |
| `generator.name`, `generator.version`, `generator.author` | Generator metadata. |
| `source.file`, `source.width`, `source.height`, `source.frame_count` | Source GIF name, logical canvas size, and decoded frame count. |
| `source.loop`, `source.duration_ms` | Loop count (`0` loops forever) and total source duration. |
| `source.has_transparency`, `source.all_transparent` | Whether any composed frame has alpha below 255, and whether all frames are fully transparent. |
| `export.format`, `export.width`, `export.height`, `export.frame_count` | Output image format, exported frame size, and exported frame count. |
| `export.pipeline` | `direct`, or `optimize_first` when optimize-first was requested. |
| `export.frame_source` | `source_gif`, or `optimized_gif` when frames were decoded from the optimized GIF. |
| `optimization.requested`, `optimization.applied` | Whether optimization was requested, and whether the union bounding box was applied. |
| `optimization.status`, `optimization.reason` | Status and stable machine-readable reason (see the table below). |
| `optimization.detected_bbox`, `optimization.output_bbox` | Union bounding box `[left, top, right, bottom]` of alpha above zero (`null` when all frames are transparent), and the box actually applied (`null` when no crop was applied). Right and bottom are exclusive. |
| `optimization.saved_pixels_per_frame`, `optimization.saved_percent` | Canvas area removed per frame and the percentage removed. This is an area metric, not a file-size metric. |
| `optimization.optimized_gif`, `optimization.optimized_gif_bytes` | Name and byte size of the optimized GIF, or `null`. |
| `optimization.optimized_gif_frame_count`, `optimization.optimized_gif_frames_merged`, `optimization.optimized_gif_duration_ms` | Frame count actually stored in the optimized GIF, whether identical frames were merged, and its actual total duration. |
| `frames[]` | Ordered array with one object per exported image. |
| `frames[].index`, `frames[].file` | One-based position and file name relative to `<name>_frames`. |
| `frames[].duration_ms`, `frames[].width`, `frames[].height`, `frames[].source_disposal` | Frame duration, exported size, and disposal method from the GIF actually used as the frame source. |

The `frames` array is the authoritative frame order; the file names carry the same zero-padded one-based index.

## Transparent-GIF optimization

Transparent optimization is **off by default** and can be enabled per export:

1. Decode every frame as a fully composited RGBA image.
2. Detect real transparency from the composed pixels: a GIF is transparent when any pixel has alpha below 255.
3. Skip fully transparent frames. For every other frame, compute the bounding box of pixels with alpha above zero, then union those boxes across all frames.
4. Crop every frame to that single union box so alignment never shifts between frames.
5. Save the cropped RGBA frames in the selected format.
6. When a transparent GIF has a usable bounding box, also write `<name>_optimized.gif` with the cropped canvas, original frame durations, and original loop count.

The union is computed across all frames; cropping each frame to its own visible area would shift or clip the animation relative to other frames.

| Status | Crop applied | Frame array | Optimized GIF | Reason |
| --- | --- | --- | --- | --- |
| `disabled` | No | Original canvas | Not written | `option_disabled` |
| `not_applicable` | No | Original canvas | Not written | `no_transparent_pixels` |
| `skipped` | No | Original canvas, fully transparent | Not written | `all_frames_transparent` |
| `cropped` | Yes | Cropped to the union box | Written | `transparent_padding_removed` |
| `canvas_unchanged` | Yes | Union box equals the full canvas; size unchanged | Written | `no_canvas_margin_to_remove` |

`canvas_unchanged` means the GIF is transparent and the optimization ran, but visible pixels already reach all four edges. The optimized GIF is still written for consistent behavior whenever optimization applies. Opaque GIFs are never cropped.

### Optimize-first export

Enable `--optimize-first` or the GUI option. When transparent optimization applies, export runs in two stages:

1. Build and save `<name>_optimized.gif` from the source GIF (transparency detection, union crop, palette encoding, timing and loop preservation).
2. Reopen the saved optimized GIF and decode its frames to the selected image format. Those frames become the exported array and the `frames` manifest entries.

The exported images therefore reflect the optimized GIF: cropped size, palette colors, actual frame count, per-frame timing, and disposal. Identical consecutive frames merged during optimization yield fewer images, with the combined duration on the merged frame. The manifest records `export.pipeline: "optimize_first"` and `export.frame_source: "optimized_gif"`.

If optimization cannot apply (an opaque GIF or fully transparent frames), no optimized GIF is written and the exporter falls back to the original GIF. The manifest records `export.pipeline: "optimize_first"` with `export.frame_source: "source_gif"`.

### GIF re-encoding notes

- Exported frame files are fully composed RGBA frames, not raw GIF disposal patches; semi-transparency and transparent interior holes are preserved.
- Optimized GIFs use a per-frame palette of up to 255 opaque colors plus one transparent index, with disposal method `2` so each cropped frame is independent. Pillow may merge consecutive visually identical frames and add their durations; the manifest reports the actual frame count, merge flag, total duration, and byte size.
- GIF timing has centisecond precision. Direct mode keeps the source's decoded millisecond durations; optimize-first mode keeps the durations stored in the optimized GIF.
- In direct mode, the optimized GIF is palette-based and may differ slightly in color from the RGBA frame files; use the frame files as the color reference. In optimize-first mode, the frame files are decoded from the optimized GIF and match it.
- The option only removes transparent canvas margins. It does not resize the animation, redraw or interpolate frames, or remove opaque backgrounds.

## Tests

```powershell
python -m unittest discover -s tests -v
```

## Author

Created and maintained by **Datanya**.

## License

[MIT License](LICENSE) © 2026 Datanya

---

# GIF转逐帧图像文件阵列导出及透明底GIF自动检测裁剪空间最优化

**作者：Datanya**

这是一个 Python 桌面与命令行工具，可将 GIF 动画导出为有序的逐帧图像阵列。它还能自动检测带透明区域的 GIF，将所有帧裁剪到可见像素的并集外接框，并写出优化后的动态 GIF；在“先优化后导出”模式下，导出的帧来自该优化 GIF。界面和运行提示支持英文、简体中文和繁体中文。

## 功能

- **逐帧有序导出：** 先将每一帧完整合成为 RGBA 图像，再保存为单独的图像文件；默认使用无损 PNG，也支持 WebP 和 TIFF。
- **帧数组清单：** 同时生成 JSON 清单，按顺序记录 `frames` 帧数组、各帧尺寸、持续时间和处置方式，以及优化详情。
- **透明底 GIF 自动检测与裁剪：** 检测真实透明像素，对全部帧计算统一的可见像素并集外接框，裁去透明留白，并写出 `<名称>_optimized.gif`。
- **先优化后导出：** 先生成优化后的 GIF，再从该 GIF 解码并导出逐帧图像，保留其调色板颜色、时间信息和合并后的帧数。
- **批量输入：** 可添加单个 GIF 或递归扫描文件夹；同名文件自动使用带编号的输出目录，避免互相覆盖。
- **安全写入：** 默认不覆盖已有结果；失败或取消不会留下半成品导出目录。
- **多语言界面：** 图形界面和运行提示支持英文、简体中文和繁体中文。

## 环境要求

- Python 3.10 或更高版本
- Pillow 10.0.0 或更高版本（`pip install -r requirements.txt`）
- 图形界面需要 Tkinter（Windows 和 macOS 的官方 Python 安装包通常已自带；Linux 可安装 `python3-tk`）

## 安装

```powershell
git clone "https://github.com/Datanya-mim/GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.git"
cd "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer"
python -m pip install -r requirements.txt
```

## 图形界面

不带参数运行脚本即可打开界面：

```powershell
python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py"
```

1. 点击 **Add GIFs...** 添加一个或多个 GIF，或点击 **Add folder...** 递归扫描文件夹内的 `.gif` 文件。
2. 选择或保留建议的 **Output folder**，并选择 **PNG**、**WebP** 或 **TIFF**。
3. 如需透明底自动检测与裁剪，勾选 **Auto-detect transparent GIFs and crop to the visible-pixel union (also writes an optimized GIF)**。
4. 如需先优化再导出，勾选 **Optimize first, then export frames from the optimized GIF (implies transparent optimization)**。
5. 点击 **Export frames**。进度、单个文件的结果和优化详情会显示在活动日志中。

**Overwrite existing output folders** 默认不勾选；未勾选时会自动创建 `<名称>_frames_2`、`<名称>_frames_3` 等新目录，而不会覆盖已有结果。

使用标题栏右侧的 **Language** 选择器，可立即在 English、简体中文和繁體中文之间切换。界面、状态信息、对话框和活动日志会同步更新，已添加的文件和导出选项不会丢失。

## 命令行

命令行需要提供一个或多个 GIF 文件或文件夹，并使用 `-o` 或 `--output` 指定输出根目录。不带参数或使用 `--gui` 会打开图形界面。

```powershell
python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs\walk.gif" -o "C:\GIFs\exported"

python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs" -o "C:\GIFs\exported" --optimize-transparent

python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs" -o "C:\GIFs\exported" --optimize-first

python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs" -o "C:\GIFs\exported" --language zh-CN

python "GIF-to-Frame-Image-Array-Exporter-and-Transparent-GIF-Auto-Crop-Optimizer.py" "C:\GIFs" -o "C:\GIFs\exported" --format webp --overwrite
```

### 参数

| 参数 | 说明 |
| --- | --- |
| `inputs` | 一个或多个 GIF 文件或文件夹。文件夹会被递归扫描，`.gif` 扩展名不区分大小写。 |
| `-o`、`--output OUTPUT` | 输出根目录，命令行导出时必填。 |
| `-f`、`--format {png,webp,tiff}` | 逐帧图像格式，默认 `png`。 |
| `--optimize-transparent` | 检测透明 GIF，裁剪到可见像素并集外接框，并写出优化后的动态 GIF。默认关闭。 |
| `--optimize-first` | 先优化 GIF，再从优化后的 GIF 解码并导出逐帧图像。隐含启用 `--optimize-transparent`。 |
| `--language {en,zh-CN,zh-TW}` | 图形界面和运行提示的语言：英文（`en`）、简体中文（`zh-CN`）或繁体中文（`zh-TW`）。默认 `en`；不提供输入路径时，以指定语言打开图形界面。 |
| `--overwrite` | 覆盖已存在的同名 `<名称>_frames` 目录，而不是自动添加序号后缀。 |
| `--gui` | 打开图形界面。 |
| `--version` | 显示版本和作者。 |
| `-h`、`--help` | 显示帮助信息并退出。 |

命令行会为每个 GIF 输出一行结果，并在最后给出汇总。退出码：全部成功为 `0`，任一 GIF 失败为 `1`，用法或批处理级错误为 `2`。损坏文件只记为失败，其余文件继续处理。

扫描文件夹输入时，输出根目录下已有的导出文件夹（`<名称>_frames`、带编号的 `<名称>_frames_N` 及 `.gif-export-*` 临时目录）会被忽略。输出根目录可以是输入文件夹本身、其父目录或子目录，都不会重复导入已生成的 GIF。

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

仅当启用透明优化、检测到透明像素，并且至少存在一个非透明像素时，才会写出 `walk_optimized.gif`。帧序号从 `0001` 开始，超过四位数时自动扩位；单个 GIF 的全部输出都位于其 `<名称>_frames` 目录中。

启用“先优化后导出”且优化实际生效时，每张 `walk_frame_*.png`（或 WebP、TIFF）都是从 `walk_optimized.gif` 解码得到的，因此逐帧图像与优化 GIF 一致。连续且完全相同的帧被 GIF 编码器合并后，只导出一张图像并使用合并后的持续时长。默认的直接导出模式则从原始 GIF 导出帧。

每个 GIF 的导出都是事务式的：逐帧图像、可选的优化 GIF 和清单会先写入临时目录，全部成功后再整体重命名为最终目录。失败或取消的 GIF 不会留下半成品目标目录；若存在覆盖目标，也仅在新结果准备完成后才替换。

## 帧数组清单

每个 `<名称>_frames.json` 使用 `"schema": "gif-frame-array/v1"`，字段分为以下几组：

| 字段 | 含义 |
| --- | --- |
| `generator.name`、`generator.version`、`generator.author` | 生成器元数据。 |
| `source.file`、`source.width`、`source.height`、`source.frame_count` | 源 GIF 文件名、逻辑画布尺寸和实际解码帧数。 |
| `source.loop`、`source.duration_ms` | 循环次数（`0` 表示无限循环）与源帧总时长。 |
| `source.has_transparency`、`source.all_transparent` | 是否存在 alpha 小于 255 的合成像素，以及是否所有帧都完全透明。 |
| `export.format`、`export.width`、`export.height`、`export.frame_count` | 导出图像格式、导出尺寸和导出帧数。 |
| `export.pipeline` | 默认直接导出为 `direct`；请求“先优化后导出”时为 `optimize_first`。 |
| `export.frame_source` | 帧来自原始 GIF 时为 `source_gif`；来自优化 GIF 时为 `optimized_gif`。 |
| `optimization.requested`、`optimization.applied` | 是否请求了优化，以及是否实际应用并集外接框裁剪。 |
| `optimization.status`、`optimization.reason` | 优化状态与稳定的机器可读原因（见下表）。 |
| `optimization.detected_bbox`、`optimization.output_bbox` | 所有帧中 alpha 大于 0 的像素并集外接框 `[左, 上, 右, 下]`（全透明时为 `null`），以及实际应用的裁剪框（未裁剪时为 `null`）；右、下坐标不含。 |
| `optimization.saved_pixels_per_frame`、`optimization.saved_percent` | 每帧减少的画布面积及减少的百分比。这是面积指标，不是文件大小指标。 |
| `optimization.optimized_gif`、`optimization.optimized_gif_bytes` | 优化 GIF 的文件名和字节数，未生成时为 `null`。 |
| `optimization.optimized_gif_frame_count`、`optimization.optimized_gif_frames_merged`、`optimization.optimized_gif_duration_ms` | 优化 GIF 实际存入的帧数、是否合并了相同帧，以及实际总时长。 |
| `frames[]` | 按顺序排列的帧数组，每项对应一张导出的图像。 |
| `frames[].index`、`frames[].file` | 从 1 开始的帧序号，以及相对于 `<名称>_frames` 的文件名。 |
| `frames[].duration_ms`、`frames[].width`、`frames[].height`、`frames[].source_disposal` | 实际作为帧来源的 GIF 中该帧的时长、导出尺寸和处置方式。 |

`frames` 数组是权威的帧顺序；文件名中包含相同的补零序号。

## 透明底 GIF 自动检测与裁剪

透明优化**默认关闭**，可在每次导出时单独启用：

1. 将每一帧解码并合成为完整的 RGBA 图像。
2. 根据合成后的真实像素判断透明度：任一像素的 alpha 小于 255，即认为存在透明区域。
3. 跳过完全透明的帧；对其余每帧计算 alpha 大于 0 的像素外接框，再对全部帧取并集。
4. 所有帧统一裁剪到这一个并集外接框，保持帧与帧之间的相对位置不变。
5. 以所选格式保存裁剪后的 RGBA 逐帧图像。
6. 当透明 GIF 具有可用的外接框时，另外写出 `<名称>_optimized.gif`，保留源帧时长与循环次数。

并集是对全部帧计算的；如果单独裁剪每一帧，不同帧的可见区域大小和位置会导致动画抖动或错位。

| 状态 | 是否应用裁剪 | 逐帧图像 | 优化 GIF | 原因标识 |
| --- | --- | --- | --- | --- |
| `disabled` | 否 | 保持原画布 | 不生成 | `option_disabled` |
| `not_applicable` | 否 | 保持原画布 | 不生成 | `no_transparent_pixels` |
| `skipped` | 否 | 保持原画布，全透明 | 不生成 | `all_frames_transparent` |
| `cropped` | 是 | 裁剪到并集外接框 | 生成 | `transparent_padding_removed` |
| `canvas_unchanged` | 是 | 并集框等于完整画布，尺寸不变 | 生成 | `no_canvas_margin_to_remove` |

`canvas_unchanged` 表示 GIF 确实带透明区域且优化已执行，但可见像素已经触及四边，画布无法再缩小；此时仍会写出优化 GIF，使优化适用时的结果保持一致。完全不透明的 GIF 不会被裁剪。

### 先优化后导出

通过 `--optimize-first` 或图形界面选项启用。当透明优化适用时，导出分为两个阶段：

1. 从源 GIF 生成并保存 `<名称>_optimized.gif`，完成透明检测、并集裁剪、调色板编码以及时长与循环次数保留。
2. 重新打开刚保存的优化 GIF，将其帧解码为所选图像格式；这些帧构成导出的帧数组和 `frames` 清单条目。

因此导出的图像会反映优化 GIF 的实际结果：裁剪后的尺寸、调色板颜色、实际帧数、每帧时长和处置方式。若连续且完全相同的帧在优化时被合并，导出的图像数量会减少，合并帧使用相加后的时长。清单记录 `export.pipeline: "optimize_first"` 和 `export.frame_source: "optimized_gif"`。

若优化不适用（GIF 不透明或所有帧都完全透明），则不会写出优化 GIF，并回退到从原始 GIF 导出帧；清单记录 `export.pipeline: "optimize_first"` 和 `export.frame_source: "source_gif"`。

### GIF 重编码说明

- 导出的帧文件是完整合成后的 RGBA 画面，并非 GIF 的局部更新块；半透明像素和内部透明孔洞都会保留。
- 优化 GIF 使用每帧最多 255 种不透明颜色加 1 个透明索引的调色板，并统一使用处置方式 `2`，使每个裁剪后的帧彼此独立。Pillow 可能合并连续且视觉完全相同的帧并累加时长；清单会记录实际帧数、合并标记、总时长和字节数。
- GIF 时间精度为百分之一秒。直接模式保留源 GIF 解码得到的毫秒时长；先优化后导出模式保留优化 GIF 中实际存入的时长。
- 直接模式下，优化 GIF 为调色板图像，颜色可能与 RGBA 逐帧图像略有差异，请以逐帧图像作为颜色参考；先优化后导出模式下的逐帧图像解码自优化 GIF，因此与其一致。
- 该选项只裁去透明画布边缘留白，不会缩放动画、重绘或插值生成帧，也不会移除不透明背景。

## 测试

```powershell
python -m unittest discover -s tests -v
```

## 作者

本项目由 **Datanya** 创建和维护。

## 许可证

[MIT License](LICENSE) © 2026 Datanya
