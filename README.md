# 🛡️ HazardWatch-AI

**Autonomous Edge Vision & Bedrock AgentCore Safety Orchestration Network**

[![Python 3.12](https://img.shields.io/badge/Python-3.12-3776AB.svg?style=flat&logo=python&logoColor=white)](https://www.python.org/)
[![Amazon Bedrock](https://img.shields.io/badge/AWS-Amazon%20Bedrock-FF9900.svg?style=flat&logo=amazonaws&logoColor=white)](https://aws.amazon.com/bedrock/)
[![YOLOv11](https://img.shields.io/badge/YOLO-v11%20Vision-00FFFF.svg?style=flat)](https://www.ultralytics.com/)
[![FastMCP](https://img.shields.io/badge/Protocol-FastMCP-8A2BE2.svg?style=flat)](https://github.com/jlowin/fastmcp)
[![AWS CDK](https://img.shields.io/badge/IaC-AWS%20CDK%20v2-CC292B.svg?style=flat&logo=amazonaws&logoColor=white)](https://aws.amazon.com/cdk/)
[![License: MIT](https://img.shields.io/badge/License-MIT-green.svg?style=flat)](LICENSE)

> **AI-powered industrial CCTV hazard detection, autonomous emergency reasoning, and multi-channel incident response — from the physical edge to AWS.**

HazardWatch-AI is an edge-to-cloud industrial safety intelligence platform that combines real-time computer vision with **Amazon Bedrock AgentCore**, **Model Context Protocol (MCP)** tools, and serverless AWS services.

The system is designed for environments where a conventional alerting pipeline is not enough. It can detect fire, smoke, PPE violations, machinery hazards, and abrupt CCTV stream failures at the edge, then use agentic reasoning to determine severity, locate emergency responders, dispatch targeted alerts, and maintain an auditable incident ledger.

---

## 🏗️ Architecture

![HazardWatch-AI AWS Serverless Architecture](architecture.png)

### End-to-End Flow

```text
Industrial CCTV / RTSP Streams
            │
            ▼
   Edge Gateway / YOLOv11
            │
            ├── Fire / Smoke Detection
            ├── PPE / Safety Detection
            ├── Machinery Detection
            └── 15s Last-Gasp Frame Buffer
            │
            ▼
        AWS IoT Core
            │
            ▼
       IoT Rules Engine
            │
            ├──────────────► Amazon S3
            │                 Incident Snapshots
            ▼
       Amazon EventBridge
            │
            ▼
 Amazon Bedrock AgentCore Runtime
            │
            ▼
 Claude / Amazon Nova Foundation Model
            │
            │ Tool Calling
            ▼
 Amazon Bedrock AgentCore Gateway
            │
            ▼
       MCP Tool Layer
       ┌────┼─────────────┐
       │    │             │
       ▼    ▼             ▼
    Location SNS/SES     DynamoDB
    Lookup  Alerts       Incident Ledger
       │    │             │
       └────┴─────────────┘
            │
            ▼
     Emergency Response
     SMS / Email / Escalation
```

### Architecture Layers

| Layer | AWS / Edge Component | Responsibility |
|---|---|---|
| **Physical Edge** | CCTV + Edge Gateway | RTSP ingestion, local inference, health checks, buffering |
| **Edge AI** | YOLOv11 models | Fire/smoke, PPE, machinery and safety hazard detection |
| **Ingestion** | AWS IoT Core + IoT Rules | Secure MQTT telemetry and event routing |
| **Snapshot Storage** | Amazon S3 | Incident and pre-blast frame storage with encryption and lifecycle controls |
| **Event Routing** | Amazon EventBridge | Event-driven orchestration and trigger management |
| **Reasoning** | Amazon Bedrock AgentCore Runtime | Stateful agent execution, policy enforcement and deterministic routing |
| **Foundation Model** | Claude / Amazon Nova | Severity evaluation and tool-selection reasoning |
| **Tool Broker** | Bedrock AgentCore Gateway | MCP tool discovery and invocation |
| **MCP Tools** | AWS Lambda | Emergency location lookup, alert dispatch and incident logging |
| **Emergency Services** | Amazon Location Service | Nearby fire station and trauma-center discovery |
| **Notifications** | Amazon SNS + SES | SMS and email emergency communications |
| **Audit Ledger** | Amazon DynamoDB | Incident state, severity, acknowledgement and audit history |
| **Observability** | CloudWatch + X-Ray + CloudTrail | Logs, metrics, tracing and audit visibility |

---

## ⚡ Key Capabilities

### 🔥 Multi-Model Edge Vision

The edge gateway can run multiple specialized YOLOv11 models with staggered inference frequencies to balance accuracy and compute cost:

- **Fire & Smoke Model** — active flame and dense-smoke detection.
- **PPE & Safety Model** — hardhat, high-visibility vest, mask, gloves, person and fall-related hazards.
- **Machinery Model** — forklifts, trucks, machinery and restricted-perimeter activity.
- **Health Monitoring** — watchdogs, heartbeat checks and camera stream validation.

### 🎥 Last-Gasp Camera Resilience

A rolling **15-second circular frame buffer** is maintained locally at the edge. If a camera stream is abruptly terminated — potentially indicating cable damage, an explosion, power loss or catastrophic equipment failure — the gateway can preserve and upload the most recent intact frame to Amazon S3.

This allows the cloud agent to reason about an incident even when the live CCTV stream is no longer available.

### 🧠 Agentic Safety Reasoning

Amazon Bedrock AgentCore provides the orchestration layer for incident evaluation. The reasoning workflow evaluates structured telemetry and operational policy before deciding whether the event should become a warning or an emergency evacuation.

The agent can:

1. Interpret edge telemetry and incident context.
2. Classify severity.
3. Determine the required response.
4. Invoke MCP tools when additional information or action is required.
5. Dispatch notifications.
6. Record the incident and response state.

### 🔌 MCP-Based Emergency Tooling

The MCP tool layer provides a standardized interface between the reasoning agent and operational AWS capabilities.

| MCP Tool | Purpose | AWS Integration |
|---|---|---|
| `search_emergency_responders` | Find nearby emergency responders | Amazon Location Service |
| `broadcast_evacuation` | Send site-wide emergency notifications | Amazon SNS / SES |
| `send_worker_warning` | Dispatch targeted L1 safety warnings | Amazon SNS |
| `log_incident_ledger` | Persist incident and audit state | Amazon DynamoDB |

### 📴 Deterministic Fallback Triage

Safety workflows should not depend exclusively on a probabilistic model. HazardWatch-AI therefore supports deterministic fallback paths for critical incident types, including abrupt stream termination and high-confidence emergency detections.

This enables the platform to continue executing predefined emergency procedures when model inference, network connectivity or an external API is degraded.

---

## 🚨 Severity Decision Matrix

| Severity | Event Type | Example Trigger | Automated Response |
|---|---|---|---|
| **L1 — Warning** | `L1_WARNING` | Missing PPE, restricted-area intrusion | Targeted worker/zone warning + DynamoDB audit entry |
| **L2 — Evacuation** | `L2_EVACUATION` | Active flame, dense smoke, major hazardous event | Emergency responder lookup + SMS/email evacuation + incident logging |
| **L2 — Fatal / Catastrophic** | `STREAM_TERMINATED_ABRUPTLY` | Explosion, severe impact, severed camera/network feed | Preserve last-gasp frame + S3 upload + emergency evacuation + incident logging |

> **Safety principle:** high-risk events should have deterministic escalation paths rather than relying solely on model confidence.

---

## ☁️ AWS Serverless Architecture

HazardWatch-AI is designed around managed and serverless AWS services to minimize infrastructure operations and support event-driven scaling.

### Core AWS Services

| Service | Role |
|---|---|
| **AWS IoT Core** | Secure MQTT telemetry ingestion using mutual TLS / X.509 device authentication |
| **Amazon S3** | Encrypted incident snapshot storage |
| **Amazon EventBridge** | Event bus and orchestration triggers |
| **Amazon Bedrock AgentCore Runtime** | Agent execution, session handling, policy and routing |
| **Amazon Bedrock AgentCore Gateway** | MCP tool broker |
| **Amazon Bedrock** | Foundation-model reasoning |
| **AWS Lambda** | Serverless MCP tool execution |
| **Amazon Location Service** | Emergency responder / place lookup |
| **Amazon SNS** | SMS and notification delivery |
| **Amazon SES** | Email notification delivery |
| **Amazon DynamoDB** | Incident ledger and audit history |
| **Amazon CloudWatch** | Logs, metrics and alarms |
| **AWS X-Ray** | Distributed tracing |
| **AWS CloudTrail** | API and governance audit logging |
| **AWS KMS** | Encryption key management |
| **AWS Secrets Manager** | Secret and credential management |

---

## 🔐 Security Design

Security is treated as a first-class component of the architecture.

- **Mutual TLS / X.509** for device-to-cloud MQTT communication.
- **TLS in transit** for cloud service communication and MCP requests.
- **SSE-KMS** encryption for incident snapshots stored in Amazon S3.
- **Least-privilege IAM** policies for agents, Lambda functions and services.
- **VPC endpoints / private connectivity** where applicable for sensitive workloads.
- **AWS Secrets Manager** for application secrets.
- **CloudTrail + CloudWatch** for auditability and operational monitoring.
- **DynamoDB incident ledger** for response state and audit history.
- **Deterministic emergency policies** to constrain high-impact agent actions.

---

## 📂 Repository Structure

```text
HazardWatch-AI/
├── .env.example                      # Configuration template
├── .gitignore                        # Git exclusion rules
├── pyproject.toml                    # Python / uv project configuration
├── requirements.txt                  # Pip-compatible dependencies
├── README.md                         # Project documentation
├── architecture.png                  # AWS serverless architecture diagram
├── main.py                           # Unified CLI entrypoint
│
├── backend/
│   ├── __init__.py
│   ├── agent_runner.py               # Bedrock AgentCore reasoning loop
│   ├── agent_config/
│   │   └── policy.md                 # Agent policy and severity matrix
│   └── mcp_tools/
│       ├── __init__.py
│       └── server.py                 # MCP emergency tool implementation
│
├── edge/
│   ├── download_weights.py           # Safety model checkpoint downloader
│   ├── edge_worker.py                # YOLOv11 edge inference engine
│   └── weights/
│       └── .gitkeep                  # Model checkpoint directory
│
├── infra/
│   ├── app.py                        # AWS CDK application entrypoint
│   └── stacks/
│       └── hazardwatch_stack.py      # Serverless infrastructure stack
│
└── tests/
    ├── __init__.py
    ├── test_agent_simulation.py      # Incident simulation tests
    └── test_sns.py                   # SNS notification verification
```

---

## 🚀 Quick Start

### 1. Prerequisites

- Python **3.10+** — Python 3.12 recommended.
- An AWS account with permissions to deploy and invoke the required services.
- AWS CLI configured locally.
- [`uv`](https://github.com/astral-sh/uv) or standard `pip`.
- Compatible edge hardware for YOLOv11 inference.
- RTSP-capable CCTV cameras or a local RTSP simulator.

### 2. Clone the Repository

```bash
git clone https://github.com/arunprasath403/HazardWatch-AI.git
cd HazardWatch-AI
```

### 3. Install Dependencies

Using `uv`:

```bash
uv sync
```

Or using pip:

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root:

```dotenv
# AWS
AWS_DEFAULT_REGION=us-east-1

# Notifications
SNS_TOPIC_ARN=arn:aws:sns:us-east-1:YOUR_ACCOUNT_ID:HazardWatch-Evacuation-Topic

# Cloud resources
INCIDENT_BUCKET=hazardwatch-incident-snapshots
INCIDENT_TABLE=HazardWatch-IncidentLedger
PLACE_INDEX_NAME=HazardWatchEmergencyIndex

# Edge camera metadata
CAMERA_ID=CAM-TURBINE-04
FACILITY_NAME=Industrial-Plant-Turbine-04
FACILITY_LAT=13.0827
FACILITY_LNG=80.2707
RTSP_URL=0
```

> Never commit real AWS credentials, API keys, tokens, production ARNs or secrets to source control. Use IAM roles, AWS Secrets Manager and environment-specific configuration for production deployments.

### 5. Download Safety Model Weights

```bash
uv run python edge/download_weights.py
```

Model checkpoints should remain outside Git unless your licensing and repository policy explicitly allow them.

---

## 💻 Running the System

### Interactive Controller

```bash
uv run python main.py
```

### Real-Time Edge Vision

```bash
uv run python main.py --mode edge
```

### Bedrock Agent Incident Simulation

```bash
uv run python main.py --mode simulate
```

### SNS Notification Test

```bash
uv run python tests/test_sns.py
```

---

## ☁️ AWS CDK Deployment

The infrastructure layer provisions the serverless AWS components required by the application.

### Bootstrap the AWS Environment

```bash
cd infra
npm install -g aws-cdk
cdk bootstrap
```

### Review the CloudFormation Changes

```bash
cdk diff
```

### Deploy

```bash
cdk deploy
```

After deployment, update the application configuration with the generated resource identifiers and verify IAM permissions before enabling production traffic.

---

## 🧪 Testing Strategy

HazardWatch-AI supports testing at multiple levels:

### Edge Tests

Validate:

- Fire and smoke detection.
- PPE violation detection.
- Machinery/perimeter detection.
- Camera health monitoring.
- Last-gasp frame capture.
- Offline buffering and recovery.

### Agent Tests

Validate:

- L1 vs L2 severity classification.
- Policy-constrained tool selection.
- Emergency responder lookup.
- Evacuation notification workflow.
- Incident ledger creation.
- Deterministic fallback behavior.

### AWS Integration Tests

Validate:

- IoT Core event routing.
- S3 snapshot writes.
- EventBridge event delivery.
- Lambda MCP tool execution.
- SNS / SES delivery.
- DynamoDB incident persistence.

---

## 📊 Observability & Operations

Operational visibility is provided through AWS-native observability services:

- **Amazon CloudWatch** — logs, metrics, alarms and operational dashboards.
- **AWS X-Ray** — distributed tracing across the serverless workflow.
- **AWS CloudTrail** — API activity and governance audit trail.
- **Amazon EventBridge** — event-driven alerting and operational integrations.
- **Amazon S3 access logs** — storage access visibility where enabled.

A production deployment should additionally define alert thresholds for:

- Camera heartbeat failures.
- Edge inference failures.
- IoT ingestion errors.
- Agent execution failures.
- MCP tool invocation failures.
- Notification delivery failures.
- DynamoDB write failures.

---

## 💰 Cost Optimization

The architecture is intentionally serverless and event-driven.

Key cost controls include:

- Pay-per-use AWS services rather than continuously running application servers.
- Local edge inference to reduce unnecessary video transfer to the cloud.
- Event-driven agent invocation rather than continuous LLM execution.
- S3 lifecycle policies for incident snapshots.
- DynamoDB on-demand or appropriately sized capacity depending on workload.
- Targeted notification dispatch rather than broadcasting every detection.
- Staggered YOLO inference frequencies across specialized models.

> Actual AWS cost depends on camera count, event frequency, snapshot volume, model usage, notification volume, and regional pricing. Benchmark your workload before using any fixed monthly cost estimate.

---

## 🔄 End-to-End Incident Lifecycle

```text
1. DETECT ON EDGE
   CCTV → YOLOv11 → Hazard / Safety Event

2. INGEST & TRIGGER
   Edge Gateway → AWS IoT Core → EventBridge

3. AGENT REASONING
   EventBridge → Bedrock AgentCore → Foundation Model

4. TOOL EXECUTION
   AgentCore Gateway → MCP → Lambda Tools

5. EMERGENCY RESPONSE
   Location → Responder Lookup
   SNS / SES → SMS + Email

6. AUDIT & OBSERVABILITY
   DynamoDB → Incident Ledger
   CloudWatch / X-Ray / CloudTrail → Operations
```

---

## 🧩 Design Principles

### Edge First

Process time-sensitive visual signals close to the source to reduce latency, bandwidth usage and dependency on continuous cloud connectivity.

### Event Driven

Use IoT Core and EventBridge to move from continuous polling toward asynchronous event processing.

### Agentic, but Controlled

Use foundation models for contextual reasoning and tool selection while retaining explicit severity policies and deterministic emergency fallbacks.

### MCP as the Tool Boundary

Keep operational capabilities behind well-defined MCP tools so the reasoning layer does not directly own every AWS integration.

### Auditable by Design

Every high-severity incident should have an observable lifecycle from detection through response and acknowledgement.

---

## 🛣️ Roadmap

- [ ] Multi-camera fleet management.
- [ ] Multi-site / multi-plant deployment model.
- [ ] Edge model version management.
- [ ] Real-time incident dashboard.
- [ ] Historical incident analytics.
- [ ] Automated incident report generation.
- [ ] Additional MCP tools for plant operations.
- [ ] Human-in-the-loop approval for configurable high-impact actions.
- [ ] Multi-region disaster recovery.
- [ ] Model evaluation and safety benchmark suite.

---

## ⚠️ Safety & Production Disclaimer

HazardWatch-AI is an engineering reference architecture and should not be treated as a certified life-safety system without appropriate industrial validation.

Before production use, validate the complete system against applicable:

- Industrial safety standards.
- Local emergency-response requirements.
- Data-protection and privacy requirements.
- AWS security and operational best practices.
- Camera and model accuracy requirements.
- Human escalation and emergency-response procedures.

Critical evacuation decisions should have appropriately designed human oversight and independently validated fail-safe procedures.

---

## 📄 License

This project is licensed under the **MIT License**. See [`LICENSE`](LICENSE) for details.

---

## 👤 Author

**Arun Prasath**

AI Engineer • Generative AI • AWS • Agentic Systems • Computer Vision

---

## ⭐ If You Find This Useful

If this architecture or implementation helps your work, consider starring the repository and sharing improvements with the community.
