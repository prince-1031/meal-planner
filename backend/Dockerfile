FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1
WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY alembic.ini .
COPY migrations ./migrations
RUN groupadd --gid 10001 mealweek \
    && useradd --uid 10001 --gid 10001 --no-create-home mealweek \
    && install -d -o mealweek -g mealweek /var/lib/mealweek /app/app/static/uploads/recipes \
    && chown mealweek:mealweek /app/app/static/uploads

USER mealweek
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
