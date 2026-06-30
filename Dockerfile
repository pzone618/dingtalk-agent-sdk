# 使用 Debian 作为基础镜像
FROM debian:bullseye-slim

# 从官方镜像复制 uv 二进制
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

# 设置工作目录
WORKDIR /app

# 设置环境变量
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    # uv 使用清华镜像源加速依赖下载
    UV_INDEX_URL=https://pypi.tuna.tsinghua.edu.cn/simple \
    # 让 uv 自动下载并管理 Python 解释器
    UV_PYTHON_INSTALL_DIR=/opt/uv/python \
    # 把项目虚拟环境固定到镜像内
    UV_PROJECT_ENVIRONMENT=/opt/venv

# 安装系统依赖（部分包的可选 C 扩展编译需要）
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# 先复制依赖声明，利用层缓存
COPY pyproject.toml uv.lock ./

# 按 lock 文件安装依赖（不安装项目本身）
RUN uv sync --frozen --no-install-project --no-dev

# 复制项目文件
COPY . .

# 创建必要的目录
RUN mkdir -p static/resource logs

# 暴露端口
EXPOSE 8000

# 设置启动命令
CMD ["uv", "run", "--frozen", "--no-dev", "python", "main.py"]
