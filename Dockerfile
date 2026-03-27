# 电力行业文章分析系统 - Docker配置
FROM python:3.9-slim

# 设置工作目录
WORKDIR /app

# 安装系统依赖
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    curl \
    && rm -rf /var/lib/apt/lists/*

# 复制Python依赖文件
COPY requirements.txt .

# 安装Python依赖
RUN pip install --no-cache-dir -r requirements.txt

# 复制后端代码
COPY power_system_backend_fixed.py .
COPY power_importance_rank.py .
COPY power_scoring_criteria.txt .

# 复制前端文件
COPY frontend/ ./frontend/

# 复制示例数据
COPY csv_folder/ ./csv_folder/

# 创建数据目录
RUN mkdir -p /app/data/uploads /app/data/results

# 设置环境变量
ENV FLASK_APP=power_system_backend_fixed.py
ENV FLASK_ENV=production
ENV PYTHONPATH=/app

# 暴露端口
EXPOSE 5000

# 启动命令
CMD ["python", "power_system_backend_fixed.py"]
