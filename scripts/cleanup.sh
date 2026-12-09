#!/bin/bash
set -e

BUCKET="lab4-farbatiuk"
TABLE="lab4-items"
QUEUE="lab4-dlq"
LAYER="common-ingest-layer"
POLICY_NAME="lab4-least-privilege-policy"
REGION="us-east-1"
ACCOUNT_ID="480709847732"

echo "1. Очищення та видалення бакета S3..."
aws s3 rm "s3://${BUCKET}" --recursive || true
aws s3api delete-bucket --bucket "${BUCKET}" --region "${REGION}" || true

echo "2. Видалення таблиці DynamoDB..."
aws dynamodb delete-table --table-name "${TABLE}" --region "${REGION}" || true

echo "3. Видалення черги SQS..."
QUEUE_URL=$(aws sqs get-queue-url --queue-name "${QUEUE}" --region "${REGION}" --query QueueUrl --output text 2>/dev/null || true)
if [ -n "$QUEUE_URL" ]; then
  aws sqs delete-queue --queue-url "${QUEUE_URL}" --region "${REGION}"
fi

echo "4. Видалення функцій Lambda та шару..."
aws lambda delete-function --function-name ingest-json-fn --region "${REGION}" || true
aws lambda delete-function --function-name ingest-csv-fn --region "${REGION}" || true
aws lambda delete-layer-version --layer-name "${LAYER}" --version-number 1 --region "${REGION}" || true

echo "5. Видалення CloudWatch Alarms та Log Groups..."
aws cloudwatch delete-alarms --alarm-names lab4-lambda-errors lab4-dlq-messages --region "${REGION}" || true
aws logs delete-log-group --log-group-name /aws/lambda/ingest-json-fn --region "${REGION}" || true
aws logs delete-log-group --log-group-name /aws/lambda/ingest-csv-fn --region "${REGION}" || true

echo "Прибирання завершено! Не забудьте вручну від'єднати та видалити роль/політику IAM у консолі."
