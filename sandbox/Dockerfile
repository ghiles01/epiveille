FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt ./
RUN pip install -r requirements.txt

COPY *.py ./

RUN useradd --create-home --shell /usr/sbin/nologin sandbox
USER sandbox

EXPOSE 8001

CMD ["uvicorn", "runner:app", "--host", "0.0.0.0", "--port", "8001"]
