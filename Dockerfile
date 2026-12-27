FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt constraints.txt .
RUN pip install --no-cache-dir -r requirements.txt -c constraints.txt
COPY . .
RUN mkdir -p /app/storage && useradd -m genie && chown -R genie:genie /app
USER genie
ENV PORT=8000 TWIGGY_DB=/app/storage/twiggy.sqlite3
EXPOSE 8000
CMD ["sh","-c","exec uvicorn twiggy.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
