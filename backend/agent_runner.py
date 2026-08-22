"""
HazardWatch-AI: Bedrock AgentCore Orchestrator & MCP Tool Executor.
"""
import os
import sys
import json
import boto3
from dotenv import load_dotenv

# Ensure root directory and backend directory are in sys.path
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.abspath(os.path.join(CURRENT_DIR, ".."))

for path in [PROJECT_ROOT, CURRENT_DIR]:
    if path not in sys.path:
        sys.path.insert(0, path)

try:
    from backend.mcp_tools.server import (
        search_emergency_responders,
        broadcast_evacuation,
        send_worker_warning,
        log_incident_ledger
    )
except ImportError:
    from mcp_tools.server import (
        search_emergency_responders,
        broadcast_evacuation,
        send_worker_warning,
        log_incident_ledger
    )

load_dotenv(dotenv_path=os.path.join(PROJECT_ROOT, ".env"))

AWS_REGION = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
bedrock_runtime = boto3.client("bedrock-runtime", region_name=AWS_REGION)

# Dynamically load System Prompt Policy Directive from policy.md
POLICY_FILE = os.path.join(CURRENT_DIR, "agent_config", "policy.md")
if os.path.exists(POLICY_FILE):
    with open(POLICY_FILE, "r", encoding="utf-8") as f:
        SYSTEM_PROMPT = f.read()
else:
    SYSTEM_PROMPT = """You are the HazardWatch Autonomous Safety Agent on Amazon Bedrock.
When you receive CCTV telemetry:
- For L1_WARNING: Send a worker warning via send_worker_warning and log to ledger.
- For L2_EVACUATION or STREAM_TERMINATED_ABRUPTLY: 
  1. Call search_emergency_responders with GPS coordinates.
  2. Call broadcast_evacuation with the responder contacts and reason.
  3. Call log_incident_ledger."""

# Bedrock Tool Definitions matching MCP Schemas
TOOL_CONFIG = {
    "tools": [
        {
            "toolSpec": {
                "name": "search_emergency_responders",
                "description": "Finds nearest fire station and hospital ambulance contacts via Amazon Location Service.",
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": {
                            "latitude": {"type": "number"},
                            "longitude": {"type": "number"}
                        },
                        "required": ["latitude", "longitude"]
                    }
                }
            }
        },
        {
            "toolSpec": {
                "name": "broadcast_evacuation",
                "description": "Sends evacuation SMS/Email with fire and hospital emergency contacts.",
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": {
                            "zone_id": {"type": "string"},
                            "reason": {"type": "string"},
                            "fire_contact": {"type": "string"},
                            "hospital_contact": {"type": "string"},
                            "snapshot_s3_url": {"type": "string"}
                        },
                        "required": ["zone_id", "reason", "fire_contact", "hospital_contact"]
                    }
                }
            }
        },
        {
            "toolSpec": {
                "name": "send_worker_warning",
                "description": "Sends warning SMS to zone operator for L1 infractions (PPE/Zone).",
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": {
                            "worker_zone": {"type": "string"},
                            "hazard_reason": {"type": "string"}
                        },
                        "required": ["worker_zone", "hazard_reason"]
                    }
                }
            }
        },
        {
            "toolSpec": {
                "name": "log_incident_ledger",
                "description": "Logs an immutable incident record into DynamoDB.",
                "inputSchema": {
                    "json": {
                        "type": "object",
                        "properties": {
                            "event_id": {"type": "string"},
                            "zone_id": {"type": "string"},
                            "severity": {"type": "string"},
                            "details": {"type": "string"}
                        },
                        "required": ["event_id", "zone_id", "severity", "details"]
                    }
                }
            }
        }
    ]
}

