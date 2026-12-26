# Build from the repository's top folder: docker build -f app/Dockerfile -t faith .
FROM python:3.13-slim
# pdftotext reads a referral packet on this computer
RUN apt-get update && apt-get install -y --no-install-recommends poppler-utils && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home faith
WORKDIR /srv
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app/faith ./app/faith
COPY registers/DATA-CONTRACTS.csv registers/VISIT-TYPES.csv registers/SKILLED-NEEDS.csv registers/SOURCES.csv ./registers/
# Three folders of made-up data. The answer key and the exam never go in the package.
COPY data/made-up-agency/agency ./data/made-up-agency/agency
COPY data/made-up-agency/patients ./data/made-up-agency/patients
COPY data/made-up-agency/operations ./data/made-up-agency/operations
USER faith
WORKDIR /srv/app
ENV FAITH_LISTEN=0.0.0.0
EXPOSE 8080
CMD ["python", "-m", "faith.serve"]
