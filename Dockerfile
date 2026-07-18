FROM python:3.12-slim AS runtime
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PORT=8080 BOOKLAB_DATA=/tmp/booklab.json
WORKDIR /app
RUN addgroup --system app && adduser --system --ingroup app --uid 10001 app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY booklab booklab
COPY labs labs
COPY static static
COPY artifacts/recorded-feedback.json artifacts/recorded-feedback.json
RUN mkdir -p /app/data && chown -R app:app /app
USER 10001
EXPOSE 8080
CMD ["sh","-c","uvicorn booklab.api:app --host 0.0.0.0 --port ${PORT:-8080}"]
