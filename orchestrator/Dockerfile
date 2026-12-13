# ATHAR orchestrator (LangGraph multi-agent workflow) with the real agents, the ML model and Agents 3/4.
# Build context = repository root:  docker build -f orchestrator/Dockerfile -t athar-orchestrator .
FROM python:3.12-slim
WORKDIR /srv
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 NAJDA_ML_DIR=/srv/ml ATHAR_AGENTS_DIR=/srv/agents
COPY orchestrator/requirements.txt orch-requirements.txt
COPY ml/requirements.txt ml-requirements.txt
COPY agents/requirements.txt agents-requirements.txt
RUN pip install --no-cache-dir --extra-index-url https://download.pytorch.org/whl/cpu torch \
 && pip install --no-cache-dir -r orch-requirements.txt -r ml-requirements.txt -r agents-requirements.txt
COPY ml/ ./ml/
COPY agents/agent3_support_planner ./agents/agent3_support_planner
COPY agents/agent4_expert_matcher ./agents/agent4_expert_matcher
COPY orchestrator/ ./orchestrator/
WORKDIR /srv/orchestrator
EXPOSE 8001
CMD ["uvicorn", "api:app", "--host", "0.0.0.0", "--port", "8001"]
