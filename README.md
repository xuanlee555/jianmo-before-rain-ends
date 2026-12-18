# 雨停以前

校园外景及室内外完整版的场景、渲染与音效。

## 使用方法

使用 Blender 5.3 打开 `output/雨停以前/雨停以前.blend` 或 `雨停以前_室内外完整版.blend`。原外景和楼内外音轨分别在 `制作/` 和 `室内篇制作/`。

在根目录运行 `blender -b --factory-startup -P scripts/rain_school/build.py -- save` 可搭建外景。室内试算可用 `blender -b output/雨停以前/雨停以前_室内外完整版.blend -P scripts/rain_school/interior_run.py -- test`。建模、声音、合成及检查脚本见 `scripts/rain_school/`。需 Blender 自带 Python、NumPy，后期按脚本使用 FFmpeg。`vendor/blender/` 收录所需检查模块。未留单独的线性试渲图。

## 归档范围

两个可编辑工程均保留，镜头序列需重新渲染。不含视频、渲染帧序列、日志、虚拟环境、已安装的包和可再生缓存。
