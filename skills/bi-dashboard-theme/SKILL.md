---
name: bi-dashboard-theme
description: 浅色 BI 数据看板主题（某教育品牌 通用看板风）。生成任何 HTML 看板、报表、周报、数据对比页、汇报页时必读：统一配色（冷灰白底/纯白卡片/蓝紫绿橙四色/砖红涨/绿跌）、卡片、表格、徽章与"红涨绿跌但不表好坏"语义。触发词：看板、报表、周报、月报、数据页、对比表、复盘页、HTML 交付、汇报页、dashboard、KPI。
argument-hint: "[用途说明]"
---

# bi-dashboard-theme · 浅色 BI 数据看板主题

> 用户 2026-11-23 指定：以后所有 HTML 看板/报表/数据对比页都用这套格式生成。
> 色板从「周环比/月环比看板 · cz 指标体系」截图逐像素提取，与业务看板视觉一致。

## 0. 什么时候用

- 生成任何 HTML 数据页、对比表、周报/月报、复盘页、看板 → **必读本 skill，先套色板再写内容**。
- 与 `build-dashboard`（交互看板结构）配合：结构听它的，颜色听本 skill 的。
- 纯 PPT / Word 不强制；只要产出 HTML 数据页，一律本主题。

## 1. 色彩系统（完整色板，直接用）

### 基础面
| 用途 | 色值 | 说明 |
|---|---|---|
| 页面背景 | `#F5F9FA` | 冷灰白，**禁用暖灰 `#F6F5F1`** |
| 卡片 / 面板 | `#FFFFFF` | 纯白，1px 边框，**不做重阴影** |
| 边框 / 分隔线 | `#DFE4E8` | 卡片边、表头底线 |
| 行分隔线 | `#ECF1F3` | 表格行间、图例底线 |
| 主文字 | `#2B3035` | 冷深灰，**不用纯黑** |
| 次文字 | `#4E565C` | 说明、正文 |
| 弱文字 | `#8A9298` | 表头、注释 |
| 最弱文字 | `#9AA4AB` | 水印级提示、stamp |

### 数据四色（图表系列，≤2 色同图，多系列最多 4 色）
蓝 `#497FD9` · 紫 `#7E69C6` · 绿 `#4BAF7D` · 琥珀橙 `#F2A940`

### 语义色（涨跌 / 状态）
| 用途 | 前景字 | 浅色底（徽章/标签底） | 深字（底上文字） |
|---|---|---|---|
| 涨 / 警示 / 恶化 | `#BA4B51`（砖红） | `#FFE3E1` | `#A43A40` |
| 跌 / 达标 / 变好 | `#358A62`（绿，`#4BAF7D` 加深版，白底可读） | `#E3F4EA` | `#24724B` |
| 中性 / 待观察 | `#A97B12`（琥珀） | `#FEF3DF` | `#8D6516` |
| 信息 / 链接 | `#497FD9` | `#E0EFFF` | `#1D5BB0` |

- 警示框（口径提醒类）：底 `#FEF3DF`、边 `#EEDFC0`、左边 3px `#A97B12`、字 `#7A5A13`。
- 表格高亮列底色 `#F4F9FB`（冷调），行 hover `#F7FAFB`。
- **红＝数值上升，绿＝数值下降（国内习惯），不代表好坏**——下降是坏事也标绿，页面需一句话注明。

## 2. 版式规范

- 卡片：白底、`border:1px solid #DFE4E8`、圆角 `11px`、内边距 `20-24px`；**阴影可有可无，有则极浅**。
- 无重投影、无渐变、无毛玻璃大面积使用；分区靠"白卡 + 细分隔线"。
- 表格：首列左对齐，数值列右对齐 + `font-variant-numeric: tabular-nums`；表头 12px 弱灰；主读数列加浅底高亮。
- 徽章：胶囊圆角（`border-radius:20px`，`padding:2px 9px`，11.5px 字），只许用三套浅色底。
- 字体栈：`"PingFang SC","Microsoft YaHei","微软雅黑","Hiragino Sans GB","Source Han Sans SC","Noto Sans CJK SC",-apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,sans-serif`。
- 数字一律 `tabular-nums`；人民币金额用 ¥；标题 20–26px，正文 13–14px。

## 3. 交付必带（用户既有规范，缺一不可）

