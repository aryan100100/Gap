#!/bin/bash
# =============================================================================
# Gap Analyzer — Deployment script
#
# Builds and pushes the Docker image to ECR, then writes the image URI to S3.
# CDK deployment is handled separately by the TcaAiPlatformCdk repo.
#
# Usage:
#   ./deploy.sh                  → deploy to dev (default)
#   ./deploy.sh --stage uat      → deploy to uat
#
# REQUIRES:
#   AWS_PROFILE=tca-dev (or equivalent credentials in environment)
# =============================================================================

set -e

# ── Parse arguments ───────────────────────────────────────────────────────────
STAGE="dev"

while [[ $# -gt 0 ]]; do
    case $1 in
        --stage) STAGE="$2"; shift 2 ;;
        *)       echo "Unknown argument: $1"; exit 1 ;;
    esac
done

AWS_REGION="ap-south-1"
ECR_REPO="tca-ai-gap-analyzer-${STAGE}-${AWS_REGION}"
CF_PRE_DEPLOY_STACK="TcaAiPreDeploymentInfraStack-${STAGE}-${AWS_REGION}"
S3_IMAGE_KEY="ecs-artifacts/gap-analyzer-service/image.txt"

GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

log()     { echo -e "${BLUE}[deploy]${NC} $1"; }
success() { echo -e "${GREEN}[done]${NC} $1"; }

# ── Step 1: Get ECR URI ───────────────────────────────────────────────────────
log "Fetching ECR URI..."
ECR_URI=$(aws ecr describe-repositories \
    --repository-names "$ECR_REPO" \
    --region "$AWS_REGION" \
    --query "repositories[0].repositoryUri" \
    --output text)
log "ECR URI: $ECR_URI"

# ── Step 2: Get S3 deployment bucket ─────────────────────────────────────────
log "Fetching deployment bucket from CloudFormation..."
DEPLOYMENT_BUCKET=$(aws cloudformation describe-stacks \
    --stack-name "$CF_PRE_DEPLOY_STACK" \
    --region "$AWS_REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='DeploymentBucketName'].OutputValue" \
    --output text)
log "Deployment bucket: $DEPLOYMENT_BUCKET"

# ── Step 3: Build Docker image ────────────────────────────────────────────────
GIT_SHA=$(git rev-parse --short HEAD 2>/dev/null || echo "manual-$(date +%s)")
FULL_IMAGE_URI="${ECR_URI}:${GIT_SHA}"
log "Image tag: $GIT_SHA"

if aws ecr describe-images \
    --repository-name "$ECR_REPO" \
    --image-ids imageTag="$GIT_SHA" \
    --region "$AWS_REGION" &>/dev/null; then
    success "Image $GIT_SHA already exists in ECR — skipping build and push."
else
    log "Logging into ECR..."
    aws ecr get-login-password --region "$AWS_REGION" \
        | docker login --username AWS --password-stdin "$ECR_URI"

    log "Building Docker image..."
    docker build -t "gap-analyzer:${GIT_SHA}" "$(dirname "$0")"

    log "Pushing image to ECR as ${FULL_IMAGE_URI}..."
    docker tag "gap-analyzer:${GIT_SHA}" "$FULL_IMAGE_URI"
    docker push "$FULL_IMAGE_URI"
    success "Docker image pushed."
fi

# ── Step 4 & 5: Write image URI to S3 ────────────────────────────────────────
log "Writing image URI to s3://${DEPLOYMENT_BUCKET}/${S3_IMAGE_KEY}..."
echo -n "$FULL_IMAGE_URI" | aws s3 cp - "s3://${DEPLOYMENT_BUCKET}/${S3_IMAGE_KEY}"
success "Image URI written to S3."

echo ""
echo "================================================================"
echo " Build complete! (stage: ${STAGE})"
echo ""
echo " Image: ${FULL_IMAGE_URI}"
echo " S3:    s3://${DEPLOYMENT_BUCKET}/${S3_IMAGE_KEY}"
echo ""
echo " To deploy: run 'cdk deploy TcaAiGapAnalyzerStack-${STAGE}'"
echo " from the TcaAiPlatformCdk repo."
echo "================================================================"
