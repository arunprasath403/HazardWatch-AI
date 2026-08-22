"""
Quick standalone verification for Amazon SNS alerts.
"""
import os
import boto3
from dotenv import load_dotenv

load_dotenv()

SNS_TOPIC_ARN = os.getenv("SNS_TOPIC_ARN")
AWS_REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")

sns_client = boto3.client("sns", region_name=AWS_REGION)

test_alert = (
    " [HAZARDWATCH TEST ALERT] \n"
    "FACILITY: Chennai Coastal Thermal Plant - Turbine 4B\n"
    "HAZARD: Active Flame Detected (Confidence: 87.5%)\n"
    "ACTION: Immediate Site Evacuation Ordered.\n"
    "Emergency Services: 101 (Fire) | 108 (Ambulance)"
)

print(f" Publishing test alert to: {SNS_TOPIC_ARN}")
response = sns_client.publish(
    TopicArn=SNS_TOPIC_ARN,
    Message=test_alert,
    Subject="🚨 HAZARDWATCH CRITICAL EVACUATION"
)

print(f" SNS Message Published! MessageId: {response['MessageId']}")