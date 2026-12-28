# Build from the repository's top folder: docker build -f app/Dockerfile -t faith .
FROM python:3.13-slim
# pdftotext reads a referral packet on this computer
RUN apt-get update && apt-get install -y --no-install-recommends poppler-utils && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home faith
WORKDIR /srv
COPY app/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --chmod=u=rwX,go=rX app/faith ./app/faith
COPY --chmod=u=rwX,go=rX app/casework ./app/casework
# The scorer's counts, and never the scorer or the key it reads. They decide which kinds of flag may interrupt (HH-671)
COPY --chmod=u=rwX,go=rX app/scorer/results.csv ./app/scorer/results.csv
COPY --chmod=u=rwX,go=rX registers/DATA-CONTRACTS.csv registers/VISIT-TYPES.csv registers/SKILLED-NEEDS.csv registers/SOURCES.csv registers/PROTECTIONS.csv registers/FLAGS.csv registers/REQUIREMENTS.csv ./registers/
# Three folders of made-up data. The answer key and the exam never go in the package.
COPY --chmod=u=rwX,go=rX data/made-up-agency/agency ./data/made-up-agency/agency
COPY --chmod=u=rwX,go=rX data/made-up-agency/patients ./data/made-up-agency/patients
COPY --chmod=u=rwX,go=rX data/made-up-agency/operations ./data/made-up-agency/operations
# The one folder that has to be kept: each agency's logins and keys
RUN mkdir /data && chown faith /data
USER faith
WORKDIR /srv/app
ENV FAITH_HOME=/data
ENV FAITH_LISTEN=0.0.0.0 PYTHONUNBUFFERED=1
# Working out 1,000 patients takes a lot of memory for a moment. This gives it back afterward
ENV MALLOC_ARENA_MAX=2 MALLOC_TRIM_THRESHOLD_=65536
EXPOSE 8080
CMD ["python", "-m", "faith.serve"]
