# 雨停以前

校园外景及室内外完整版的场景、渲染与音效。

## 使用方法

使用 Blender 5.3 打开 `output/雨停以前/雨停以前.blend` 或 `雨停以前_室内外完整版.blend`。原外景和楼内外音轨分别在 `制作/` 和 `室内篇制作/`。

在根目录运行 `blender -b --factory-startup -P scripts/rain_school/build.py -- save` 可搭建外景。室内试算可用 `blender -b output/雨停以前/雨停以前_室内外完整版.blend -P scripts/rain_school/interior_run.py -- test`。建模、声音、合成及检查脚本见 `scripts/rain_school/`。需 Blender 自带 Python、NumPy，后期按脚本使用 FFmpeg。`vendor/blender/` 收录所需检查模块。未留单独的线性试渲图。

## 归档范围

已修复两份工程内嵌 PNG 的文件名文本块校验和，像素数据保持原样。两个可编辑工程均保留，镜头序列需重新渲染。不含视频、渲染帧序列、日志、虚拟环境、已安装的包和可再生缓存。

## 许可与素材

[MIT 许可](LICENSE)适用于本项目的原创代码。分发代码时请保留版权和许可全文。

两套校园场景由 `scripts/rain_school/` 中的脚本建模，打包的五张不同剧照来自场景渲染。两条环境声由 `sound.py` 和 `in_sound.py` 合成。工程、剧照和音轨未另授 MIT 许可。合成节点引用 Blender 5.3 随附的 `compositing_nodes_essentials.blend`，安装位置不同时可能需要重新定位。

`vendor/blender/` 中的辅助脚本来自 [Scenario Blender](https://github.com/scenario-labs/skills/tree/main/skills/dcc/blender)，© 2026 Scenario Inc.，随附[原始 MIT 许可](vendor/blender/LICENSE)。
