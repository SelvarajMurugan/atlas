# Developer/demo image. Use your organization's approved mirror and locked image digests in production.
FROM node:22-bookworm-slim AS ui
WORKDIR /build/frontend
COPY frontend/package.json ./
RUN npm install --ignore-scripts --no-audit --no-fund
COPY frontend/ ./
RUN npm run build
WORKDIR /build/worker
COPY workers/typescript/package.json ./
RUN npm install --ignore-scripts --no-audit --no-fund

FROM maven:3.9-eclipse-temurin-21 AS api
WORKDIR /build/backend
COPY backend/pom.xml ./
COPY backend/src ./src
COPY --from=ui /build/frontend/dist/ ./src/main/resources/static/
RUN mvn -B -ntp verify

FROM eclipse-temurin:21-jdk-jammy
RUN apt-get update && apt-get install -y --no-install-recommends python3 nodejs git ca-certificates && rm -rf /var/lib/apt/lists/* && useradd -m -u 10001 -s /usr/sbin/nologin atlas
WORKDIR /app
COPY --from=api /build/backend/target/atlas-enterprise-2.0.0.jar /app/atlas.jar
COPY workers/java/JavaAst.java /app/workers/java/
COPY workers/v4/ /app/workers/v4/
RUN javac -d /app/workers/java/classes /app/workers/java/JavaAst.java /app/workers/v4/JavaFacts.java
COPY workers/atlas_resolver.py workers/v4_engine.py /app/workers/
COPY workers/typescript/analyze.cjs /app/workers/typescript/
COPY --from=ui /build/worker/node_modules/ /app/workers/typescript/node_modules/
COPY sample-repositories/ /app/sample-repositories/
COPY v4-fixtures/ /app/v4-fixtures/
COPY demo/scenarios.json demo/runtime.json /app/demo/
RUN mkdir -p /app/state && chown -R 10001:10001 /app/state
USER 10001:10001
ENV ATLAS_ROOT=/app ATLAS_STATE_DIR=/app/state JAVA_TOOL_OPTIONS="-XX:MaxRAMPercentage=65"
EXPOSE 8080
ENTRYPOINT ["java","-jar","/app/atlas.jar"]
