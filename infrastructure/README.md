# CarbonLens Infrastructure

## S3 Bucket Configuration (`s3-bucket.yaml`)

CloudFormation template that provisions the CarbonLens S3 bucket with:

- **Static website hosting** with `index.html` as the index document
- **Bucket policy** enforcing access controls:
  - Public read for `index.html`, `style.css`, `app.js` (static assets)
  - Public read for `results/*` (analysis output)
  - Deny public read for `uploads/*` (user-uploaded source code)
  - Public PUT for `uploads/*` (unauthenticated file upload from frontend)
- **CORS configuration** allowing GET and PUT from the static website origin

## Deployment

### Prerequisites

- AWS CLI configured with appropriate credentials
- An AWS account with permissions to create S3 buckets and bucket policies

### Deploy the stack

```bash
aws cloudformation deploy \
  --template-file infrastructure/s3-bucket.yaml \
  --stack-name carbon-lens-s3 \
  --parameter-overrides BucketName=carbon-lens-bucket
```

### Verify deployment

```bash
# Get the website URL
aws cloudformation describe-stacks \
  --stack-name carbon-lens-s3 \
  --query 'Stacks[0].Outputs[?OutputKey==`WebsiteURL`].OutputValue' \
  --output text
```

### Upload frontend assets

```bash
aws s3 cp frontend/index.html s3://carbon-lens-bucket/index.html --content-type text/html
aws s3 cp frontend/style.css s3://carbon-lens-bucket/style.css --content-type text/css
aws s3 cp frontend/app.js s3://carbon-lens-bucket/app.js --content-type application/javascript
```

## Security Notes

- The `uploads/` prefix is write-only for public users (no read access)
- The frontend uses direct S3 URLs — no AWS credentials are embedded in client code
- The Deny statement on `uploads/` uses a condition to still allow IAM principals (like the Lambda role) to read uploaded files
