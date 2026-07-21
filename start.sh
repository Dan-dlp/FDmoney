#!/bin/bash
# FDmoney 一键启动脚本
# 使用: bash start.sh

echo "💰 FDmoney v0.3.0 启动中..."
echo ""

# 启动后端
echo "⏳ 启动后端 (端口 8000)..."
cd "$(dirname "$0")"
python backend/server.py &
BACKEND_PID=$!
sleep 2

# 启动前端
echo "⏳ 启动前端 (端口 5173)..."
cd frontend
npx vite --host &
FRONTEND_PID=$!
sleep 3

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ✅ FDmoney 已启动"
echo "  📊 前端: http://localhost:5173"
echo "  🔌 后端: http://localhost:8000"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "按 Ctrl+C 停止所有服务"

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; echo '已停止'" EXIT
wait
