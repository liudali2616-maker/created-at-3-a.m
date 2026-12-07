# syntax=docker/dockerfile:1

# ---------- 管理端 H5 构建 ----------
FROM node:22-alpine AS console-build
WORKDIR /web
COPY Gleaned_Shadows_Admin/package*.json ./
RUN npm install --no-audit --no-fund
COPY Gleaned_Shadows_Admin/ ./
RUN npm run build:h5

# ---------- 后端构建 ----------
FROM maven:3.9-eclipse-temurin-25 AS server-build
WORKDIR /build
COPY gleaned-shadows-server/pom.xml ./
COPY gleaned-shadows-server/gs-common/pom.xml gs-common/pom.xml
COPY gleaned-shadows-server/gs-domain/pom.xml gs-domain/pom.xml
COPY gleaned-shadows-server/gs-application/pom.xml gs-application/pom.xml
COPY gleaned-shadows-server/gs-infrastructure/pom.xml gs-infrastructure/pom.xml
COPY gleaned-shadows-server/gs-interfaces/pom.xml gs-interfaces/pom.xml
COPY gleaned-shadows-server/gs-bootstrap/pom.xml gs-bootstrap/pom.xml
RUN mvn -q -B -DskipTests dependency:go-offline
COPY gleaned-shadows-server/ ./
RUN mvn -q -B -DskipTests package

# ---------- 运行镜像：后端 ----------
FROM eclipse-temurin:25-jre AS server
WORKDIR /app
ENV TZ=Asia/Shanghai \
    JAVA_OPTS="-Xms256m -Xmx768m -XX:+UseG1GC"
COPY --from=server-build /build/gs-bootstrap/target/gs-bootstrap-1.0.0-SNAPSHOT.jar app.jar
EXPOSE 8080
ENTRYPOINT ["sh", "-c", "java $JAVA_OPTS -jar app.jar --server.port=8080"]

# ---------- 运行镜像：Nginx + 管理端静态 ----------
FROM nginx:1.27-alpine AS console
COPY gleaned-shadows-server/deploy/nginx.conf /etc/nginx/nginx.conf
COPY --from=console-build /web/dist/build/h5 /usr/share/nginx/html/console
EXPOSE 80
