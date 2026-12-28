# The public demo, or a store of your own. No GPU is needed here: Patram runs elsewhere, or its saved replies are used.
#   docker build -t dawa-rok .
#   docker run -p 7860:7860 dawa-rok                                             the public demo, no key needed
#   docker run -p 7860:7860 -e DAWAROK_DEMO=0 -v dawarok:/data -e PATRAM_API_URL=... dawa-rok      a store of your own
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
ENV TZ=Asia/Kolkata PYTHONUNBUFFERED=1 DAWAROK_DEMO=1 DAWAROK_DATA=/data
RUN useradd -m -u 1000 app && mkdir /data && chown app /data
WORKDIR /srv
COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY common.py 1_get_list.py 3_read_bills.py ./
COPY app app
COPY data data
COPY bills/dev bills/dev
COPY bills/practice bills/practice
COPY bills/eval_practice bills/eval_practice
COPY reads/app reads/app
COPY reads/pretend reads/pretend
COPY --from=web /web/dist web/dist
USER app
RUN python -c "from app import visitors; visitors.prepare()"
EXPOSE 7860
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-7860} --proxy-headers --forwarded-allow-ips='*'"]
