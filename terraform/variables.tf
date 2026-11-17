variable "aws_region" {
  type        = string
  description = "AWS region for the deploy"
  default     = "us-east-1"
}

variable "aws_account_id" {
  type        = string
  description = "AWS account id guardrail"
  default     = "776326570678"
}

variable "project_name" {
  type        = string
  description = "Name prefix for resources"
  default     = "support-agent"
}

variable "image_tag" {
  type        = string
  description = "Container image tag in ECR"
  default     = "latest"
}

variable "bedrock_model_id" {
  type        = string
  description = "Bedrock model id the Lambda may invoke"
  default     = "anthropic.claude-3-5-sonnet-20241022-v2:0"
}
