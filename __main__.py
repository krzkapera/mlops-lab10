# __main__.py

# The original code from the instructions does not work in AWS Academy:
#
# bucket = aws.s3.Bucket("lab-bucket",
#     tags={"Name": "pulumi-lab"}
# )
#
# pulumi up fails with:
#
# error: creating urn:pulumi:dev::iac::aws:s3/bucket:Bucket::lab-bucket: 1 error occurred:
#     * reading S3 Bucket (lab-bucket-2cc1cfb) object lock configuration:
#       operation error S3: GetObjectLockConfiguration, https response error StatusCode: 403,
#       api error AccessDenied: User: .../voclabs/... is not authorized to perform:
#       s3:GetBucketObjectLockConfiguration on resource: "arn:aws:s3:::lab-bucket-2cc1cfb"
#       with an explicit deny in a service control policy
#
# After creating the bucket, the pulumi-aws provider reads its object lock configuration,
# which the AWS Academy SCP denies. Therefore the bucket is created via CloudFormation,
# and the bucket object exposes id and arn just like aws.s3.Bucket.

import json
from types import SimpleNamespace

import pulumi
import pulumi_aws as aws

bucket_stack = aws.cloudformation.Stack("lab-bucket",
    template_body=json.dumps({
        "Resources": {
            "Bucket": {
                "Type": "AWS::S3::Bucket",
                "Properties": {"Tags": [{"Key": "Name", "Value": "pulumi-lab"}]}
            }
        },
        "Outputs": {
            "BucketName": {"Value": {"Ref": "Bucket"}},
            "BucketArn": {"Value": {"Fn::GetAtt": ["Bucket", "Arn"]}}
        }
    })
)

bucket = SimpleNamespace(
    id=bucket_stack.outputs["BucketName"],
    arn=bucket_stack.outputs["BucketArn"]
)

uploaded_file = aws.s3.BucketObject("hello-file",
    bucket=bucket.id,
    key="hello.txt",
    content="Hello from Pulumi!",
    content_type="text/plain"
)

pulumi.export("bucket_name", bucket.id)
pulumi.export("bucket_arn", bucket.arn)

website = aws.s3.BucketWebsiteConfiguration("website",
    bucket=bucket.id,
    index_document=aws.s3.BucketWebsiteConfigurationIndexDocumentArgs(
        suffix="index.html"
    )
)

pab = aws.s3.BucketPublicAccessBlock("public-access-block",
    bucket=bucket.id,
    block_public_acls=False,
    block_public_policy=False,
    ignore_public_acls=False,
    restrict_public_buckets=False
)

policy_document = pulumi.Output.format('{{"Version":"2012-10-17","Statement":[{{"Effect":"Allow","Principal":"*","Action":"s3:GetObject","Resource":"{0}/*"}}]}}', bucket.arn)

aws.s3.BucketPolicy("bucket-policy",
    bucket=bucket.id,
    policy=policy_document,
    opts=pulumi.ResourceOptions(depends_on=[pab])
)

aws.s3.BucketObject("index-html",
    bucket=bucket.id,
    key="index.html",
    content="<h1>Hello from Pulumi!</h1>",
    content_type="text/html"
)

pulumi.export("website_url", website.website_endpoint)
