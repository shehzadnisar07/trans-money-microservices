FROM eclipse-temurin:25-jdk AS builder
WORKDIR /build
COPY . .
RUN sed -i 's/\r$//' mvnw && chmod +x mvnw && ./mvnw -B clean package -DskipTests

FROM eclipse-temurin:25-jre
WORKDIR /app
COPY --from=builder /build/target/*.jar ./app.jar
ENV JAVA_TOOL_OPTIONS="-Xms128m -Xmx320m -XX:+UseSerialGC"
EXPOSE 8080
CMD ["java", "-jar", "/app/app.jar"]