1. 全页 `contenteditable`（默认开）+ 工具栏：编辑开关 / 打印 PDF / 导出 HTML / 恢复上次编辑 / 还原初始。
2. 编辑自动暂存 localStorage（**只存不自动载入**，恢复按钮手动读）。
3. 数据驱动：数据放在脚本顶部常量（如 `METRICS`/`WEEKS`），改数字即重绘。
4. 零外链；不用 CSS `:has()`；Windows 浏览器中文字体多层兜底（上面字体栈已含）。
5. 日期与口径声明放页首或页尾，注明数据来源与取值窗口。

## 4. 最小骨架（复制即用）

```html
<!DOCTYPE html>
<html lang="zh-CN">
<head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<style>
:root{--bg:#F5F9FA;--card:#FFFFFF;--line:#DFE4E8;--line2:#ECF1F3;
  --ink:#2B3035;--ink2:#4E565C;--mut:#8A9298;--mut2:#9AA4AB;
  --up:#BA4B51;--dn:#358A62;--warn:#A97B12;--warnbg:#FEF3DF;}
*{box-sizing:border-box;}
body{margin:0;background:var(--bg);color:var(--ink);font-size:14px;line-height:1.6;
  font-family:"PingFang SC","Microsoft YaHei","微软雅黑","Hiragino Sans GB","Source Han Sans SC","Noto Sans CJK SC",-apple-system,BlinkMacSystemFont,"Helvetica Neue",Arial,sans-serif;}
.wrap{max-width:1080px;margin:0 auto;padding:26px 22px 64px;}
.card{background:var(--card);border:1px solid var(--line);border-radius:11px;padding:20px 22px;margin-bottom:18px;}
table{width:100%;border-collapse:collapse;font-size:13.5px;}
thead th{text-align:right;font-weight:600;color:var(--mut);font-size:12px;padding:9px 12px;border-bottom:1px solid var(--line);}
thead th:first-child{text-align:left;}
tbody td{padding:11px 12px;border-bottom:1px solid var(--line2);text-align:right;font-variant-numeric:tabular-nums;}
tbody td:first-child{text-align:left;font-variant-numeric:normal;color:var(--ink2);}
tbody tr:hover td{background:#F7FAFB;}
.up{color:var(--up);}.dn{color:var(--dn);}
.bdg{display:inline-block;font-size:11.5px;padding:2px 9px;border-radius:20px;font-weight:500;white-space:nowrap;}
.bdg.r{background:#FFE3E1;color:#A43A40;}
.bdg.g{background:#E3F4EA;color:#24724B;}
.bdg.a{background:#FEF3DF;color:#8D6516;}
.bdg.n{background:#F1F4F6;color:#6E767D;}
.note{background:var(--warnbg);border:1px solid #EEDFC0;border-left:3px solid var(--warn);border-radius:8px;padding:11px 15px;font-size:12.5px;color:#7A5A13;}
</style></head>
<body><div class="wrap" id="doc" contenteditable="true">
  <!-- 内容：卡片 + 表格 + 徽章，见 examples/ -->
</div></body></html>
```

## 5. 数据系列色使用规则

- 单指标趋势 → 蓝 `#497FD9`。
- 两条线对比 → 蓝 + 琥珀橙（或蓝 + 紫），**绿留给"跌/变好"语义，别拿去做系列色**。
- 四系列 → 蓝紫绿橙顺序。
- 面积/条形填充：主色 `opacity 0.06–0.16` 或浅色底同系（蓝→`#E0EFFF`、橙→`#FEF3DF`、红→`#FFE3E1`）。

## 6. 交付前自检

- [ ] 背景是 `#F5F9FA` 不是暖灰；文字无纯黑
- [ ] 涨 `#BA4B51` / 跌 `#358A62`，页面有一句「颜色不代表好坏」注
- [ ] 徽章只用三套浅色底；卡片白底细边框无重阴影
- [ ] 有工具栏 + 自动暂存 + 数据在脚本顶部
- [ ] 渲染验证过（Chrome headless：`"/Applications/Google Chrome.app/Contents/MacOS/Google Chrome" --headless --disable-gpu --screenshot=/tmp/s.png --window-size=1100,1400 URL`，再用 PIL 抽像素核对色值）

## 7. 参考样例

`examples/过程指标三周对照_11-02至11-22.html` —— 2026-11-23 定稿版：单表横向三周对照 + 徽章 + 口径提醒，全套用本主题。新页面照它改。
