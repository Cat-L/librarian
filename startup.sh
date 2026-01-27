#!/bin/bash

# Librarian 一键启动脚本
# 启动所有微服务和后端服务

set -e

echo "==================================="
echo "  Librarian Startup Script"
echo "==================================="

# 检查必要的环境变量文件
check_env_files() {
    local missing=0
    
    if [ ! -f "ai_services/video_splitter/.env" ]; then
        echo "❌ Missing: ai_services/video_splitter/.env"
        echo "   Please copy from .env.example and configure"
        missing=1
    fi
    
    if [ ! -f "ai_services/vision_analyzer/.env" ]; then
        echo "❌ Missing: ai_services/vision_analyzer/.env"
        echo "   Please copy from .env.example and configure"
        missing=1
    fi
    
    if [ ! -f "ai_services/data_archiver/.env" ]; then
        echo "❌ Missing: ai_services/data_archiver/.env"
        echo "   Please copy from .env.example and configure"
        missing=1
    fi
    
    if [ ! -f "backend/.env" ]; then
        echo "❌ Missing: backend/.env"
        echo "   Please copy from .env.example and configure"
        missing=1
    fi
    
    if [ $missing -eq 1 ]; then
        echo ""
        echo "Please create missing .env files before starting services"
        exit 1
    fi
    
    echo "✅ All .env files found"
}

# 检查依赖
check_dependencies() {
    echo ""
    echo "Checking dependencies..."
    
    if ! command -v uv &> /dev/null; then
        echo "❌ UV not found. Please install: pip install uv"
        exit 1
    fi
    echo "✅ UV found"
    
    if ! command -v node &> /dev/null; then
        echo "❌ Node.js not found. Please install Node.js"
        exit 1
    fi
    echo "✅ Node.js found"
    
    if ! command -v npm &> /dev/null; then
        echo "❌ npm not found. Please install npm"
        exit 1
    fi
    echo "✅ npm found"
}

# 检查基础设施
check_infrastructure() {
    echo ""
    echo "Checking infrastructure..."
    
    # Check Redis
    if ! nc -z localhost 6379 2>/dev/null; then
        echo "❌ Redis not running on port 6379"
        exit 1
    fi
    echo "✅ Redis running"
    
    # Check MySQL
    if ! nc -z localhost 3306 2>/dev/null; then
        echo "❌ MySQL not running on port 3306"
        exit 1
    fi
    echo "✅ MySQL running"
    
    # Check Milvus
    if ! nc -z localhost 19530 2>/dev/null; then
        echo "❌ Milvus not running on port 19530"
        exit 1
    fi
    echo "✅ Milvus running"
}

# 安装依赖
install_dependencies() {
    echo ""
    echo "Installing dependencies..."
    
    # Python dependencies
    echo "Installing Python dependencies with UV..."
    cd ai_services
    uv sync
    cd ..
    echo "✅ Python dependencies installed"
    
    # Node.js dependencies
    if [ ! -d "backend/node_modules" ]; then
        echo "Installing Node.js dependencies..."
        cd backend
        npm install
        cd ..
        echo "✅ Node.js dependencies installed"
    else
        echo "✅ Node.js dependencies already installed"
    fi
}

# 启动服务
start_services() {
    echo ""
    echo "==================================="
    echo "  Starting Services"
    echo "==================================="
    
    # 创建日志目录
    mkdir -p logs
    
    # 启动 video_splitter API
    echo "Starting video_splitter API (port 8000)..."
    cd ai_services/video_splitter
    uv run python api.py > ../../logs/video_splitter_api.log 2>&1 &
    echo $! > ../../logs/video_splitter_api.pid
    cd ../..
    
    # 启动 video_splitter Consumer
    echo "Starting video_splitter Consumer..."
    cd ai_services/video_splitter
    uv run python consumer.py > ../../logs/video_splitter_consumer.log 2>&1 &
    echo $! > ../../logs/video_splitter_consumer.pid
    cd ../..
    
    # 启动 vision_analyzer API
    echo "Starting vision_analyzer API (port 8001)..."
    cd ai_services/vision_analyzer
    uv run python api.py > ../../logs/vision_analyzer_api.log 2>&1 &
    echo $! > ../../logs/vision_analyzer_api.pid
    cd ../..
    
    # 启动 vision_analyzer Consumer
    echo "Starting vision_analyzer Consumer..."
    cd ai_services/vision_analyzer
    uv run python consumer.py > ../../logs/vision_analyzer_consumer.log 2>&1 &
    echo $! > ../../logs/vision_analyzer_consumer.pid
    cd ../..
    
    # 启动 data_archiver API
    echo "Starting data_archiver API (port 8002)..."
    cd ai_services/data_archiver
    uv run python api.py > ../../logs/data_archiver_api.log 2>&1 &
    echo $! > ../../logs/data_archiver_api.pid
    cd ../..
    
    # 启动 data_archiver Consumer
    echo "Starting data_archiver Consumer..."
    cd ai_services/data_archiver
    uv run python consumer.py > ../../logs/data_archiver_consumer.log 2>&1 &
    echo $! > ../../logs/data_archiver_consumer.pid
    cd ../..
    
    # 等待 Python 服务启动
    sleep 5
    
    # 启动 MidwayJS 后端
    echo "Starting MidwayJS backend (port 7001)..."
    cd backend
    npm run dev > ../logs/backend.log 2>&1 &
    echo $! > ../logs/backend.pid
    cd ..
    
    echo ""
    echo "==================================="
    echo "  All Services Started"
    echo "==================================="
    echo ""
    echo "Service Status:"
    echo "  - video_splitter API:      http://localhost:8000"
    echo "  - vision_analyzer API:     http://localhost:8001"
    echo "  - data_archiver API:       http://localhost:8002"
    echo "  - MidwayJS Backend:        http://localhost:7001"
    echo ""
    echo "Log files in: ./logs/"
    echo "PID files in: ./logs/"
    echo ""
    echo "To stop all services: ./shutdown.sh"
    echo ""
}

# 主流程
main() {
    check_env_files
    check_dependencies
    check_infrastructure
    install_dependencies
    start_services
}

main
