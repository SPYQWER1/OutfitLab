# OutfitLab · 服装风格素材库

一个本地优先、可复现的服装素材筛选工具。以衣物剪裁、单品和设计细节进行筛选，不评价穿着者。使用已有服装目录的文字描述，进行可解释的多标签排序；不需要上传图片、不调用第三方模型、不重新下载视频。

## 快速使用

浏览公开演示：[docs/index.html](docs/index.html)。在本机打开 HTML 即可（演示为原创矢量服装图，不是真实素材库）。

Python 3.10+，初筛无需安装依赖。X 工作台的 SQLite 目录表及代表图可通过下面的命令读取：

    python outfitlab.py select --db "PATH/workbench.db" --images "PATH/服装整理" --limit 200

如果两个项目在同一父目录，Windows 下也可双击 start_local.bat。

打开生成的 local/index.html，搜索、过滤、查看服装图、标记入选或排除，并下载筛选记录。目录读取是只读的；源文件不移动、不修改。候选仅为文本标签排序，尚未进行图像识别或人工质量审核。标签规则在 RULES 中可调整。

## 数据与公开发行

- local/ 内含本机路径及私人候选清单，不应提交至 GitHub；不包含在仓库。
- 明确同意再分发、仅含服装且人工检查过的图才能进入发布包。筛选状态不是公开授权。
- 每图需另行提供人工授权审查记录：id、sha256、review=approved、garment_only=true、redistribution_confirmed=true、license、evidence，以及 CC BY 类许可证要求的 attribution。evidence 留在本地审查记录，不复制到公共数据。
- 支持 CC0-1.0、CC-BY-4.0、CC-BY-SA-4.0；不能确认权利的图片一律跳过。对人物照片、原视频、私人来源、身份信息不进行公开导出。请确认署名、相容许可和具体发布范围；只有具备授权才可上传。
- 数据导出需要 Pillow（python -m pip install Pillow），用全新输出目录：

      python outfitlab.py export --approvals local/approvals.json --out exports/release-v1

  导出会验证文件哈希并去除嵌入图片的原始元数据，仅生成重新编码后的 PNG、许可、署名与风格标签。导出包仍需要最后人工审核，不会自动上传。

代码采用 MIT License。docs/demo 的原创示意图采用 CC0-1.0。外部数据的授权独立于本项目代码的许可证。
