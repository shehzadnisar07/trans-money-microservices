#!/usr/bin/env bash
set -e

JVM_OPTS="${JVM_OPTS:--Xms128m -Xmx320m -XX:+UseSerialGC}"

echo "Starting TransMoney backend microservices..."

java $JVM_OPTS -jar /app/auth-service.jar &
java $JVM_OPTS -jar /app/account-service.jar &
java $JVM_OPTS -jar /app/transaction-service.jar &
java $JVM_OPTS -jar /app/fraud-detection-service.jar &
java $JVM_OPTS -jar /app/notification-service.jar &

# Give internal services a few seconds to bind their ports before gateway starts
sleep 8

echo "Starting api-gateway on port ${PORT:-7860}..."
exec java $JVM_OPTS -jar /app/api-gateway.jar
