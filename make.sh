#!/bin/bash

# 定义项目根目录（当前目录）
PROJECT_ROOT=$(pwd)

echo "开始初始化 LLM PDF 转换项目..."

# 1. 创建必要的文件夹
echo "创建文件夹结构..."
mkdir -p input    # 存放待处理 PDF
mkdir -p output   # 存放转换后的 TXT
mkdir -p locks    # 存放进程锁文件

# 2. 创建 Python 脚本文件（如果不存在则创建空文件）
echo "初始化脚本文件..."
touch worker.py
touch manager.py

# 3. 创建一个简单的 .gitignore (防止上传大文件或密钥)
echo "创建 .gitignore..."
cat <<EOF > .gitignore
*.pdf
*.txt
*.tmp
*.lock
__pycache__/
.env
EOF

# 4. 检查并提示 API 密钥配置
if [ ! -f .env ]; then
    echo "创建 .env 模板文件..."
    echo "ARK_API_KEY=你的API密钥" > .env
    echo "ARK_BASE_URL=https://ark.cn-beijing.volces.com/api/v3" >> .env
fi

echo "------------------------------------------------"
echo "✅ 初始化完成！"
echo "项目目录结构如下："
ls -R | grep ":$" | sed -e 's/:$//' -e 's/[^-][^\/]*\//--/g' -e 's/^/ /' -e 's/-/|/'
echo "------------------------------------------------"
echo "下一步建议："
echo "1. 将你的 PDF 文件放入 ./input 目录"
echo "2. 在 worker.py 中填入你的 API 配置"
echo "3. 运行 python manager.py 开始转换"