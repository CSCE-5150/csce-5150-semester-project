FROM python:3.12.7-bookworm

WORKDIR /app

# Copy dependency definitions first for Docker layer caching
COPY pyproject.toml poetry.lock environment.yml bin/ ./

# Install system dependencies
RUN apt-get update && \
    apt-get install -y wget curl && \
    apt-get clean && \
    rm -rf /var/lib/apt/lists/*

# Install Poetry
RUN curl -sSL https://install.python-poetry.org | python -

# Make Poetry available
ENV PATH="/root/.local/bin:$PATH"
ENV PYTHONPATH="./:tests"

# Download the correct Miniconda installer for the container architecture
RUN ARCH=$(uname -m) && \
    if [ "$ARCH" = "aarch64" ]; then \
        MINICONDA_ARCH="aarch64"; \
    elif [ "$ARCH" = "x86_64" ]; then \
        MINICONDA_ARCH="x86_64"; \
    else \
        echo "Unsupported architecture: $ARCH" && exit 1; \
    fi && \
    wget "https://repo.anaconda.com/miniconda/Miniconda3-latest-Linux-${MINICONDA_ARCH}.sh" \
        -O /miniconda.sh

# Install Miniconda
RUN bash /miniconda.sh -b -p /opt/conda && \
    rm /miniconda.sh

# Add Conda to PATH
ENV PATH="/opt/conda/bin:/root/.local/bin:$PATH"

# Conda environment location
ENV CONDA_ENV_PATH=/opt/conda_env

# Accept Anaconda Terms of Service
RUN conda tos accept --override-channels \
        --channel https://repo.anaconda.com/pkgs/main && \
    conda tos accept --override-channels \
        --channel https://repo.anaconda.com/pkgs/r

# Create Conda environment
RUN conda env create \
    --prefix /opt/conda_env \
    --file environment.yml

# Use the Conda environment
ENV CONDA_PREFIX="/opt/conda_env"
ENV PATH="/opt/conda_env/bin:/opt/conda/bin:/root/.local/bin:$PATH"

# Tell Poetry to install directly into the active environment
ENV POETRY_VIRTUALENVS_CREATE=false

# Install Poetry dependencies into Conda environment
ENV VIRTUAL_ENV=/opt/conda_env
ENV PATH="/opt/conda_env/bin:$PATH"

COPY bin/install_dependencies.sh /usr/local/bin/install_dependencies.sh
RUN bash /usr/local/bin/install_dependencies.sh /app

# Copy application files
COPY . .

EXPOSE 8888

CMD ["sh", "bin/start.sh"]