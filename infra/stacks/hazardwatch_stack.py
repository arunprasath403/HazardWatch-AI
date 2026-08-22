"""
AWS CDK Stack for HazardWatch-AI Serverless Infrastructure.
"""
from aws_cdk import (
    Stack,
    RemovalPolicy,
    Duration,
    aws_s3 as s3,
    aws_dynamodb as dynamodb,
    aws_sns as sns,
    aws_location as location
)
from constructs import Construct

class HazardWatchStack(Stack):
    def __init__(self, scope: Construct, construct_id: str, **kwargs) -> None:
        super().__init__(scope, construct_id, **kwargs)

        # 1. Ephemeral Incident Snapshot S3 Bucket (1-day auto-purge)
        snapshot_bucket = s3.Bucket(
            self, "HazardWatchSnapshots",
            bucket_name="hazardwatch-incident-snapshots",
            removal_policy=RemovalPolicy.DESTROY,
            auto_delete_objects=True,
            lifecycle_rules=[s3.LifecycleRule(expiration=Duration.days(1))]
        )

        # 2. DynamoDB Incident Audit Ledger
        incident_table = dynamodb.Table(
            self, "HazardWatchLedger",
            table_name="HazardWatch-IncidentLedger",
            partition_key=dynamodb.Attribute(name="event_id", type=dynamodb.AttributeType.STRING),
            billing_mode=dynamodb.BillingMode.PAY_PER_REQUEST,
            removal_policy=RemovalPolicy.DESTROY
        )

        # 3. Amazon SNS Topic for Evacuation SMS / Email Alerts
        alert_topic = sns.Topic(
            self, "HazardWatchAlertTopic",
            topic_name="HazardWatch-Evacuation-Topic",
            display_name="HazardWatch Industrial Evacuation"
        )

        # 4. Amazon Location Service Places Index for Emergency Lookups
        place_index = location.CfnPlaceIndex(
            self, "HazardWatchPlaceIndex",
            index_name="HazardWatchEmergencyIndex",
            data_source="Esri"
        )