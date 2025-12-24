FROM archlinux:latest

RUN pacman -Syu --noconfirm \
    python \
    python-fastapi \
    uvicorn \
    pciutils \
    && pacman -Scc --noconfirm

WORKDIR /app
COPY app /app/app

ENV RYZEN_DB_PATH=/data/app.db

EXPOSE 8000
CMD ["python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