def execute_mcp_tool(tool_name: str, tool_args: dict):
    """Executes the corresponding MCP tool function."""
    print(f"  🔧 [AGENTCORE EXECUTING TOOL] -> {tool_name}")
    print(f"     Args: {json.dumps(tool_args)}")

    if tool_name == "search_emergency_responders":
        return search_emergency_responders(tool_args["latitude"], tool_args["longitude"])
    elif tool_name == "broadcast_evacuation":
        return broadcast_evacuation(
            tool_args["zone_id"], tool_args["reason"], 
            tool_args["fire_contact"], tool_args["hospital_contact"],
            tool_args.get("snapshot_s3_url", "")
        )
    elif tool_name == "send_worker_warning":
        return send_worker_warning(tool_args["worker_zone"], tool_args["hazard_reason"])
    elif tool_name == "log_incident_ledger":
        return log_incident_ledger(
            tool_args["event_id"], tool_args["zone_id"], 
            tool_args["severity"], tool_args["details"]
        )
    return json.dumps({"error": "Tool not found"})

def process_incident_telemetry(telemetry_json: dict):
    """Agent loop: Evaluates telemetry and executes tools via Bedrock Converse API."""
    messages = [
        {
            "role": "user",
            "content": [{"text": f"Evaluate and act on incoming incident telemetry:\n{json.dumps(telemetry_json, indent=2)}"}]
        }
    ]

    print("\n🧠 [BEDROCK AGENTCORE] Evaluating Incident Telemetry...")

    while True:
        try:
            response = bedrock_runtime.converse(
                modelId="anthropic.claude-3-5-haiku-20241022-v1:0",
                messages=messages,
                system=[{"text": SYSTEM_PROMPT}],
                toolConfig=TOOL_CONFIG
            )
        except Exception as e:
            print(f"⚠️ Bedrock notice: ({e}). Running deterministic fallback orchestration...")
            mock_offline_flow(telemetry_json)
            break

        msg = response["output"]["message"]
        messages.append(msg)

        tool_requests = [c["toolUse"] for c in msg["content"] if "toolUse" in c]
        if not tool_requests:
            text_response = "".join([c.get("text", "") for c in msg["content"]])
            print(f"\n✅ [AGENT INCIDENT RESOLUTION]:\n{text_response}")
            break

        tool_results = []
        for req in tool_requests:
            tool_name = req["name"]
            tool_args = req["input"]
            tool_id = req["toolUseId"]

            result_str = execute_mcp_tool(tool_name, tool_args)
            
            tool_results.append({
                "toolResult": {
                    "toolUseId": tool_id,
                    "content": [{"json": {"result": result_str}}]
                }
            })

        messages.append({"role": "user", "content": tool_results})

def mock_offline_flow(telemetry: dict):
    """Fallback orchestrator for local sandbox and offline testing."""
    lat = telemetry["location"]["lat"]
    lng = telemetry["location"]["lng"]
    zone = telemetry["facility"]
    event_id = telemetry["event_id"]
    status = telemetry["status"]

    if "L2" in status or telemetry.get("is_camera_offline"):
        contacts = json.loads(execute_mcp_tool("search_emergency_responders", {"latitude": lat, "longitude": lng}))
        fire_no = contacts["fire_stations"][0]["phone"] if contacts["fire_stations"] else "101"
        hosp_no = contacts["hospitals"][0]["phone"] if contacts["hospitals"] else "108"
        
        execute_mcp_tool("broadcast_evacuation", {
            "zone_id": zone,
            "reason": f"Active Fire / Flame detected with {telemetry['detections'][0]['conf']:.2f} confidence",
            "fire_contact": fire_no,
            "hospital_contact": hosp_no,
            "snapshot_s3_url": telemetry.get("snapshot_uri", "")
        })
        execute_mcp_tool("log_incident_ledger", {
            "event_id": event_id,
            "zone_id": zone,
            "severity": "L2_CRITICAL",
            "details": "Automated evacuation triggered and emergency services notified."
        })
    else:
        execute_mcp_tool("send_worker_warning", {
            "worker_zone": zone,
            "hazard_reason": "PPE compliance violation detected."
        })