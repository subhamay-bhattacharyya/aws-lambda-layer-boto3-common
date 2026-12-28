# AWS Lambda Layer : Boto3 Common Library

<!-- Row 1: Status - Most Important -->
[![Release](https://img.shields.io/github/v/release/subhamay-bhattacharyya/aws-lambda-layer-boto3-common?label=Release)](https://github.com/subhamay-bhattacharyya/aws-lambda-layer-boto3-common/releases)&nbsp;[![Release Workflow](https://github.com/subhamay-bhattacharyya/aws-lambda-layer-boto3-common/actions/workflows/ci.yaml/badge.svg)](https://github.com/subhamay-bhattacharyya/aws-lambda-layer-boto3-common/actions/workflows/ci.yaml)&nbsp;[![Issues](https://img.shields.io/github/issues/subhamay-bhattacharyya/aws-lambda-layer-boto3-common)](https://github.com/subhamay-bhattacharyya/aws-lambda-layer-boto3-common/issues)&nbsp;[![Last Commit](https://img.shields.io/github/last-commit/subhamay-bhattacharyya/aws-lambda-layer-boto3-common)](https://github.com/subhamay-bhattacharyya/aws-lambda-layer-boto3-common/commits)

<!-- Row 2: Code Quality -->
[![Top Language](https://img.shields.io/badge/Languages-Python%20%7C%20YAML-blue)](https://github.com/subhamay-bhattacharyya/aws-lambda-layer-boto3-common)&nbsp;[![Commits](https://img.shields.io/github/commit-activity/t/subhamay-bhattacharyya/aws-lambda-layer-boto3-common)](https://github.com/subhamay-bhattacharyya/aws-lambda-layer-boto3-common/commits)

<!-- Row 3: Tech Stack -->
[![CloudFormation](https://img.shields.io/badge/CloudFormation-IaC-orange?logo=amazonaws&logoColor=white)](https://aws.amazon.com/cloudformation/)&nbsp;[![Built with Claude Code](https://img.shields.io/badge/Built_with-Claude_Code-D97757?logo=anthropic&logoColor=white)](https://claude.ai/)

<!-- Row 4: Repository Info -->
[![Files](https://img.shields.io/github/directory-file-count/subhamay-bhattacharyya/aws-lambda-layer-boto3-common)](https://github.com/subhamay-bhattacharyya/aws-lambda-layer-boto3-common)&nbsp;[![Repo Size](https://img.shields.io/github/repo-size/subhamay-bhattacharyya/aws-lambda-layer-boto3-common)](https://github.com/subhamay-bhattacharyya/aws-lambda-layer-boto3-common)&nbsp;[![Release Date](https://img.shields.io/github/release-date/subhamay-bhattacharyya/aws-lambda-layer-boto3-common)](https://github.com/subhamay-bhattacharyya/aws-lambda-layer-boto3-common/releases)

<!-- Row 5: Custom Metrics -->
[![Custom Endpoint](https://img.shields.io/endpoint?url=https://gist.githubusercontent.com/bsubhamay/a4e42bc37daef78a6cdcd08d4a1c2520/raw/aws-lambda-layer-boto3-common.json)](https://gist.github.com/subhamay-bhattacharyya/a4e42bc37daef78a6cdcd08d4a1c2520)

---

This repository builds and publishes a **Python 3.12 Lambda layer** (x86_64) that packages `boto3`, `botocore`, and a small set of shared helpers under `common`. Lambda functions attach the layer instead of bundling these packages, which keeps function packages small and gives every function the same library versions.

## Overview

The repository has three parts:

- **Layer source** (`layer/src/common/`): helper modules that wrap common AWS calls.
- **Build workflow** (`.github/workflows/build-layer.yaml`): builds the layer zip and uploads it to S3.
- **CloudFormation template** (`cloudformation/template.yaml`): publishes the layer version and stores its ARN in SSM Parameter Store.

## Layer Contents

The zip contains a `python/` directory, which Lambda adds to `sys.path`:

| Path | Purpose |
| ----------- | ------------- |
| `python/boto3`, `python/botocore` | AWS SDK for Python, installed for `manylinux2014_x86_64` and Python 3.12 |
| `python/common/core/` | Shared AWS client factories (`get_s3_client`, `get_dynamodb_resource`, `get_sns_client`, `get_sqs_client`) |
| `python/common/s3/` | `put_object`, `get_object`, `delete_object` |
| `python/common/dynamodb/` | `get_item`, `put_item`, `update_item`, `query`, `batch_put`, `batch_delete` |
| `python/common/sns/` | `publish` |
| `python/common/sqs/` | `send_message`, `receive_messages`, `delete_message` |

Import the service subpackage you need:

```python
from common.s3 import put_object, get_object
from common.dynamodb import get_item
```

Pending service helpers (listed in [PROGRESS.md](PROGRESS.md)): SES.

## CloudFormation Template

`cloudformation/template.yaml` creates:

- **`Boto3CommonLayer`** (`AWS::Lambda::LayerVersion`): the layer, built from the zip at `ArtifactBucket/ArtifactKey`. The layer name is `<LayerName>-<Environment>-<AWS::Region>`, for example `boto3-common-py312-devl-us-east-1`.
- **`LayerArnParameter`** (`AWS::CloudFormation::Stack`): a nested stack that stores the layer version ARN in SSM Parameter Store as `/shared/boto3_common_py312`.

### Parameters

| Parameter | Type | Default | Description |
| ----------- | ------ | --------- | ------------- |
| `ArtifactBucket` | String | `subhamay-cfn-templates-bucket-270453428528-us-east-1` | S3 bucket that holds the layer zip |
| `ArtifactKey` | String | `aws-lambda-layer-boto3-common/layer.zip` | S3 key of the layer zip |
| `LayerName` | String | `boto3-common-py312` | Base name of the layer |
| `Environment` | String | `devl` | One of `devl`, `stag`, `prod`; appended to the layer name |
| `SsmTemplateURL` | String | S3 URL of `templates/cfn-nested-aws-ssm-parameter.yaml` in the templates bucket | URL of the nested SSM parameter template |

### Outputs

- `LayerArn`: the layer version ARN.

### SSM Parameter

The nested stack writes the layer version ARN to `/shared/boto3_common_py312`. Other stacks and Lambda functions can read it with `ssm:GetParameter` instead of importing this stack's outputs.

The nested template builds names as `/<ProjectName>/<SSMParamName>`, and both segments reject `/`, so the parameter can't be placed under a deeper path such as `/shared/layers/<name>/arn`.

## Build Workflow

`build-layer.yaml` is a manual workflow (`workflow_dispatch`) that:

1. Assumes the AWS role `arn:aws:iam::<AWS_ACCOUNT_ID>:role/<AWS_OIDC_ROLE_NAME>` through GitHub OIDC.
2. Installs `boto3` and `botocore` for `manylinux2014_x86_64`, Python 3.12, into `build/python`.
3. Copies `layer/src/common` into `build/python/common`, removes `__pycache__`, and zips the result as `layer.zip`.
4. Uploads the zip to `s3://<CFN_TEMPLATE_S3_BUCKET_NAME>/<repository name>`, using KMS encryption when `S3_KMS_KEY_ALIAS` is set.

The only workflow input is `environment`.

### Repository Settings

| Name | Type | Used for |
| ----------- | ------ | ------------- |
| `AWS_ACCOUNT_ID` | Variable | Account that holds the OIDC role |
| `AWS_OIDC_ROLE_NAME` | Variable | OIDC role name |
| `AWS_REGION` | Variable | Region for credentials and the upload |
| `PYTHON_VERSION` | Variable | Python version the workflow runs |
| `CFN_TEMPLATE_S3_BUCKET_NAME` | Variable | Bucket that receives the layer zip |
| `S3_KMS_KEY_ALIAS` | Variable (optional) | KMS key for the upload; leave unset to use the bucket default |

## Deployment

1. Copy the nested SSM template into the templates bucket at the key given by `SsmTemplateURL`:

   ```bash
   curl -sSfL https://raw.githubusercontent.com/subhamay-bhattacharyya-cfn/cfn-nested-aws-ssm-parameter/main/cloudformation/template.yaml \
     | aws s3 cp - s3://subhamay-cfn-templates-bucket-270453428528-us-east-1/templates/cfn-nested-aws-ssm-parameter.yaml
   ```

2. Run the **Build Boto3 Layer** workflow for the target environment so the zip exists at `ArtifactBucket/ArtifactKey`.

3. Deploy the template:

   ```bash
   aws cloudformation deploy \
     --template-file cloudformation/template.yaml \
     --stack-name boto3-common-layer-devl \
     --parameter-overrides Environment=devl \
     --region us-east-1
   ```

4. Read the ARN from SSM:

   ```bash
   aws ssm get-parameter --name /shared/boto3_common_py312 --query Parameter.Value --output text
   ```

## Using the Layer

Attach the layer ARN to a function, for example with `--layers`, or reference it from a parent template:

```yaml
MyFunction:
  Type: AWS::Lambda::Function
  Properties:
    Runtime: python3.12
    Architectures:
      - x86_64
    Layers:
      - !GetAtt LayerArnParameter.Outputs.ParameterValue
```

Use `ParameterValue` only if the parent template reads the nested stack's output. Otherwise, resolve the ARN from SSM with a `{{resolve:ssm:...}}` dynamic reference.

## Development

- Lint the template: `cfn-lint cloudformation/template.yaml`
- Validate it against AWS: `aws cloudformation validate-template --template-body file://cloudformation/template.yaml`
- Commit messages follow Conventional Commits (`feat:`, `fix:`, `chore:`), as described in [CONTRIBUTING.md](CONTRIBUTING.md).
