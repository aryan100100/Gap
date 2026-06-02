#!/bin/bash
# =============================================================================
# Gap Analyzer — Deployment script
#
# Usage:
#   ./deploy.sh                       → build + push Docker + cdk deploy all stacks (dev)
#   ./deploy.sh --app                 → build + push Docker + cdk deploy GapAnalyzerStack only
#   ./deploy.sh --stage uat           → same, targeting uat
#   ./deploy.sh --app --stage uat
#
# WHY GIT SHA TAG?
#   ECR uses IMMUTABLE image tags — the same tag cannot be pushed twice.
#   Git SHA makes every image uniquely traceable to a commit.
#
# WHY image.txt IN S3?
#   TcaAiGapAnalyzerStack reads the full image URI from S3 at cdk deploy time.
#   This file is the source of truth for which exact image ECS runs.
#
# REQUIRES:
#   AWS_PROFILE=tca-dev (or equivalent credentials in environment)
#   CDK_DIR — path to TcaAiPlatformCdk repo (default: ../../TcaAiPlatformCdk)
# =============================================================================

set -e

# ── Parse arguments ───────────────────────────────────────────────────────────
STAGE="dev"
APP_ONLY=false

while [[ $# -gt 0 ]]; do
    case $1 in
        --app)    APP_ONLY=true; shift ;;
        --stage)  STAGE="$2"; shift 2 ;;
        *)        echo "Unknown argument: $1"; exit 1 ;;
    esac
done

AWS_REGION="ap-south-1"
CDK_DIR="${CDK_DIR:-$(dirname "$0")/../../TcaAiPlatformCdk}"
S3_IMAGE_KEY="ecs-artifacts/gap-analyzer-service/image.txt"

# CDK stack logical IDs (BaseStack appends -${region} to the stack name)
PRE_DEPLOY_STACK="TcaAiPreDeploymentInfraStack-${STAGE}"
VPC_STACK="TcaAiVpcStack-${STAGE}"
ALB_STACK="TcaAiGapAnalyzerAlbStack-${STAGE}"
APP_STACK="TcaAiGapAnalyzerStack-${STAGE}"

# Actual CloudFormation stack name (used for describe-stacks calls)
CF_PRE_DEPLOY_STACK="TcaAiPreDeploymentInfraStack-${STAGE}-${AWS_REGION}"
CF_APP_STACK="TcaAiGapAnalyzerStack-${STAGE}-${AWS_REGION}"

GREEN='\033[0;32m'
BLUE='\033[0;34m'
NC='\033[0m'

log()     { echo -e "${BLUE}[deploy]${NC} $1"; }
success() { echo -e "${GREEN}[done]${NC} $1"; }

get_ecr_uri() {
    aws ecr describe-repositories \
        --repository-names "tca-ai-gap-analyzer-${STAGE}-${AWS_REGION}" \
        --region "$AWS_REGION" \
        --query "repositories[0].repositoryUri" \
        --output text
}

get_deployment_bucket() {
    aws cloudformation describe-stacks \
        --stack-name "$CF_PRE_DEPLOY_STACK" \
        --region "$AWS_REGION" \
        --query "Stacks[0].Outputs[?OutputKey=='DeploymentBucketName'].OutputValue" \
        --output text
}

build_and_push() {
    local ecr_uri="$1"
    local deployment_bucket="$2"

    GIT_SHA=$(git rev-parse --short HEAD 2>/dev/null || echo "manual-$(date +%s)")
    FULL_IMAGE_URI="${ecr_uri}:${GIT_SHA}"

    log "Image tag: ${GIT_SHA}"

    if aws ecr describe-images \
        --repository-name "tca-ai-gap-analyzer-${STAGE}-${AWS_REGION}" \
        --image-ids imageTag="${GIT_SHA}" \
        --region "$AWS_REGION" &>/dev/null; then
        success "Image ${GIT_SHA} already exists in ECR — skipping build and push."
    else
        log "Logging into ECR..."
        aws ecr get-login-password --region "$AWS_REGION" \
            | docker login --username AWS --password-stdin "$ecr_uri"

        log "Building Docker image..."
        docker build -t "gap-analyzer:${GIT_SHA}" "$(dirname "$0")"

        log "Pushing image to ECR as ${FULL_IMAGE_URI}..."
        docker tag "gap-analyzer:${GIT_SHA}" "$FULL_IMAGE_URI"
        docker push "$FULL_IMAGE_URI"
        success "Docker image pushed."
    fi

    log "Writing image URI to s3://${deployment_bucket}/${S3_IMAGE_KEY}..."
    echo -n "$FULL_IMAGE_URI" | aws s3 cp - "s3://${deployment_bucket}/${S3_IMAGE_KEY}"
    success "Image URI written to S3."
}

cdk_deploy() {
    if [ ! -d "$CDK_DIR" ]; then
        echo "CDK repo not found at: $CDK_DIR"
        echo "Set CDK_DIR env var to the path of TcaAiPlatformCdk."
        exit 1
    fi
    (cd "$CDK_DIR" && npx cdk deploy "$@" --require-approval never)
}

# ── App-only mode ─────────────────────────────────────────────────────────────
if [ "$APP_ONLY" = true ]; then
    log "App-only deploy — stage: ${STAGE}"

    ECR_URI=$(get_ecr_uri)
    DEPLOYMENT_BUCKET=$(get_deployment_bucket)
    log "ECR URI: $ECR_URI | Bucket: $DEPLOYMENT_BUCKET"

    build_and_push "$ECR_URI" "$DEPLOYMENT_BUCKET"

    log "Deploying ${APP_STACK}..."
    cdk_deploy "$APP_STACK"

    success "App redeployed. ECS will pull the new image in ~1 minute."
    exit 0
fi

# ── Full deploy ───────────────────────────────────────────────────────────────
log "Full deploy — stage: ${STAGE}"

log "Step 1/4: Deploying foundation stacks (${PRE_DEPLOY_STACK}, ${VPC_STACK})..."
cdk_deploy "$PRE_DEPLOY_STACK" "$VPC_STACK"

log "Step 2/4: Fetching ECR URI and deployment bucket..."
ECR_URI=$(get_ecr_uri)
DEPLOYMENT_BUCKET=$(get_deployment_bucket)
log "ECR URI: $ECR_URI | Bucket: $DEPLOYMENT_BUCKET"

log "Step 3/4: Building and pushing Docker image..."
build_and_push "$ECR_URI" "$DEPLOYMENT_BUCKET"

log "Step 4/4: Deploying ${ALB_STACK} and ${APP_STACK}..."
cdk_deploy "$ALB_STACK" "$APP_STACK"

ALB_URL=$(aws cloudformation describe-stacks \
    --stack-name "$CF_APP_STACK" \
    --region "$AWS_REGION" \
    --query "Stacks[0].Outputs[?OutputKey=='GapAnalyzerURL'].OutputValue" \
    --output text 2>/dev/null || echo "check CloudFormation outputs")

echo ""
echo "================================================================"
echo " Deployment complete! (stage: ${STAGE})"
echo ""
echo " Gap Analyzer URL: ${ALB_URL}"
echo ""
echo " Next step: set the API password"
echo " AWS Console → Secrets Manager → gap-analyzer/auth-${STAGE}-${AWS_REGION}"
echo " → Edit secret → change api_password from 'change-me-after-deploy'"
echo "================================================================"
