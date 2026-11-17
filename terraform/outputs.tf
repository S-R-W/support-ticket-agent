output "ecr_repository_url" {
  value       = aws_ecr_repository.app.repository_url
  description = "Push the container image here before apply"
}

output "api_endpoint" {
  value       = aws_apigatewayv2_api.http.api_endpoint
  description = "HTTP API base URL"
}

output "lambda_name" {
  value = aws_lambda_function.api.function_name
}

output "cloudwatch_log_group" {
  value = aws_cloudwatch_log_group.lambda.name
}

output "aws_account_id_resolved" {
  value = data.aws_caller_identity.current.account_id
}
