# __main__.py

import json
from types import SimpleNamespace

import pulumi
import pulumi_aws as aws

# regions = ["us-east-1", "us-west-2", "eu-central-1"]
# The third region is disabled: AWS Academy only allows us-east-1 and us-west-2.
# Creating a bucket in any other region fails with AccessDenied caused by
# an explicit deny in the AWS Academy service control policy, analogous to Exercise 2.
regions = ["us-east-1", "us-west-2"]
buckets = []

for region in regions:
    provider = aws.Provider(f"provider-{region}", region=region)

    bucket_stack = aws.cloudformation.Stack(f"bucket-{region}",
        template_body=json.dumps({
            "Resources": {
                "Bucket": {
                    "Type": "AWS::S3::Bucket",
                    "Properties": {"Tags": [{"Key": "Region", "Value": region}]}
                }
            },
            "Outputs": {
                "BucketName": {"Value": {"Ref": "Bucket"}},
                "BucketArn": {"Value": {"Fn::GetAtt": ["Bucket", "Arn"]}}
            }
        }),
        opts=pulumi.ResourceOptions(provider=provider)
    )

    bucket = SimpleNamespace(
        id=bucket_stack.outputs["BucketName"],
        arn=bucket_stack.outputs["BucketArn"]
    )

    aws.s3.BucketVersioning(f"versioning-{region}",
        bucket=bucket.id,
        versioning_configuration=aws.s3.BucketVersioningVersioningConfigurationArgs(
            status="Enabled"
        ),
        opts=pulumi.ResourceOptions(provider=provider)
    )

    aws.s3.BucketLifecycleConfiguration(f"lifecycle-{region}",
        bucket=bucket.id,
        rules=[aws.s3.BucketLifecycleConfigurationRuleArgs(
            id="glacier-transition",
            status="Enabled",
            transitions=[aws.s3.BucketLifecycleConfigurationRuleTransitionArgs(
                days=90,
                storage_class="GLACIER"
            )]
        )],
        opts=pulumi.ResourceOptions(provider=provider)
    )

    buckets.append(bucket)

pulumi.export("bucket_names", [b.id for b in buckets])
pulumi.export("bucket_arns", {r: b.arn for r, b in zip(regions, buckets)})
