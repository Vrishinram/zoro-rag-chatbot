"""Verification script to test FastAPI routes, static files, and WebSocket streaming."""

import asyncio
import json
import sys
from fastapi.testclient import TestClient

from app.main import app

def test_http_endpoints():
    print("Testing HTTP endpoints...")
    client = TestClient(app)
    
    # 1. Test GET /
    res = client.get("/")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    assert "ZORO" in res.text, "ZORO title not found in HTML"
    assert "Santoryu" in res.text, "Santoryu not found in HTML"
    assert "blade-steel" in res.text, "Sword SVG definitions missing"
    print("[OK] GET / (index.html) successfully served.")
    
    # 2. Test GET /api/status
    res = client.get("/api/status")
    assert res.status_code == 200, f"Expected 200, got {res.status_code}"
    data = res.json()
    print(f"[OK] GET /api/status response: {data}")
    assert data["assistant_name"] == "Zoro"

def test_websocket():
    print("\nTesting WebSocket streaming...")
    client = TestClient(app)
    
    with client.websocket_connect("/ws") as ws:
        # Welcome message
        welcome = ws.receive_json()
        print(f"[OK] Received welcome event: {welcome}")
        assert welcome["type"] == "welcome"
        assert welcome["assistant_name"] == "Zoro"
        
        # Send a prompt to Zoro
        prompt = "Zoro, stay sharp. Give me one piece of advice."
        print(f"Sending prompt: '{prompt}'")
        ws.send_json({"type": "message", "content": prompt, "history": []})
        
        # Expect start event
        start_event = ws.receive_json()
        print(f"[OK] Received start event: {start_event}")
        assert start_event["type"] == "start"
        
        chunks = []
        while True:
            msg = ws.receive_json()
            if msg["type"] == "chunk":
                chunks.append(msg["content"])
                print(msg["content"], end="", flush=True)
            elif msg["type"] == "done":
                print("\n[OK] Received done event!")
                break
            elif msg["type"] == "error":
                print(f"\nReceived error: {msg['message']}")
                break
        
        full_text = "".join(chunks)
        assert len(full_text) > 0, "No response tokens received"
        print(f"\nFinal response length: {len(full_text)} chars")

if __name__ == "__main__":
    try:
        test_http_endpoints()
        test_websocket()
        print("\nALL TESTS PASSED SUCCESSFULLY! [ZORO READY]")
    except Exception as exc:
        print(f"\nTest failed with error: {exc}", file=sys.stderr)
        sys.exit(1)
