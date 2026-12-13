# Agent 2 plan drafter (LangGraph + Gemini) as a small service for the platform API workflow.
# docker build -t athar-agent2 agents/agent2_plan_drafter
FROM python:3.12-slim
WORKDIR /app
COPY . .
RUN pip install --no-cache-dir -e . \
 && useradd --create-home appuser && chown -R appuser /app
USER appuser
EXPOSE 8002
CMD ["uvicorn", "agent2.main:app", "--host", "0.0.0.0", "--port", "8002"]
