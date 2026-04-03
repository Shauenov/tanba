FROM python:3.12-slim
WORKDIR /app

EXPOSE 8000
ENV HOME=/app
RUN addgroup --system app && adduser --system app && chown -R app:app /app

RUN apt-get update && apt-get install -y --no-install-recommends curl build-essential g++ gcc libgl1 libglib2.0-0 && rm -rf /var/lib/apt/lists/*

COPY ./requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --upgrade -r /app/requirements.txt

USER app
COPY --chown=app:app ./ /app

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
