# components.py

import json
from types import SimpleNamespace

import pulumi
import pulumi_aws as aws

class RegionalBucket(pulumi.ComponentResource):
    def __init__(self, name: str, region: str, lifecycle_days: int = 90, bucket_name_prefix: str = "", opts=None):
        super().__init__("lab:index:RegionalBucket", name, {}, opts)

        child_opts = pulumi.ResourceOptions(parent=self)

        provider = aws.Provider(f"{name}-provider",
            region=region,
            opts=child_opts
        )

        resource_opts = pulumi.ResourceOptions(parent=self, provider=provider)

        bucket_properties = {"Tags": [{"Key": "Region", "Value": region}]}
        if bucket_name_prefix:
            bucket_properties["BucketName"] = {"Fn::Join": ["-", [
                bucket_name_prefix,
                {"Ref": "AWS::Region"},
                {"Fn::Select": [0, {"Fn::Split": ["-", {"Fn::Select": [2, {"Fn::Split": ["/", {"Ref": "AWS::StackId"}]}]}]}]}
            ]]}

        bucket_stack = aws.cloudformation.Stack(f"{name}-bucket",
            template_body=json.dumps({
                "Resources": {
                    "Bucket": {
                        "Type": "AWS::S3::Bucket",
                        "Properties": bucket_properties
                    }
                },
                "Outputs": {
                    "BucketName": {"Value": {"Ref": "Bucket"}},
                    "BucketArn": {"Value": {"Fn::GetAtt": ["Bucket", "Arn"]}}
                }
            }),
            opts=resource_opts
        )

        self.bucket = SimpleNamespace(
            id=bucket_stack.outputs["BucketName"],
            arn=bucket_stack.outputs["BucketArn"]
        )

        aws.s3.BucketVersioning(f"{name}-versioning",
            bucket=self.bucket.id,
            versioning_configuration=aws.s3.BucketVersioningVersioningConfigurationArgs(
                status="Enabled"
            ),
            opts=resource_opts
        )

        aws.s3.BucketLifecycleConfiguration(f"{name}-lifecycle",
            bucket=self.bucket.id,
            rules=[aws.s3.BucketLifecycleConfigurationRuleArgs(
                id="glacier-transition",
                status="Enabled",
                transitions=[aws.s3.BucketLifecycleConfigurationRuleTransitionArgs(
                    days=lifecycle_days,
                    storage_class="GLACIER"
                )]
            )],
            opts=resource_opts
        )

        self.register_outputs({
            "bucket_id": self.bucket.id,
            "bucket_arn": self.bucket.arn
        })
