# Dockerfile for Supply Chain Inventory Rebalancer OpenM Environment
# Deploy to Hugging Face Spaces with: openm push

FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    git \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY models.py .
COPY environment.py .
COPY env_wrapper.py .
COPY run_episode_demo.py .
COPY inference.py .

# Expose port for Gradio web interface
EXPOSE 7860

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "from env_wrapper import SupplyChainTextEnv; env = SupplyChainTextEnv(); env.reset()" || exit 1

# Default command: run inference server
CMD ["python", "inference.py"]
