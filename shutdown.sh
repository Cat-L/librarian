#!/bin/bash

# Librarian 一键关闭脚本
# 停止所有微服务和后端服务

set -e

echo "==================================="
echo "  Librarian Shutdown Script"
echo "==================================="

# 停止服务
stop_service() {
    local name=$1
    local pid_file="logs/${name}.pid"
    
    if [ -f "$pid_file" ]; then
        local pid=$(cat "$pid_file")
        if ps -p $pid > /dev/null 2>&1; then
            echo "Stopping $name (PID: $pid)..."
            kill $pid
            rm "$pid_file"
            echo "✅ $name stopped"
        else
            echo "⚠️  $name not running (stale PID file)"
            rm "$pid_file"
        fi
    else
        echo "⚠️  $name PID file not found"
    fi
}

# 停止所有服务
stop_all_services() {
    stop_service "video_splitter_api"
    stop_service "video_splitter_consumer"
    stop_service "vision_analyzer_api"
    stop_service "vision_analyzer_consumer"
    stop_service "data_archiver_api"
    stop_service "data_archiver_consumer"
    stop_service "backend"
}

# 主流程
main() {
    if [ ! -d "logs" ]; then
        echo "No logs directory found. Services may not be running."
        exit 0
    fi
    
    stop_all_services
    
    echo ""
    echo "==================================="
    echo "  All Services Stopped"
    echo "==================================="
}

main
