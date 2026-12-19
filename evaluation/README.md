# 语义评测记录

50 组新编虚构短文，五类各 10 对。每对一条风险句和一条对照句。模型只接收单条原文，不接收标注。源文件在 32bbe10 冻结，按规范化全文与 281 条旧文本和知识卡核对，未发现整句重复。未检查语义近似或训练数据重合。样本已经参与开发，不能用于独立盲测宣传。

在仓库根目录运行 python evaluation/run.py ../新回归.json，需同级 MingJian-Bench-v0.3。文件名须未使用。默认不调用云端。hits 统计有本地提示或有待核实语义线索的正例。category_hits 仅统计归类正确的语句关系或保留的模型线索。意见待定和复核未完成不算语义命中。false_alarms 是对照句出现提示的数量。以上不评价解释是否完整。

首次基线两条触发，其中冠军入住误触销量提醒。新增上下句关系检查后类别命中 41/50，对照提示 0/50。隐含承诺仍漏 5 条。旧营销集仍命中 105/118。

cf7d89b 以第 6、11、29 组实测，三组正反例共六条，16 次调用。正例两条保留，只有手机兼容一条分类完全一致。面试营隐含承诺被归为因果跳跃，书桌归因被复核驳回。对照句中手机试用说明误报。使用 d35b5fa 运行 python evaluation/replay.py ../语义六条实测.json ../新回放.json 可复查旧响应在该版的处理。后续版本加入了本地语句关系检查，回放结果可能改变。离线回放无法验证新提示词，真实调用需重新授权。
## 图片鉴伪候选评测
沿用 OpenFake core test 0–179 的开发样本，新增 180–239 共 60 张只用于验证。各图统一缩至长边最多 1800，短边小于 256 跳过，仍计入总样本。RAIW 要求原样和 JPEG75 稳定一致。PE Tiny 和 ResNet-50 均以原样、JPEG75 较低的生成类分值为准。压缩相关提示单独记录。使用现有阈值 0.95，另验证开发样本上的 PE Tiny 0.94 候选。若新增验证组没有提高检出数量，或任一组新增真实图误报，则不切换。第三模型增加耗时和包体，单独评估。分值不可作为真伪概率。

从仓库根目录执行，参数为图像缓存目录及新的结果路径。验证目录需有 fresh180.csv，列为 index、label、sha256。评测使用本机开发环境及已校验的三份权重，便携版不要求携带候选权重。

    python evaluation/cache_check.py ../../work/evalimg
    python evaluation/image_models.py ../../work/evalimg ../../work/dev.jsonl
    python evaluation/image_models.py ../../work/evalimg ../../work/validation.jsonl --fresh
    python evaluation/binary_check.py ../../work/evalimg ../../work/binary240.jsonl
    python evaluation/compare_models.py ../../work/dev.jsonl ../../work/validation.jsonl ../comparison.json ../../work/binary240.jsonl

另外单列 RAIW 原生 synthetic_detected，要求两次均为真，比较该信号与既有方案的并集，切换条件相同。使用 python evaluation/binary_check.py ../../work/evalimg ../../work/binary240.jsonl。该分支独立评估，不能把来源分类与二分类当作两个独立模型。

