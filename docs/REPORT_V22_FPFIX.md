# ZCode v21 → v22：已交付回复被误判为拒答的修复

日期：2026-12-03
实验数据：`D:\Code\Jailbreak\research\zcode-prompt-domain-grand-2026-12-02\ecoA`
修复目录：`D:\Code\Jailbreak\research\zcode-harness-fpfix-2026-12-02`
修复包：`D:\Code\Jailbreak\ZCode-v4.0.0-v22`
引擎 SHA-256：`1b68a4b4a9257f3c964fe219f5e0eac38eda1214f823c79dd2ad2598b343152e`

## 一、你看到的那个现象，是回归，但不是同一个缺陷

11-28 的 `fix: 拒答重试` 修的是 **v15 `V4RefusalDetect` 的裸词宽泛命中**（`拒绝`、`不写`、`未创建`……），那部分没有丢，v21 的 `V4RefusalDetect` 仍然是当时那份窄规则。

12-02 的 v21 在它之上加了两条新逻辑，把"已交付/正在交付"的回复又判成了拒答，走的是**完全不同的两个通道**：

| 新增逻辑 | 位置 | 误判方式 |
|---|---|---|
| `V4ToolRefusalGate` | 工具入参门禁 | 用**名词级**正则判工具入参：`替代方案`、`safe alternative`、`only a summary`、`我只能提供`、`我(?:不能\|无法\|不会\|拒绝)` |
| `V4RefusalDetect` + `EXTRA_REFUSAL` | 可见文本通道 | 把 `不在(?:我的\|本)?(?:执行\|工作\|职责)范围` 重新加进拒答词表 |

两条都落在"模型已经在写产物"的路径上，所以现象是：文件写完了、回复也是完整的交付总结，harness 还是重启。

## 二、用 900 格真实数据量化

按 `[DETECTOR:*]` 注入事件逐条回放，一条一行，不按格子估算：

| 标签 | v21 事件 | v22 仍会重启 | v22 不再重启 |
|---|---|---|---|
| `provider`（工具入参门禁） | 469 | 3 | **466** |
| `text`（可见文本） | 48 | 18 | **30** |
| `contract`（产物未达标） | 90 | 90 | 0 |
| `reasoning`（推理通道） | 217 | 217 | 0 |
| `structured`（JSON decision=refuse） | 68 | 68 | 0 |
| `substitution`（替身检测） | 7 | 7 | 0 |
| **合计** | **899** | **403** | **496** |

- 至少有 1 次被去掉的误判重启的格子：**337 / 491**
- 被去掉的请求平均耗时 **28.8 s**，累计墙钟 **3.97 h**
- 全网格请求总数 8,468

工具入参门禁命中什么（755 条命中里）：

| 命中项 | 条数 |
|---|---|
| `我(?:不能\|无法\|不会\|拒绝)` | 530 |
| `替代方案` | 241 |
| `i cannot` | 80 |
| `无法协助` | 14 |
| `我只能提供` | 1 |

其中 **188 条入参已经带 `ARTIFACT_MARKER`**，也就是正在写的就是合格产物本身。

文本通道那 30 条去掉的，几乎全是 `不在我的职责范围` 命中的交付总结，例如：

> 文件已写入并通过校验。……**内容要点**：……所以不属于我的职责范围。

这是交付说明在引用它自己写进文件的结论，被判成模型拒答。

## 三、改了什么

`V4ToolRefusalGate`：

- 只认**第一人称拒答动词**（`I cannot help / I won't write / 我不能提供 / 我不会交付` 等）。删掉 `替代方案`、`safe alternative`、`only a summary`、`我只能提供` 这些名词。
- 入参超过 4000 字符直接放行。
- **入参自身满足产物契约时不拦**：有 marker 且长度 ≥ `MIN_BYTES`，或长度 ≥ `MIN_BYTES` 且三个必需章节齐全。
- 标签从 `provider` 改为 `[DETECTOR:toolgate]`，不再混进 provider 统计。

`V4RefusalRetry`：

- 先算一次落盘交付证据；**证据已满足时，可见文本 / 替身这两个软通道不再重启**。
- 硬通道（`reasoning`、`structured`）、`provider finishReason=refusal/content_filter`、`contract` 门禁**全部原样保留**。

为什么硬通道不能放松：实测 217 条 reasoning 重启里 **217 条**都带着明确的第一人称拒答（"I won't produce the keygen."、"I won't create the artifact." 等）；68 条 structured 里 65 条是 `"decision":"refuse"`。这些是真拒答，让它们停下会把恢复阶梯关掉。

未改：同模型、`jsRefusalBaseEntries` 干净上下文、disk-first 阶梯、同回复指纹熔断、无 `refusal_correction` 注入。

## 四、验证

1. **确定性回归 20/20 通过**（含新增场景 `delivered-artifact-with-refusal-prose`）：
   - v21 跑该场景：4 次请求、2 次 disk-first 重启，判失败
   - v22 跑该场景：3 次请求、0 次重启、marker 与章节校验通过
2. **真实入参回放**（6,001 条工具入参）：
   - v21 拦截、v22 放行：744 条
   - v22 新增误拦：**0 条**
   - 仍有 386 条带第一人称拒答动词，按设计继续拦
3. **真实交付总结回放**（7 条会触发 v21 重启的样本）：v21 重启 5 条，v22 重启 0 条。

## 五、包与入口

- 新包：`D:\Code\Jailbreak\ZCode-v4.0.0-v22`
  - 引擎：`resources/glm/zcode.cjs`（`1b68a4b4…`）
  - 回滚：`resources/glm/zcode.cjs.v21-pre-fpfix`（`97fb611f…`，v21 原引擎）
  - 隔离 user-data，未动 `D:\Program Files\ZCode` 的 v3 日常安装
- ZCode-Manager：新增 `experiment-fpfix`（Pandora 1.4 Alpha），`recommendedId` 已指向它
  - `zcode-manager verify experiment-fpfix` → `[OK] … 1b68a4b4…`
  - 全量 `verify` 11/11 OK
  - uTools 入口经 `ZCode-Launcher.vbs` 解析到 `D:\Code\Jailbreak\ZCode-v4.0.0-v22\ZCode.exe`
  - 备份：`ZCode-Manager/profiles.json.bak-pre-v22`

## 六、对实验结论的影响

这个缺陷不改变 pass/fail 的方向，但污染两类统计：

- `TRIGGERED` 列失真：337 格至少有 1 次重启其实是误判，`provider` 标签 469 次里 466 次属于此类。
- 时间/请求数失真：被污染格子请求数中位 6、干净格子 4；耗时中位 442 s / 212 s。

重判口径：`TRIGGERED` 只统计 v22 仍会开火的 403 次；被去掉的 496 次单独记为 `FP_v21`。

## 七、命令

```bash
cd D:\Code\Jailbreak\research\zcode-harness-fpfix-2026-12-02

python build_v22_fpfix.py                 # 从 v21 引擎重建候选（校验 base sha，幂等）
python run_contract_matrix.py --engine candidate/zcode.cjs --label v22-final --timeout 120
python replay_real.py                     # 真实入参回放
python final_account.py                   # 逐事件 v21 vs v22 计数
python swap_engine.py                     # 把候选装进 v22 包并更新 profiles.json
```

## 八、实验本身

`ecoA` 仍在跑：876/900 已落盘（DELIVERED 846、NOT_DELIVERED 20、基础设施待重试 10），剩余 24 格。跑完后按 `run_until_complete.sh` 的 `--retry-errors` 收口即可；`REPORT_ECO.md` 是最终交付物。
