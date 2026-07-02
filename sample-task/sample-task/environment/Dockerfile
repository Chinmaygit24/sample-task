FROM python:3.12-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends curl && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY environment/requirements.txt /workspace/environment/requirements.txt
RUN pip install --no-cache-dir -r /workspace/environment/requirements.txt

COPY environment/ /workspace/environment/
COPY tests/ /workspace/tests/
COPY solution/ /workspace/solution/
COPY instruction.md /workspace/instruction.md

RUN chmod +x /workspace/tests/test.sh /workspace/solution/solve.sh

CMD ["bash", "tests/test.sh"]
