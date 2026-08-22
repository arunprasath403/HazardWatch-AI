#!/usr/bin/env python3
import aws_cdk as cdk
from stacks.hazardwatch_stack import HazardWatchStack

app = cdk.App()
HazardWatchStack(app, "HazardWatchStack")
app.synth()