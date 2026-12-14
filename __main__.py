# __main__.py

import pulumi
from components import RegionalBucket

# regions = ["us-east-1", "us-west-2", "eu-central-1"]
# The third region is disabled: AWS Academy only allows us-east-1 and us-west-2.
# Creating a bucket in any other region fails with AccessDenied caused by
# an explicit deny in the AWS Academy service control policy, analogous to Exercise 2.
regions = ["us-east-1", "us-west-2"]
lifecycle_days = {"us-east-1": 90, "us-west-2": 180}

buckets = [
    RegionalBucket(f"lab-{r}", region=r, lifecycle_days=lifecycle_days[r], bucket_name_prefix="mlops-lab")
    for r in regions
]

pulumi.export("bucket_names", [b.bucket.id for b in buckets])
pulumi.export("bucket_arns", {r: b.bucket.arn for r, b in zip(regions, buckets)})