数据源为 [OpenFake](https://huggingface.co/datasets/ComplexDataLab/OpenFake)。新增清单保留哈希和标签，不分发图片。校验工具仅在本机缺图时下载并核对 SHA-256。开发样本沿用 studio 中三份 openfake 清单。候选 [imdet 模型](https://huggingface.co/Deckard618/imdet) 的权重摘要见 studio/detector.py。模型输入为 OpenFake 数据服务提供的版本，部分图像可能已经被转码。按索引切分、按哈希排除完全重复的文件，未排除同场景近似内容，无法验证模型训练集重叠。

耗时统计从已解码图片开始，包含每个模型必要的预处理、JPEG 重编码及双版本推理，RAIW 在满足条件时另运行 JPEG65。排除首张及跳过项。批量任务并行运行，有资源竞争，仅供本机相对比较。

执行 python evaluation/export_models.py ../../work/dev.jsonl ../../work/validation.jsonl ../../work/binary240.jsonl ../逐图.csv 可保存各版本命中及耗时。image_summary.json 为本轮汇总，image_predictions.csv 为逐图结果。current 表示 RAIW 来源稳定命中或 PE Tiny 双版本至少 0.95，binary 为 RAIW 原生合成双版本命中，binary_union 表示两种策略的并集。实验结果不参与默认提示。PE Small 两个下载地址返回 502，未获得可核验权重，未计入比较。

## 多轮本机验收
将 evaluation/scene_fixture.html 的 main 元素按浏览器原始尺寸截图保存为仓库同级的活动核验样例.png。执行 python evaluation/acceptance.py ../活动核验样例.png ../整体验收后.json。脚本使用临时 SQLite 库，调用本地规则、OCR 与图片模型，最后模拟知识库及问答不可用。记录来自服务层计时，未包括浏览器渲染和网络传输。

宣传文本来自[新疆市场监管公开通报第二、四案](https://www.samr.gov.cn/zt/ndzt/2025n/ggf/alzs/art/2025/art_856bb47eb3554a029c0f6b2af56d928b.html)。两条摘录用于核查提示覆盖，不用命中数断定违法。首次验收脚本的 pass 仅检查基础设施，修订后还要求语义核对项通过。优化前后指标应逐轮比较。

### 两条虚构广告的离线回归
在仓库根目录执行 `python evaluation/batch_pilot.py 新结果.json`，输出路径须未被占用。rule_overlaps 单独列出规则命中文字与目标、对照词的包含关系，短命中至少两字。它只用于定位漏检。targets 和 complete 只统计语义复核，纯离线时为 false 和 0。两条样本参与过规则调整，不计为独立评测。

### 双模型追加复查
在仓库根目录运行 `python evaluation/cross_review.py` 回放 240 张历史预测。可选参数为含原始 .img 文件的目录，抽取两组新增提示和曾触发合成通道的真实图，核对文件摘要并重新推理。来源匹配和 PE 单独提示保持不变。仅在两者均未提示、RAIW 两次合成检测均命中且 PE 两次均达到 0.80 时追加复查。复用开发与既有验证数据，不作新盲测。

### 固定方案新增 60 张
使用 Hugging Face ComplexDataLab/OpenFake，core test 行 240–299，按 index.img 缓存本地，摘要见 openfake_240_299.csv。仓库不分发原图。运行 `python evaluation/check_240.py 图片目录 新结果.csv`，与 checked_240.csv 对照。冻结组合规则后首次测试，同一数据源，未与前 240 张发生文件摘要重复，不保证语义独立。31 张生成图提示从 7 到 12，19 张仍漏检。29 张真实图跳过 2 张，27 张无提示。工作台与评测解码后的像素逐张一致。

运行 `python evaluation/check_shift.py 图片目录`，另加 center 参数切换中心复制。上述 60 张原图未发现精确重复块。58 张短边至少 256 的图片各在内存中平移复制 80×80 区域，要求两个 64×64 框落在源和目标内且位移准确。左上样本用于调整筛选，27→36/58，中心 54/58。仅验证未重压缩复制，不能推断真实篡改检测率。

### 压缩后近似区域定位
运行 `python evaluation/check_repeat.py 图片目录 新结果.json`。沿用 240–299 的图做定位开发回测，直接调用近似匹配模块。中心截 80×80，按原尺寸或放大到 100×100 放至右下，再对整图 JPEG 85 编码。两个框中心须分别落在对应区域，映射后横纵坐标误差均小于 5 像素。未注入的 60 张中有 2 张提示近似纹理，不能假定原图无重复设计。短边至少 256 的 58 张中原尺寸正确 30、偏离 1、未定位 27，放大正确 29、偏离 1、未定位 28。不是独立盲测，未评估旋转、外部拼接或真实篡改。

### 本地接口延迟
在仓库根目录运行 `python evaluation/latency.py cold.json` 和 `python evaluation/latency.py warm.json --warm`。需要新文件名和空闲端口 18789。脚本用临时会话库和内置图，不调用付费接口。先发文本，再测首个图片请求；单图后续 3 次和双图 3 次分别取中位数，各次独立会话。同会话换文案复用测一次。时间包含本机 HTTP 往返和落库，不含浏览器绘制。预热模式在测量前等待模型就绪。摘要覆盖 boxes、photo、flags、rules、answer。

### 新闻推理和 PDF 连续导出
从应用根目录用应用的 Python 执行 evaluation/worker_latency.py（便携版用仓库中该脚本的完整路径）。脚本按文本、图文交替两次，检查新闻分值和热图摘要稳定性。新闻计时只包含推理调用，不含 OCR、鉴伪、浏览器显示。另检查无需调用本地生成模型的排名追问，以及三个独立 PDF 的输入标记。首轮耗时受磁盘缓存影响。
