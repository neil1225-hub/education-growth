#!/usr/bin/env bash
# 短视频爆款分析+文案仿制 流水线 —— 隔离环境一键安装 (Linux / macOS)
# 用法: bash setup_env.sh
set -e
SKILL_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SKILL_DIR"

PY="${PYTHON:-python3}"
if ! command -v "$PY" >/dev/null 2>&1; then
  PY=python
fi

VENV="$SKILL_DIR/.venv"
if [ ! -d "$VENV" ]; then
  echo ">> 创建隔离 venv: $VENV"
  "$PY" -m venv "$VENV"
fi

VENV_PY="$VENV/bin/python"
echo ">> 安装依赖 (requirements.txt)"
"$VENV_PY" -m pip install --upgrade pip
"$VENV_PY" -m pip install -r requirements.txt

echo ""
echo "✅ 安装完成。运行脚本时请用该环境的 python："
echo "   $VENV_PY scripts/analyze_local_video.py <视频> --out <输出>"
echo "   $VENV_PY scripts/gen_report.py --batch <输出> --out <输出> --force-reportlab"
echo "   $VENV_PY scripts/build_qianchuan_docx.py --json <脚本.json> --out <输出>"
echo ""
echo "⚠️ ASR 模型：首次运行 faster-whisper 会自动从 HuggingFace 下载 small 模型(约460MB)。"
echo "   若环境无法访问 HuggingFace，请先在可联网机器跑一次缓存，再设 HF_HUB_OFFLINE=1 离线运行。"
